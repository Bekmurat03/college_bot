"""
Сервис для импорта групп из Excel/CSV
"""
from typing import List, Dict, Optional, Tuple, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from bot.database.models import Group
import io
import pandas as pd


class GroupImportService:
    """Сервис для импорта групп"""
    
    # Маппинг колонок
    COLUMN_MAPPING = {
        'code': ['код группы', 'code', 'код', 'группа', 'код_группы', 'group_code'],
        'specialty': ['специальность', 'specialty', 'мамандық', 'специальность', 'спец'],
        'year': ['год набора', 'year', 'год', 'жыл', 'год_набора', 'набор'],
        'study_form': ['форма обучения', 'study_form', 'форма', 'бюджет', 'платное', 'бюджеттік', 'ақылы'],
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
        
        for standard_name, possible_names in GroupImportService.COLUMN_MAPPING.items():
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
    def _validate_study_form(study_form_value: any) -> Optional[str]:
        """
        Валидация формы обучения
        
        Returns:
            Нормализованное значение ("Бюджет" или "Платное") или None
        """
        if pd.isna(study_form_value):
            return None
        
        form_str = str(study_form_value).strip()
        if not form_str:
            return None
        
        form_lower = form_str.lower()
        
        # Нормализуем различные варианты
        if form_lower in ['бюджет', 'бюджетный', 'бюджеттік', 'бюджетное', 'budget']:
            return "Бюджет"
        elif form_lower in ['платное', 'платный', 'ақылы', 'ақылы оқу', 'paid', 'платно']:
            return "Платное"
        
        return None  # Невалидное значение
    
    @staticmethod
    async def import_groups(
        session: AsyncSession,
        file_content: bytes,
        filename: str
    ) -> Tuple[int, int, List[Dict[str, Any]]]:
        """
        Импортировать группы из файла
        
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
            df = GroupImportService._parse_file(file_content, filename)
            
            if df.empty:
                return 0, 0, [{"row": 0, "error": "Файл пуст"}]
            
            # Нормализуем названия колонок
            column_mapping = GroupImportService._normalize_column_names(df)
            
            # Проверяем наличие обязательных колонок
            required_columns = ['code', 'specialty', 'year', 'study_form']
            missing_columns = [col for col in required_columns if col not in column_mapping]
            if missing_columns:
                return 0, 0, [{"row": 0, "error": f"Отсутствуют обязательные колонки: {', '.join(missing_columns)}"}]
            
            # Получаем существующие коды групп для проверки уникальности
            existing_codes_result = await session.execute(
                select(Group.code)
            )
            existing_codes = set(existing_codes_result.scalars().all())
            
            # Обрабатываем каждую строку
            for index, row in df.iterrows():
                processed_count += 1
                row_num = index + 2  # +2 потому что индекс начинается с 0, а в Excel строки с 1, плюс заголовок
                
                try:
                    # Извлекаем данные
                    code = str(row[column_mapping['code']]).strip()
                    specialty = str(row[column_mapping['specialty']]).strip()
                    year_value = row[column_mapping['year']]
                    study_form_value = row[column_mapping['study_form']]
                    
                    # Валидация кода группы
                    if not code or code == 'nan':
                        errors.append({"row": row_num, "error": "Код группы не может быть пустым"})
                        continue
                    
                    # Проверка уникальности кода
                    if code in existing_codes:
                        errors.append({"row": row_num, "error": f"Код группы '{code}' уже существует"})
                        continue
                    
                    # Валидация специальности
                    if not specialty or specialty == 'nan':
                        errors.append({"row": row_num, "error": "Специальность не может быть пустой"})
                        continue
                    
                    # Валидация года
                    try:
                        year = int(year_value)
                        if year < 1900 or year > 2100:
                            errors.append({"row": row_num, "error": f"Год набора должен быть от 1900 до 2100, получено: {year}"})
                            continue
                    except (ValueError, TypeError):
                        errors.append({"row": row_num, "error": f"Год набора должен быть числом, получено: {year_value}"})
                        continue
                    
                    # Валидация формы обучения
                    study_form = GroupImportService._validate_study_form(study_form_value)
                    if not study_form:
                        errors.append({"row": row_num, "error": "Форма обучения должна быть 'Бюджет' или 'Платное'"})
                        continue
                    
                    # Формируем название группы
                    name = f"{code} — {specialty} ({year}, {study_form.lower()})"
                    
                    # Создаём группу
                    group = Group(
                        code=code,
                        name=name,
                        specialty=specialty,
                        year=year,
                        study_form=study_form
                    )
                    session.add(group)
                    await session.flush()  # Чтобы получить ошибки уникальности
                    
                    # Добавляем код в список существующих (для следующих строк)
                    existing_codes.add(code)
                    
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
        Генерировать шаблон Excel для импорта групп
        
        Returns:
            Bytes содержимого файла
        """
        # Создаём DataFrame с заголовками
        df = pd.DataFrame(columns=[
            'Код группы',
            'Специальность',
            'Год набора',
            'Форма обучения'
        ])
        
        # Добавляем примеры строк
        df.loc[0] = ['1302001', 'Цифровая безопасность', '2025', 'Бюджет']
        df.loc[1] = ['1302002', 'Информационные системы', '2025', 'Платное']
        
        # Сохраняем в BytesIO
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Группы')
        
        output.seek(0)
        return output.read()

