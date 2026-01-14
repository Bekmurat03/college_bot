"""
Сервис для работы с расписанием
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, delete
from sqlalchemy.orm import selectinload
from typing import List, Optional, Tuple, Dict
from datetime import datetime, date, time, timedelta
import io
import pandas as pd

from admin_panel.backend.models import Lesson, Group, Teacher, TeacherSubject


class ScheduleService:
    """Сервис для управления расписанием"""

    # Маппинг колонок для импорта
    COLUMN_MAPPING = {
        'date': ['дата', 'date', 'күні', 'день'],
        'start_time': ['время начала', 'start_time', 'начало', 'басталу уақыты', 'start'],
        'end_time': ['время конца', 'end_time', 'конец', 'аяқталу уақыты', 'end'],
        'group': ['группа', 'group', 'топ', 'группа аты'],
        'subject': ['предмет', 'subject', 'пән', 'дисциплина'],
        'teacher': ['преподаватель', 'teacher', 'оқытушы', 'фио преподавателя'],
        'room': ['кабинет', 'room', 'бөлме', 'аудитория'],
    }

    @staticmethod
    async def get_all_lessons(
        session: AsyncSession,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
        group_id: Optional[int] = None,
        teacher_id: Optional[int] = None
    ) -> List[Lesson]:
        """Получить все занятия с фильтрами"""
        query = select(Lesson).options(
            selectinload(Lesson.group),
            selectinload(Lesson.teacher)
        )
        
        filters = []
        if date_from:
            filters.append(Lesson.date >= date_from)
        if date_to:
            filters.append(Lesson.date <= date_to)
        if group_id:
            filters.append(Lesson.group_id == group_id)
        if teacher_id:
            filters.append(Lesson.teacher_id == teacher_id)
        
        if filters:
            query = query.where(and_(*filters))
        
        query = query.order_by(Lesson.date, Lesson.start_time)
        
        result = await session.execute(query)
        return list(result.scalars().all())

    @staticmethod
    def _normalize_column_names(df: pd.DataFrame) -> Dict[str, str]:
        """Нормализовать названия колонок"""
        column_mapping = {}
        df_columns_lower = {col.lower(): col for col in df.columns}

        for standard_name, possible_names in ScheduleService.COLUMN_MAPPING.items():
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
    def _parse_time(time_value: any) -> Tuple[bool, Optional[time], Optional[str]]:
        """Парсинг времени"""
        if pd.isna(time_value):
            return False, None, "Время не указано"

        if isinstance(time_value, time):
            return True, time_value, None

        if isinstance(time_value, datetime):
            return True, time_value.time(), None

        time_str = str(time_value).strip()
        if not time_str:
            return False, None, "Время не указано"

        # Форматы времени: HH:MM, HH:MM:SS
        time_formats = ['%H:%M', '%H:%M:%S']
        for fmt in time_formats:
            try:
                parsed_time = datetime.strptime(time_str, fmt).time()
                return True, parsed_time, None
            except ValueError:
                continue

        return False, None, f"Неверный формат времени: {time_str}. Используйте HH:MM"

    @staticmethod
    def _parse_date(date_value: any) -> Tuple[bool, Optional[date], Optional[str]]:
        """Парсинг даты"""
        if pd.isna(date_value):
            return False, None, "Дата не указана"

        if isinstance(date_value, date):
            return True, date_value, None

        if isinstance(date_value, datetime):
            return True, date_value.date(), None

        date_str = str(date_value).strip()
        if not date_str:
            return False, None, "Дата не указана"

        date_formats = ['%Y-%m-%d', '%d.%m.%Y', '%d/%m/%Y', '%Y/%m/%d']
        for fmt in date_formats:
            try:
                parsed_date = datetime.strptime(date_str, fmt).date()
                return True, parsed_date, None
            except ValueError:
                continue

        return False, None, f"Неверный формат даты: {date_str}. Используйте YYYY-MM-DD или DD.MM.YYYY"

    @staticmethod
    async def _check_time_conflict(
        session: AsyncSession,
        lesson_date: date,
        start_time: time,
        end_time: time,
        group_id: int,
        teacher_id: int,
        exclude_lesson_id: Optional[int] = None
    ) -> Tuple[bool, Optional[str]]:
        """Проверка конфликтов времени"""
        # Проверка для группы
        query_group = select(Lesson).where(
            and_(
                Lesson.date == lesson_date,
                Lesson.group_id == group_id,
                or_(
                    and_(Lesson.start_time <= start_time, Lesson.end_time > start_time),
                    and_(Lesson.start_time < end_time, Lesson.end_time >= end_time),
                    and_(Lesson.start_time >= start_time, Lesson.end_time <= end_time)
                )
            )
        )
        if exclude_lesson_id:
            query_group = query_group.where(Lesson.id != exclude_lesson_id)
        
        result_group = await session.execute(query_group)
        conflict_group = result_group.scalar_one_or_none()
        if conflict_group:
            return False, f"Конфликт времени для группы: занятие уже запланировано на {conflict_group.start_time.strftime('%H:%M')}-{conflict_group.end_time.strftime('%H:%M')}"

        # Проверка для преподавателя
        query_teacher = select(Lesson).where(
            and_(
                Lesson.date == lesson_date,
                Lesson.teacher_id == teacher_id,
                or_(
                    and_(Lesson.start_time <= start_time, Lesson.end_time > start_time),
                    and_(Lesson.start_time < end_time, Lesson.end_time >= end_time),
                    and_(Lesson.start_time >= start_time, Lesson.end_time <= end_time)
                )
            )
        )
        if exclude_lesson_id:
            query_teacher = query_teacher.where(Lesson.id != exclude_lesson_id)
        
        result_teacher = await session.execute(query_teacher)
        conflict_teacher = result_teacher.scalar_one_or_none()
        if conflict_teacher:
            return False, f"Конфликт времени для преподавателя: занятие уже запланировано на {conflict_teacher.start_time.strftime('%H:%M')}-{conflict_teacher.end_time.strftime('%H:%M')}"

        return True, None

    @staticmethod
    async def import_schedule(
        session: AsyncSession,
        file_content: bytes,
        filename: str,
        clear_existing: bool = False
    ) -> Tuple[int, int, List[Dict[str, str]]]:
        """
        Импортировать расписание из файла

        Args:
            session: Сессия БД
            file_content: Содержимое файла
            filename: Имя файла
            clear_existing: Удалить существующие занятия для импортируемых дат

        Returns:
            Tuple[обработано, добавлено, список_ошибок]
        """
        errors = []
        imported_count = 0
        processed_count = 0

        try:
            # Парсим файл
            df = ScheduleService._parse_file(file_content, filename)

            if df.empty:
                return 0, 0, [{"row": 0, "error": "Файл пуст"}]

            # Нормализуем названия колонок
            column_mapping = ScheduleService._normalize_column_names(df)

            # Проверяем наличие обязательных колонок
            required_columns = ['date', 'start_time', 'end_time', 'group', 'subject', 'teacher']
            missing_columns = [col for col in required_columns if col not in column_mapping]
            if missing_columns:
                return 0, 0, [{"row": 0, "error": f"Отсутствуют обязательные колонки: {', '.join(missing_columns)}"}]

            # Получаем все группы
            groups_result = await session.execute(select(Group))
            groups_by_name = {g.name: g for g in groups_result.scalars().all()}
            groups_by_code = {g.code: g for g in groups_result.scalars().all()}

            # Получаем всех преподавателей с предметами
            teachers_result = await session.execute(
                select(Teacher).options(selectinload(Teacher.teacher_subjects))
            )
            teachers_by_name = {t.full_name: t for t in teachers_result.scalars().all()}

            # Собираем уникальные даты для очистки
            dates_to_clear = set()
            if clear_existing:
                for index, row in df.iterrows():
                    date_value = row.get(column_mapping.get('date', ''), None)
                    date_valid, date_parsed, _ = ScheduleService._parse_date(date_value)
                    if date_valid and date_parsed:
                        dates_to_clear.add(date_parsed)

                # Удаляем существующие занятия для этих дат
                if dates_to_clear:
                    await session.execute(
                        delete(Lesson).where(Lesson.date.in_(dates_to_clear))
                    )
                    await session.flush()

            # Обрабатываем каждую строку
            for index, row in df.iterrows():
                processed_count += 1
                row_num = index + 2  # +2: индекс с 0, строки с 1, плюс заголовок

                try:
                    # Парсинг даты
                    date_value = row[column_mapping['date']]
                    date_valid, lesson_date, date_error = ScheduleService._parse_date(date_value)
                    if not date_valid:
                        errors.append({"row": row_num, "error": f"Дата: {date_error}"})
                        continue

                    # Парсинг времени начала
                    start_time_value = row[column_mapping['start_time']]
                    start_valid, start_time, start_error = ScheduleService._parse_time(start_time_value)
                    if not start_valid:
                        errors.append({"row": row_num, "error": f"Время начала: {start_error}"})
                        continue

                    # Парсинг времени конца
                    end_time_value = row[column_mapping['end_time']]
                    end_valid, end_time, end_error = ScheduleService._parse_time(end_time_value)
                    if not end_valid:
                        errors.append({"row": row_num, "error": f"Время конца: {end_error}"})
                        continue

                    # Проверка: start_time < end_time
                    if start_time >= end_time:
                        errors.append({"row": row_num, "error": "Время начала должно быть меньше времени конца"})
                        continue

                    # Группа
                    group_identifier = str(row[column_mapping['group']]).strip()
                    group = groups_by_name.get(group_identifier)
                    if not group:
                        group = groups_by_code.get(group_identifier)
                    if not group:
                        errors.append({"row": row_num, "error": f"Группа '{group_identifier}' не найдена"})
                        continue

                    # Предмет
                    subject_name = str(row[column_mapping['subject']]).strip()
                    if not subject_name or subject_name.lower() in ['nan', 'none', '']:
                        errors.append({"row": row_num, "error": "Предмет не указан"})
                        continue

                    # Преподаватель
                    teacher_name = str(row[column_mapping['teacher']]).strip()
                    teacher = teachers_by_name.get(teacher_name)
                    if not teacher:
                        errors.append({"row": row_num, "error": f"Преподаватель '{teacher_name}' не найден"})
                        continue

                    # Проверка: преподаватель ведёт этот предмет
                    teacher_subjects = [ts.subject for ts in teacher.teacher_subjects]
                    if subject_name not in teacher_subjects:
                        errors.append({"row": row_num, "error": f"Преподаватель '{teacher_name}' не ведёт предмет '{subject_name}'"})
                        continue

                    # Кабинет (опционально)
                    room = None
                    if 'room' in column_mapping:
                        room_value = row.get(column_mapping['room'], None)
                        if not pd.isna(room_value):
                            room = str(room_value).strip()

                    # Проверка конфликтов времени (только если не очищали)
                    if not clear_existing:
                        conflict_valid, conflict_error = await ScheduleService._check_time_conflict(
                            session, lesson_date, start_time, end_time, group.id, teacher.id
                        )
                        if not conflict_valid:
                            errors.append({"row": row_num, "error": conflict_error})
                            continue

                    # Создаём занятие
                    lesson = Lesson(
                        date=lesson_date,
                        start_time=start_time,
                        end_time=end_time,
                        group_id=group.id,
                        teacher_id=teacher.id,
                        current_teacher_id=None,  # Изначально нет замены
                        is_replaced=False,  # Изначально нет замены
                        subject=subject_name,
                        room=room
                    )
                    session.add(lesson)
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
    async def clear_schedule(
        session: AsyncSession,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None
    ) -> int:
        """Удалить занятия за период"""
        query = delete(Lesson)
        
        filters = []
        if date_from:
            filters.append(Lesson.date >= date_from)
        if date_to:
            filters.append(Lesson.date <= date_to)
        
        if filters:
            query = query.where(and_(*filters))
        
        result = await session.execute(query)
        await session.commit()
        return result.rowcount

    @staticmethod
    def generate_template() -> bytes:
        """Генерировать шаблон Excel для импорта расписания"""
        from datetime import date
        today = date.today()
        # Используем текущий год и ближайший понедельник
        days_ahead = 0 - today.weekday()  # 0 = понедельник
        if days_ahead <= 0:
            days_ahead += 7
        next_monday = today + timedelta(days=days_ahead)
        
        df = pd.DataFrame(columns=['Дата', 'Время начала', 'Время конца', 'Группа', 'Предмет', 'Преподаватель', 'Кабинет'])
        df.loc[0] = [next_monday.strftime('%Y-%m-%d'), '09:00', '10:30', 'ИСП-21-1', 'Математика', 'Иванов Иван Иванович', '101']
        df.loc[1] = [next_monday.strftime('%Y-%m-%d'), '10:45', '12:15', 'ИСП-21-1', 'Физика', 'Петрова Анна Сергеевна', '202']

        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Расписание')

        output.seek(0)
        return output.read()
