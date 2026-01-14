"""
Сервис для работы со студентами
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload
from typing import List, Optional, Tuple, Dict
from datetime import datetime, date
import io
import pandas as pd

from admin_panel.backend.models import Student, Group


class StudentsService:
    """Сервис для управления студентами"""

    # Маппинг колонок для импорта
    COLUMN_MAPPING = {
        'full_name': ['фио', 'full_name', 'аты', 'имя', 'студент', 'студент аты', 'оқушы', 'name', 'fio'],
        'iin': ['иин', 'iin', 'идн'],
        'group': ['группа', 'group', 'топ', 'группа аты', 'group_name'],
        'gender': ['пол', 'gender', 'жыныс', 'sex'],
        'date_of_birth': ['дата рождения', 'date_of_birth', 'дата', 'birth_date', 'туған күні', 'birthday', 'dob'],
    }

    @staticmethod
    async def get_all_students(session: AsyncSession, group_id: Optional[int] = None) -> List[Student]:
        """Получить всех студентов (с фильтром по группе)"""
        query = select(Student).options(selectinload(Student.group))
        
        if group_id:
            query = query.where(Student.group_id == group_id)
        
        query = query.order_by(Student.full_name)
        
        result = await session.execute(query)
        return list(result.scalars().all())

    @staticmethod
    async def get_student_by_id(session: AsyncSession, student_id: int) -> Optional[Student]:
        """Получить студента по ID"""
        result = await session.execute(
            select(Student)
            .where(Student.id == student_id)
            .options(selectinload(Student.group))
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_student_by_iin(session: AsyncSession, iin: str) -> Optional[Student]:
        """Получить студента по ИИН"""
        result = await session.execute(
            select(Student)
            .where(Student.iin == iin)
            .options(selectinload(Student.group))
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def update_student(
        session: AsyncSession,
        student_id: int,
        full_name: Optional[str] = None,
        iin: Optional[str] = None,
        gender: Optional[str] = None,
        date_of_birth: Optional[date] = None,
        group_id: Optional[int] = None
    ) -> Optional[Student]:
        """Обновить данные студента"""
        student = await StudentsService.get_student_by_id(session, student_id)
        if not student:
            return None

        # Валидация ИИН
        if iin is not None:
            if iin and (len(iin) != 12 or not iin.isdigit()):
                raise ValueError("ИИН должен содержать 12 цифр")
            
            # Проверка уникальности ИИН
            if iin:
                existing = await StudentsService.get_student_by_iin(session, iin)
                if existing and existing.id != student_id:
                    raise ValueError(f"ИИН '{iin}' уже используется другим студентом")

        # Валидация пола
        if gender is not None and gender:
            gender_upper = gender.upper()
            if gender_upper not in ['М', 'Ж']:
                raise ValueError("Пол должен быть 'М' или 'Ж'")
            gender = gender_upper

        # Валидация группы
        if group_id is not None:
            group = await session.get(Group, group_id)
            if not group:
                raise ValueError(f"Группа с ID {group_id} не найдена")

        # Обновляем поля
        if full_name is not None:
            student.full_name = full_name
        if iin is not None:
            student.iin = iin if iin else None
        if gender is not None:
            student.gender = gender if gender else None
        if date_of_birth is not None:
            student.date_of_birth = date_of_birth
        if group_id is not None:
            student.group_id = group_id

        await session.commit()
        await session.refresh(student, ["group"])
        return student

    @staticmethod
    async def create_student(
        session: AsyncSession,
        full_name: str,
        group_id: int,
        iin: Optional[str] = None,
        gender: Optional[str] = None,
        date_of_birth: Optional[date] = None
    ) -> Student:
        """Создать нового студента"""
        # Валидация ФИО
        if not full_name or not full_name.strip():
            raise ValueError("ФИО обязательно")

        # Валидация ИИН
        if iin:
            if len(iin) != 12 or not iin.isdigit():
                raise ValueError("ИИН должен содержать 12 цифр")
            
            # Проверка уникальности ИИН
            existing = await StudentsService.get_student_by_iin(session, iin)
            if existing:
                raise ValueError(f"ИИН '{iin}' уже используется другим студентом")

        # Валидация пола
        if gender:
            gender_upper = gender.upper()
            if gender_upper not in ['М', 'Ж']:
                raise ValueError("Пол должен быть 'М' или 'Ж'")
            gender = gender_upper

        # Валидация группы
        group = await session.get(Group, group_id)
        if not group:
            raise ValueError(f"Группа с ID {group_id} не найдена")

        # Создаём студента
        student = Student(
            full_name=full_name.strip(),
            iin=iin if iin else None,
            gender=gender if gender else None,
            date_of_birth=date_of_birth,
            group_id=group_id
        )
        session.add(student)
        await session.commit()
        await session.refresh(student, ["group"])
        return student

    @staticmethod
    async def delete_student(session: AsyncSession, student_id: int) -> bool:
        """Удалить студента"""
        student = await StudentsService.get_student_by_id(session, student_id)
        if not student:
            return False

        await session.delete(student)
        await session.commit()
        return True

    @staticmethod
    def _normalize_column_names(df: pd.DataFrame) -> Dict[str, str]:
        """Нормализовать названия колонок"""
        column_mapping = {}
        df_columns_lower = {col.lower(): col for col in df.columns}

        for standard_name, possible_names in StudentsService.COLUMN_MAPPING.items():
            for possible_name in possible_names:
                if possible_name.lower() in df_columns_lower:
                    column_mapping[standard_name] = df_columns_lower[possible_name.lower()]
                    break

        return column_mapping

    @staticmethod
    def _parse_file(file_content: bytes, filename: str) -> pd.DataFrame:
        """Распарсить файл (Excel или CSV)"""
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
        """Валидация ИИН (12 цифр)"""
        if pd.isna(iin_value):
            return True, None  # ИИН необязательный

        iin_str = str(iin_value).strip()
        if not iin_str:
            return True, None

        if not iin_str.isdigit():
            return False, "ИИН должен содержать только цифры"

        if len(iin_str) != 12:
            return False, "ИИН должен содержать 12 цифр"

        return True, None

    @staticmethod
    def _validate_gender(gender_value: any) -> Optional[str]:
        """Валидация пола (М или Ж)"""
        if pd.isna(gender_value):
            return None

        gender_str = str(gender_value).strip().upper()
        if not gender_str:
            return None

        if gender_str in ['М', 'M', 'MALE', 'МУЖСКОЙ']:
            return 'М'
        elif gender_str in ['Ж', 'F', 'FEMALE', 'ЖЕНСКИЙ']:
            return 'Ж'

        return None

    @staticmethod
    def _validate_date_of_birth(date_value: any) -> Tuple[bool, Optional[date], Optional[str]]:
        """Валидация даты рождения"""
        if pd.isna(date_value):
            return True, None, None

        if isinstance(date_value, date):
            return True, date_value, None

        if isinstance(date_value, datetime):
            return True, date_value.date(), None

        date_str = str(date_value).strip()
        if not date_str:
            return True, None, None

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
    ) -> Tuple[int, int, List[Dict[str, str]]]:
        """
        Импортировать студентов из файла

        Returns:
            Tuple[обработано, добавлено, список_ошибок]
        """
        errors = []
        imported_count = 0
        processed_count = 0

        try:
            # Парсим файл
            df = StudentsService._parse_file(file_content, filename)

            if df.empty:
                return 0, 0, [{"row": 0, "error": "Файл пуст"}]

            # Нормализуем названия колонок
            column_mapping = StudentsService._normalize_column_names(df)

            # Проверяем наличие обязательных колонок
            if 'full_name' not in column_mapping:
                return 0, 0, [{"row": 0, "error": "Отсутствует обязательная колонка: ФИО"}]

            if 'group' not in column_mapping:
                return 0, 0, [{"row": 0, "error": "Отсутствует обязательная колонка: Группа"}]

            # Получаем список всех групп
            groups_result = await session.execute(select(Group))
            groups_by_name = {g.name: g for g in groups_result.scalars().all()}
            groups_by_code = {g.code: g for g in groups_result.scalars().all()}

            # Получаем существующие ИИН
            existing_iins_result = await session.execute(
                select(Student.iin).where(Student.iin.isnot(None))
            )
            existing_iins = set(existing_iins_result.scalars().all())

            # Получаем существующих студентов по ИИН
            existing_students_result = await session.execute(select(Student))
            existing_students_by_iin = {s.iin: s for s in existing_students_result.scalars().all() if s.iin}

            # Обрабатываем каждую строку
            for index, row in df.iterrows():
                processed_count += 1
                row_num = index + 2  # +2: индекс с 0, строки с 1, плюс заголовок

                try:
                    # Извлекаем данные
                    full_name = str(row[column_mapping['full_name']]).strip()

                    if not full_name or full_name.lower() in ['nan', 'none', '']:
                        errors.append({"row": row_num, "error": "ФИО не указано"})
                        continue

                    group_identifier = str(row[column_mapping['group']]).strip()

                    # Ищем группу по имени или коду
                    group = groups_by_name.get(group_identifier)
                    if not group:
                        group = groups_by_code.get(group_identifier)
                    if not group:
                        errors.append({"row": row_num, "error": f"Группа '{group_identifier}' не найдена"})
                        continue

                    # Валидация ИИН
                    iin_value = row.get(column_mapping.get('iin', ''), None)
                    iin_valid, iin_error = StudentsService._validate_iin(iin_value)
                    if not iin_valid:
                        errors.append({"row": row_num, "error": f"ИИН: {iin_error}"})
                        continue

                    iin_str = str(iin_value).strip() if not pd.isna(iin_value) and str(iin_value).strip() else None

                    # Валидация пола
                    gender_value = row.get(column_mapping.get('gender', ''), None)
                    gender_final = StudentsService._validate_gender(gender_value)

                    # Валидация даты рождения
                    date_of_birth_value = row.get(column_mapping.get('date_of_birth', ''), None)
                    date_valid, date_parsed, date_error = StudentsService._validate_date_of_birth(date_of_birth_value)
                    if not date_valid:
                        errors.append({"row": row_num, "error": f"Дата рождения: {date_error}"})
                        continue

                    # Проверяем, существует ли уже студент с таким ИИН
                    student = existing_students_by_iin.get(iin_str) if iin_str else None
                    if student:
                        # Обновляем существующего
                        try:
                            await StudentsService.update_student(
                                session,
                                student.id,
                                full_name=full_name,
                                iin=iin_str,
                                gender=gender_final,
                                date_of_birth=date_parsed,
                                group_id=group.id
                            )
                            imported_count += 1
                        except ValueError as e:
                            errors.append({"row": row_num, "error": str(e)})
                        continue

                    # Проверка уникальности ИИН для нового студента
                    if iin_str and iin_str in existing_iins:
                        errors.append({"row": row_num, "error": f"ИИН '{iin_str}' уже используется"})
                        continue

                    # Создаём нового студента
                    student = Student(
                        full_name=full_name,
                        iin=iin_str,
                        gender=gender_final,
                        date_of_birth=date_parsed,
                        group_id=group.id
                    )
                    session.add(student)
                    await session.flush()

                    if iin_str:
                        existing_iins.add(iin_str)
                        existing_students_by_iin[iin_str] = student

                    imported_count += 1

                except Exception as e:
                    errors.append({"row": row_num, "error": f"Неизвестная ошибка: {str(e)}"})
                    continue

            await session.commit()

        except Exception as e:
            await session.rollback()
            errors.append({"row": 0, "error": f"Критическая ошибка: {str(e)}"})

        return processed_count, imported_count, errors

    @staticmethod
    def generate_template() -> bytes:
        """Генерировать шаблон Excel для импорта студентов"""
        df = pd.DataFrame(columns=['ФИО', 'ИИН', 'Группа', 'Пол', 'Дата рождения'])
        df.loc[0] = ['Иванов Иван Иванович', '123456789012', 'ИСП-21-1', 'М', '2005-03-15']
        df.loc[1] = ['Петрова Анна Сергеевна', '987654321098', 'ИСП-21-1', 'Ж', '2005-07-22']

        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Студенты')

        output.seek(0)
        return output.read()
