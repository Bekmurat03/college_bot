"""
Сервис для импорта студентов из Excel/CSV
"""
from typing import List, Dict, Optional, Tuple
from datetime import datetime, date
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from bot.database.models import Student, Group
import io
import pandas as pd


class StudentImportService:
    """Сервис для импорта студентов"""
    
    # Маппинг колонок
    COLUMN_MAPPING = {
        'full_name': ['фио', 'full_name', 'аты', 'имя', 'студент', 'студент аты', 'оқушы', 'name', 'fio'],
        'iin': ['иин', 'iin', 'идн'],
        'group': ['группа', 'group', 'топ', 'группа аты', 'group_name'],
        'gender': ['пол', 'gender', 'жыныс', 'sex'],
        'date_of_birth': ['дата рождения', 'date_of_birth', 'дата', 'birth_date', 'туған күні', 'birthday', 'dob'],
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
        
        for standard_name, possible_names in StudentImportService.COLUMN_MAPPING.items():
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
    def _validate_iin(iin_value: any) -> Tuple[bool, Optional[str]]:
        """
        Валидация ИИН (12 цифр)
        
        Returns:
            Tuple[валидность, ошибка]
        """
        if pd.isna(iin_value):
            return True, None  # ИИН необязательный
        
        iin_str = str(iin_value).strip()
        if not iin_str:
            return True, None
        
        # Проверка, что только цифры
        if not iin_str.isdigit():
            return False, "ИИН должен содержать только цифры"
        
        # Проверка длины
        if len(iin_str) != 12:
            return False, "ИИН должен содержать 12 цифр"
        
        return True, None
    
    @staticmethod
    def _validate_gender(gender_value: any) -> Optional[str]:
        """
        Валидация пола (М или Ж)
        
        Returns:
            Нормализованное значение ('М' или 'Ж') или None если:
            - значение не указано (пол необязательный)
            - значение невалидно (вернёт None, что будет означать ошибку при обязательности)
        """
        if pd.isna(gender_value):
            return None  # Пол необязательный
        
        gender_str = str(gender_value).strip().upper()
        if not gender_str:
            return None
        
        # Нормализуем
        if gender_str in ['М', 'M', 'MALE', 'МУЖСКОЙ']:
            return 'М'
        elif gender_str in ['Ж', 'F', 'FEMALE', 'ЖЕНСКИЙ']:
            return 'Ж'
        
        # Если дошли сюда - невалидное значение, но пол необязательный, возвращаем None
        return None
    
    @staticmethod
    def _validate_date_of_birth(date_value: any) -> Tuple[bool, Optional[date], Optional[str]]:
        """
        Валидация даты рождения
        
        Returns:
            Tuple[валидность, дата, ошибка]
        """
        if pd.isna(date_value):
            return True, None, None  # Дата необязательная
        
        if isinstance(date_value, date):
            return True, date_value, None
        
        if isinstance(date_value, datetime):
            return True, date_value.date(), None
        
        date_str = str(date_value).strip()
        if not date_str:
            return True, None, None
        
        # Пробуем разные форматы
        date_formats = ['%Y-%m-%d', '%d.%m.%Y', '%d/%m/%Y', '%Y/%m/%d']
        for fmt in date_formats:
            try:
                parsed_date = datetime.strptime(date_str, fmt).date()
                return True, parsed_date, None
            except ValueError:
                continue
        
        return False, None, "Неверный формат даты. Используйте YYYY-MM-DD, DD.MM.YYYY или DD/MM/YYYY"
    
    @staticmethod
    async def import_students(
        session: AsyncSession,
        file_content: bytes,
        filename: str
    ) -> Tuple[int, int, List[Dict[str, any]]]:
        """
        Импортировать студентов из файла
        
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
            df = StudentImportService._parse_file(file_content, filename)
            
            if df.empty:
                return 0, 0, [{"row": 0, "error": "Файл пуст"}]
            
            # Нормализуем названия колонок
            column_mapping = StudentImportService._normalize_column_names(df)
            
            # Проверяем наличие обязательной колонки
            if 'full_name' not in column_mapping:
                return 0, 0, [{"row": 0, "error": "Отсутствует обязательная колонка: ФИО"}]
            
            if 'group' not in column_mapping:
                return 0, 0, [{"row": 0, "error": "Отсутствует обязательная колонка: Группа"}]
            
            # Получаем список всех групп для валидации
            groups_result = await session.execute(select(Group))
            groups = {group.name: group for group in groups_result.scalars().all()}
            
            # Получаем существующие ИИН для проверки уникальности
            existing_iins_result = await session.execute(
                select(Student.iin).where(Student.iin.isnot(None))
            )
            existing_iins = set(existing_iins_result.scalars().all())
            
            # Обрабатываем каждую строку
            for index, row in df.iterrows():
                processed_count += 1
                row_num = index + 2  # +2 потому что индекс начинается с 0, а в Excel строки с 1, плюс заголовок
                
                # Получаем значения
                full_name = str(row[column_mapping['full_name']]).strip()
                group_name = str(row[column_mapping['group']]).strip()
                
                iin_value = row.get(column_mapping.get('iin', ''), None)
                gender_value = row.get(column_mapping.get('gender', ''), None)
                date_of_birth_value = row.get(column_mapping.get('date_of_birth', ''), None)
                
                # Валидация ФИО
                if not full_name or full_name == 'nan':
                    errors.append({"row": row_num, "error": "ФИО не может быть пустым"})
                    continue
                
                # Валидация группы
                if group_name not in groups:
                    errors.append({"row": row_num, "error": f"Группа '{group_name}' не найдена"})
                    continue
                
                group = groups[group_name]
                
                # Валидация ИИН
                iin_valid, iin_error = StudentImportService._validate_iin(iin_value)
                if not iin_valid:
                    errors.append({"row": row_num, "error": f"ИИН: {iin_error}"})
                    continue
                
                iin_str = str(iin_value).strip() if not pd.isna(iin_value) and str(iin_value).strip() else None
                
                # Проверка уникальности ИИН
                if iin_str and iin_str in existing_iins:
                    errors.append({"row": row_num, "error": f"ИИН '{iin_str}' уже существует"})
                    continue
                
                # Валидация пола (пол необязательный, поэтому просто нормализуем)
                gender_final = StudentImportService._validate_gender(gender_value)
                # gender_final будет 'М', 'Ж' или None (если не указан или невалиден, но пол необязательный)
                
                # Валидация даты рождения
                date_valid, date_parsed, date_error = StudentImportService._validate_date_of_birth(date_of_birth_value)
                if not date_valid:
                    errors.append({"row": row_num, "error": f"Дата рождения: {date_error}"})
                    continue
                
                # Создаём студента
                try:
                    student = Student(
                        full_name=full_name,
                        iin=iin_str,
                        gender=gender_final,
                        date_of_birth=date_parsed,
                        group_id=group.id
                    )
                    session.add(student)
                    await session.flush()  # Чтобы получить ошибки уникальности
                    
                    # Добавляем ИИН в список существующих (для следующих строк)
                    if iin_str:
                        existing_iins.add(iin_str)
                    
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
        Генерировать шаблон Excel для импорта студентов
        
        Returns:
            Bytes содержимого файла
        """
        # Создаём DataFrame с заголовками
        df = pd.DataFrame(columns=[
            'ФИО',
            'ИИН',
            'Группа',
            'Пол',
            'Дата рождения'
        ])
        
        # Добавляем примеры строк
        df.loc[0] = ['Иванов Иван Иванович', '123456789012', 'ИСП-21-1', 'М', '2005-03-15']
        df.loc[1] = ['Петрова Анна Сергеевна', '987654321098', 'ИСП-21-1', 'Ж', '2005-07-22']
        
        # Сохраняем в BytesIO
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Студенты')
        
        output.seek(0)
        return output.read()

