"""
Сервис для работы с преподавателями
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload
from typing import List, Optional, Tuple, Dict
from datetime import datetime
import io
import pandas as pd

from admin_panel.backend.models import Teacher, TeacherSubject, User, Lesson


class TeachersService:
    """Сервис для управления преподавателями"""

    # Маппинг колонок для импорта
    COLUMN_MAPPING = {
        'full_name': ['фио', 'full_name', 'аты', 'имя', 'преподаватель', 'оқытушы', 'name'],
        'subjects': ['предметы', 'subjects', 'пәндер', 'дисциплины', 'предмет'],
        'telegram_id': ['telegram_id', 'telegram', 'id', 'user_id', 'tg_id'],
    }

    @staticmethod
    async def get_all_teachers(session: AsyncSession) -> List[Teacher]:
        """Получить всех преподавателей с предметами"""
        result = await session.execute(
            select(Teacher)
            .options(selectinload(Teacher.teacher_subjects))
            .options(selectinload(Teacher.user))
            .order_by(Teacher.full_name)
        )
        return list(result.scalars().all())

    @staticmethod
    async def get_teacher_by_id(session: AsyncSession, teacher_id: int) -> Optional[Teacher]:
        """Получить преподавателя по ID"""
        result = await session.execute(
            select(Teacher)
            .where(Teacher.id == teacher_id)
            .options(selectinload(Teacher.teacher_subjects))
            .options(selectinload(Teacher.user))
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_teacher_by_name(session: AsyncSession, full_name: str) -> Optional[Teacher]:
        """Получить преподавателя по ФИО"""
        result = await session.execute(
            select(Teacher)
            .where(Teacher.full_name == full_name)
            .options(selectinload(Teacher.teacher_subjects))
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def create_teacher(
        session: AsyncSession,
        full_name: str,
        user_id: Optional[int] = None,
        subjects: List[str] = None
    ) -> Teacher:
        """Создать нового преподавателя"""
        if subjects is None:
            subjects = []

        # Проверяем уникальность ФИО
        existing = await TeachersService.get_teacher_by_name(session, full_name)
        if existing:
            raise ValueError(f"Преподаватель с ФИО '{full_name}' уже существует")

        # Проверяем Telegram ID, если указан
        if user_id:
            existing_teacher = await session.execute(
                select(Teacher).where(Teacher.user_id == user_id)
            )
            if existing_teacher.scalar_one_or_none():
                raise ValueError(f"Telegram ID {user_id} уже привязан к другому преподавателю")

            # Проверяем, существует ли пользователь
            user = await session.get(User, user_id)
            if not user:
                raise ValueError(f"Пользователь с Telegram ID {user_id} не найден")

        # Создаём преподавателя
        teacher = Teacher(
            full_name=full_name,
            user_id=user_id,
        )
        session.add(teacher)
        await session.flush()

        # Добавляем предметы
        if subjects:
            await TeachersService._update_teacher_subjects(session, teacher.id, subjects)

        await session.commit()
        await session.refresh(teacher, ["teacher_subjects", "user"])
        return teacher

    @staticmethod
    async def update_teacher(
        session: AsyncSession,
        teacher_id: int,
        full_name: Optional[str] = None,
        user_id: Optional[int] = None,
        subjects: Optional[List[str]] = None
    ) -> Optional[Teacher]:
        """Обновить данные преподавателя"""
        teacher = await TeachersService.get_teacher_by_id(session, teacher_id)
        if not teacher:
            return None

        # Обновляем ФИО
        if full_name is not None and full_name != teacher.full_name:
            existing = await TeachersService.get_teacher_by_name(session, full_name)
            if existing and existing.id != teacher_id:
                raise ValueError(f"Преподаватель с ФИО '{full_name}' уже существует")
            teacher.full_name = full_name

        # Обновляем Telegram ID
        if user_id is not None:
            if user_id != teacher.user_id:
                # Проверяем уникальность
                existing_teacher = await session.execute(
                    select(Teacher).where(
                        and_(Teacher.user_id == user_id, Teacher.id != teacher_id)
                    )
                )
                if existing_teacher.scalar_one_or_none():
                    raise ValueError(f"Telegram ID {user_id} уже привязан к другому преподавателю")

                # Проверяем существование пользователя
                if user_id:
                    user = await session.get(User, user_id)
                    if not user:
                        raise ValueError(f"Пользователь с Telegram ID {user_id} не найден")

            teacher.user_id = user_id

        # Обновляем предметы
        if subjects is not None:
            await TeachersService._update_teacher_subjects(session, teacher_id, subjects)

        await session.commit()
        await session.refresh(teacher, ["teacher_subjects", "user"])
        return teacher

    @staticmethod
    async def _update_teacher_subjects(
        session: AsyncSession,
        teacher_id: int,
        subjects: List[str]
    ):
        """Обновить предметы преподавателя"""
        # Удаляем старые предметы
        await session.execute(
            select(TeacherSubject).where(TeacherSubject.teacher_id == teacher_id)
        )
        result = await session.execute(
            select(TeacherSubject).where(TeacherSubject.teacher_id == teacher_id)
        )
        for subject in result.scalars().all():
            await session.delete(subject)

        # Добавляем новые предметы
        for subject_name in subjects:
            if subject_name.strip():
                teacher_subject = TeacherSubject(
                    teacher_id=teacher_id,
                    subject=subject_name.strip()
                )
                session.add(teacher_subject)

    @staticmethod
    def _normalize_column_names(df: pd.DataFrame) -> Dict[str, str]:
        """Нормализовать названия колонок"""
        column_mapping = {}
        df_columns_lower = {col.lower(): col for col in df.columns}

        for standard_name, possible_names in TeachersService.COLUMN_MAPPING.items():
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
    async def import_teachers(
        session: AsyncSession,
        file_content: bytes,
        filename: str
    ) -> Tuple[int, int, List[Dict[str, str]]]:
        """
        Импортировать преподавателей из файла

        Returns:
            Tuple[обработано, добавлено, список_ошибок]
        """
        errors = []
        imported_count = 0
        processed_count = 0

        try:
            # Парсим файл
            df = TeachersService._parse_file(file_content, filename)

            if df.empty:
                return 0, 0, [{"row": 0, "error": "Файл пуст"}]

            # Нормализуем названия колонок
            column_mapping = TeachersService._normalize_column_names(df)

            # Проверяем наличие обязательной колонки
            if 'full_name' not in column_mapping:
                return 0, 0, [{"row": 0, "error": "Отсутствует обязательная колонка: ФИО"}]

            # Получаем список всех существующих предметов (из занятий и teacher_subjects)
            existing_subjects_result = await session.execute(
                select(Lesson.subject).distinct()
            )
            existing_subjects = set(row[0] for row in existing_subjects_result.all())
            
            # Добавляем предметы из teacher_subjects
            teacher_subjects_result = await session.execute(
                select(TeacherSubject.subject).distinct()
            )
            existing_subjects.update(row[0] for row in teacher_subjects_result.all())

            # Получаем существующие Telegram ID
            existing_telegram_ids_result = await session.execute(
                select(Teacher.user_id).where(Teacher.user_id.isnot(None))
            )
            existing_telegram_ids = set(existing_telegram_ids_result.scalars().all())

            # Получаем существующих преподавателей по ФИО
            existing_teachers_result = await session.execute(select(Teacher))
            existing_teachers_by_name = {t.full_name.lower(): t for t in existing_teachers_result.scalars().all()}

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
                    subjects_list = []
                    if 'subjects' in column_mapping:
                        subjects_val = row[column_mapping['subjects']]
                        if pd.notna(subjects_val):
                            subjects_text = str(subjects_val).strip()
                            if subjects_text:
                                subjects_list = [s.strip() for s in subjects_text.split(',') if s.strip()]
                                # Валидация предметов
                                invalid_subjects = [s for s in subjects_list if s not in existing_subjects]
                                if invalid_subjects:
                                    errors.append({"row": row_num, "error": f"Предметы не найдены в системе: {', '.join(invalid_subjects)}"})
                                    continue

                    # Проверяем, существует ли уже преподаватель с таким ФИО
                    teacher = existing_teachers_by_name.get(full_name.lower())
                    if teacher:
                        # Обновляем существующего
                        try:
                            await TeachersService.update_teacher(
                                session,
                                teacher.id,
                                full_name=full_name,
                                user_id=telegram_id,
                                subjects=subjects_list
                            )
                            imported_count += 1
                        except ValueError as e:
                            errors.append({"row": row_num, "error": str(e)})
                        continue

                    # Проверяем Telegram ID (если указан)
                    if telegram_id:
                        if telegram_id in existing_telegram_ids:
                            errors.append({"row": row_num, "error": f"Telegram ID {telegram_id} уже привязан к другому преподавателю"})
                            continue

                        user = await session.get(User, telegram_id)
                        if not user:
                            errors.append({"row": row_num, "error": f"Пользователь с Telegram ID {telegram_id} не найден"})
                            continue

                    # Создаём нового преподавателя
                    try:
                        teacher = await TeachersService.create_teacher(
                            session,
                            full_name=full_name,
                            user_id=telegram_id,
                            subjects=subjects_list
                        )
                        imported_count += 1
                        existing_teachers_by_name[full_name.lower()] = teacher
                        if telegram_id:
                            existing_telegram_ids.add(telegram_id)
                    except ValueError as e:
                        errors.append({"row": row_num, "error": str(e)})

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
        """Генерировать шаблон Excel для импорта преподавателей"""
        df = pd.DataFrame(columns=['ФИО', 'Предметы', 'Telegram ID'])
        df.loc[0] = ['Иванов Иван Иванович', 'Математика, Физика', '123456789']
        df.loc[1] = ['Петрова Анна Сергеевна', 'История', '']

        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Преподаватели')

        output.seek(0)
        return output.read()


    @staticmethod
    async def generate_connection_code(
        session: AsyncSession,
        teacher_id: int
    ) -> Optional[str]:
        """
        Генерировать код подключения для преподавателя
        
        Args:
            session: Сессия БД
            teacher_id: ID преподавателя
            
        Returns:
            Код подключения или None если преподаватель не найден
        """
        # Импортируем сервис подключения
        import sys
        from pathlib import Path
        BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
        sys.path.insert(0, str(BASE_DIR))
        
        from bot.services.teacher_connection_service import TeacherConnectionService
        
        return await TeacherConnectionService.assign_connection_code(session, teacher_id)
    
    @staticmethod
    async def disconnect_teacher(
        session: AsyncSession,
        teacher_id: int
    ) -> Tuple[bool, str]:
        """
        Отключить преподавателя от Telegram
        
        Args:
            session: Сессия БД
            teacher_id: ID преподавателя
            
        Returns:
            Tuple[успех, сообщение]
        """
        # Импортируем сервис подключения
        import sys
        from pathlib import Path
        BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
        sys.path.insert(0, str(BASE_DIR))
        
        from bot.services.teacher_connection_service import TeacherConnectionService
        
        return await TeacherConnectionService.disconnect_teacher(session, teacher_id)
    
    @staticmethod
    async def get_connection_status(
        session: AsyncSession,
        teacher_id: int
    ) -> Optional[dict]:
        """
        Получить статус подключения преподавателя
        
        Args:
            session: Сессия БД
            teacher_id: ID преподавателя
            
        Returns:
            Словарь со статусом или None
        """
        # Импортируем сервис подключения
        import sys
        from pathlib import Path
        BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
        sys.path.insert(0, str(BASE_DIR))
        
        from bot.services.teacher_connection_service import TeacherConnectionService
        
        return await TeacherConnectionService.get_teacher_status(session, teacher_id)
