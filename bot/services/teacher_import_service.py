"""
Сервис для импорта преподавателей из Excel/CSV
"""
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from bot.database.models import Teacher, User
import io
import pandas as pd


class TeacherImportService:
    """Сервис для импорта преподавателей"""
    
    # Маппинг колонок
    COLUMN_MAPPING = {
        'full_name': ['фио', 'full_name', 'аты', 'имя', 'преподаватель', 'оқытушы', 'name'],
        'subjects': ['предметы', 'subjects', 'пәндер', 'дисциплины', 'предмет'],
        'telegram_id': ['telegram_id', 'telegram', 'id', 'user_id', 'tg_id'],
    }
    
    @staticmethod
    def _normalize_column_names(df: pd.DataFrame) -> Dict[str, str]:
        """
        Нормализовать названия колонок
        
        Returns:
            Словарь {нормализованное_название: оригинальное_название}
        """
        column_mapping = {}
        df_columns_lower = {col.lower(): col for col in df.columns}
        
        for standard_name, possible_names in TeacherImportService.COLUMN_MAPPING.items():
            for possible_name in possible_names:
                if possible_name.lower() in df_columns_lower:
                    column_mapping[standard_name] = df_columns_lower[possible_name.lower()]
                    break
        
        return column_mapping
    
    @staticmethod
    def _parse_file(file_content: bytes, filename: str) -> pd.DataFrame:
        """
        Распарсить файл (Excel или CSV)
        
        Returns:
            DataFrame с данными
        """
        file_ext = filename.split('.')[-1].lower()
        
        if file_ext in ['xlsx', 'xls']:
            df = pd.read_excel(io.BytesIO(file_content), engine='openpyxl')
        elif file_ext == 'csv':
            try:
                df = pd.read_csv(io.BytesIO(file_content), encoding='utf-8')
            except UnicodeDecodeError:
                try:
                    df = pd.read_csv(io.BytesIO(file_content), encoding='cp1251')
                except UnicodeDecodeError:
                    df = pd.read_csv(io.BytesIO(file_content), encoding='latin-1')
        else:
            raise ValueError(f"Неподдерживаемый формат файла: {file_ext}")
        
        return df
    
    @staticmethod
    async def import_teachers(
        session: AsyncSession,
        file_content: bytes,
        filename: str
    ) -> Tuple[int, int, List[Dict[str, any]]]:
        """
        Импортировать преподавателей из файла
        
        Args:
            session: Сессия БД
            file_content: Содержимое файла
            filename: Имя файла
        
        Returns:
            Tuple[количество_обработанных, количество_добавленных, список_ошибок]
            Ошибки: [{"row": номер_строки, "error": описание_ошибки}, ...]
        """
        errors = []
        imported_count = 0
        processed_count = 0
        
        try:
            # Парсим файл
            df = TeacherImportService._parse_file(file_content, filename)
            
            if df.empty:
                return 0, 0, [{"row": 0, "error": "Файл пуст"}]
            
            # Нормализуем названия колонок
            column_mapping = TeacherImportService._normalize_column_names(df)
            
            # Проверяем наличие обязательной колонки
            if 'full_name' not in column_mapping:
                return 0, 0, [{"row": 0, "error": "Отсутствует обязательная колонка: ФИО"}]
            
            # Получаем список всех существующих предметов из занятий (для валидации)
            from bot.database.models import Lesson
            existing_subjects_result = await session.execute(
                select(Lesson.subject).distinct()
            )
            existing_subjects = set(row[0] for row in existing_subjects_result.all())
            
            # Получаем существующие Telegram ID для проверки уникальности
            existing_telegram_ids_result = await session.execute(
                select(Teacher.user_id).where(Teacher.user_id.isnot(None))
            )
            existing_telegram_ids = set(existing_telegram_ids_result.scalars().all())
            
            # Обрабатываем каждую строку
            for index, row in df.iterrows():
                processed_count += 1
                row_num = index + 2  # +2 потому что индекс начинается с 0, а в Excel строки с 1, плюс заголовок
                
                try:
                    # Извлекаем данные
                    full_name = str(row[column_mapping['full_name']]).strip()
                    
                    if not full_name or full_name.lower() in ['nan', 'none', '']:
                        errors.append({"row": row_num, "error": "ФИО не указано"})
                        continue
                    
                    # Telegram ID (опционально)
                    telegram_id = None
                    if 'telegram_id' in column_mapping:
                        tg_id_val = row[column_mapping['telegram_id']]
                        if pd.notna(tg_id_val):
                            try:
                                telegram_id = int(tg_id_val)
                            except (ValueError, TypeError):
                                errors.append({"row": row_num, "error": f"Некорректный Telegram ID: {tg_id_val}"})
                                continue
                    
                    # Предметы (опционально, через запятую)
                    subjects_text = None
                    subjects_list = []
                    if 'subjects' in column_mapping:
                        subjects_val = row[column_mapping['subjects']]
                        if pd.notna(subjects_val):
                            subjects_text = str(subjects_val).strip()
                            if subjects_text:
                                # Разделяем по запятой и очищаем
                                subjects_list = [s.strip() for s in subjects_text.split(',') if s.strip()]
                                # Валидация предметов (проверяем, что все существуют)
                                invalid_subjects = [s for s in subjects_list if s not in existing_subjects]
                                if invalid_subjects:
                                    errors.append({"row": row_num, "error": f"Предметы не найдены в системе: {', '.join(invalid_subjects)}"})
                                    continue
                    
                    # Проверяем, существует ли уже преподаватель с таким ФИО
                    existing_teacher = await session.execute(
                        select(Teacher).where(Teacher.full_name == full_name)
                    )
                    if existing_teacher.scalar_one_or_none():
                        errors.append({"row": row_num, "error": f"Преподаватель '{full_name}' уже существует"})
                        continue
                    
                    # Проверяем Telegram ID (если указан)
                    if telegram_id:
                        # Проверяем, существует ли пользователь
                        user = await session.get(User, telegram_id)
                        if not user:
                            errors.append({"row": row_num, "error": f"Пользователь с Telegram ID {telegram_id} не найден"})
                            continue
                        
                        # Проверяем уникальность Telegram ID
                        if telegram_id in existing_telegram_ids:
                            errors.append({"row": row_num, "error": f"Telegram ID {telegram_id} уже привязан к другому преподавателю"})
                            continue
                    
                    # Создаём преподавателя
                    teacher = Teacher(
                        full_name=full_name,
                        user_id=telegram_id if telegram_id else None,
                        created_at=datetime.utcnow()
                    )
                    
                    session.add(teacher)
                    await session.flush()  # Чтобы получить ошибки уникальности
                    
                    # Добавляем Telegram ID в список существующих (для следующих строк)
                    if telegram_id:
                        existing_telegram_ids.add(telegram_id)
                    
                    imported_count += 1
                    
                except Exception as e:
                    await session.rollback()
                    errors.append({"row": row_num, "error": f"Ошибка при сохранении: {str(e)}"})
                    continue
            
            # Коммитим транзакцию
            await session.commit()
            
        except Exception as e:
            await session.rollback()
            errors.append({"row": 0, "error": f"Критическая ошибка: {str(e)}"})
        
        return processed_count, imported_count, errors
    
    @staticmethod
    def generate_template() -> bytes:
        """
        Генерировать шаблон Excel для импорта преподавателей
        
        Returns:
            Bytes содержимого файла
        """
        # Создаём DataFrame с заголовками
        df = pd.DataFrame(columns=[
            'ФИО',
            'Предметы',
            'Telegram ID'
        ])
        
        # Добавляем примеры строк
        df.loc[0] = ['Иванов Иван Иванович', 'Математика, Физика', '123456789']
        df.loc[1] = ['Петрова Анна Сергеевна', 'История', '']
        
        # Сохраняем в BytesIO
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Преподаватели')
        
        output.seek(0)
        return output.read()

