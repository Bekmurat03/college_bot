"""
Сервис для системного администратора: загрузка расписания из Excel/CSV
"""
from typing import List, Dict, Optional, Tuple, Set
from datetime import date, time, datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from sqlalchemy.orm import selectinload
from bot.database.models import Lesson, Teacher, Group, LessonStatus
import io
import pandas as pd


class ScheduleImportService:
    """Сервис для импорта расписания"""
    
    # Маппинг колонок (можно настраивать)
    COLUMN_MAPPING = {
        'teacher': ['преподаватель', 'teacher', 'оқытушы', 'преподаватель_фио', 'фио преподавателя'],
        'group': ['группа', 'group', 'топ', 'group_name', 'код группы', 'code'],
        'subject': ['предмет', 'subject', 'пән', 'дисциплина'],
        'room': ['кабинет', 'room', 'каб', 'аудитория', 'cabinet'],
        'date': ['дата', 'date', 'күн'],
        'start_time': ['время начала', 'время_начала', 'start_time', 'начало', 'start', 'басталу', 'time_start'],
        'end_time': ['время конца', 'время окончания', 'время_окончания', 'end_time', 'окончание', 'end', 'аяқталу', 'time_end'],
    }
    
    @staticmethod
    def _normalize_column_names(df: pd.DataFrame) -> Dict[str, str]:
        """
        Нормализовать названия колонок (привести к нижнему регистру и найти соответствия)
        
        Returns:
            Словарь {нормализованное_название: оригинальное_название}
        """
        column_mapping = {}
        df_columns_lower = {col.lower(): col for col in df.columns}
        
        for standard_name, possible_names in ScheduleImportService.COLUMN_MAPPING.items():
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
            # Пробуем разные кодировки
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
    def _parse_date(date_str) -> Optional[date]:
        """Парсинг даты из разных форматов"""
        if pd.isna(date_str):
            return None
        
        if isinstance(date_str, date):
            return date_str
        
        if isinstance(date_str, datetime):
            return date_str.date()
        
        date_str = str(date_str).strip()
        
        # Пробуем разные форматы
        formats = ['%d.%m.%Y', '%Y-%m-%d', '%d/%m/%Y', '%Y.%m.%d']
        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt).date()
            except ValueError:
                continue
        
        raise ValueError(f"Не удалось распарсить дату: {date_str}")
    
    @staticmethod
    def _parse_time(time_str) -> Optional[time]:
        """Парсинг времени из разных форматов"""
        if pd.isna(time_str):
            return None
        
        if isinstance(time_str, time):
            return time_str
        
        if isinstance(time_str, datetime):
            return time_str.time()
        
        time_str = str(time_str).strip()
        
        # Пробуем разные форматы
        formats = ['%H:%M', '%H:%M:%S', '%H.%M']
        for fmt in formats:
            try:
                return datetime.strptime(time_str, fmt).time()
            except ValueError:
                continue
        
        raise ValueError(f"Не удалось распарсить время: {time_str}")
    
    @staticmethod
    async def _check_time_overlap(
        session: AsyncSession,
        teacher_id: Optional[int],
        group_id: Optional[int],
        lesson_date: date,
        start_time: time,
        end_time: time,
        exclude_lesson_id: Optional[int] = None
    ) -> Optional[str]:
        """
        Проверить пересечение времени у преподавателя или группы
        
        Returns:
            Сообщение об ошибке или None
        """
        conditions = [
            Lesson.date == lesson_date,
            or_(
                and_(Lesson.start_time < end_time, Lesson.end_time > start_time)
            )
        ]
        
        if exclude_lesson_id:
            conditions.append(Lesson.id != exclude_lesson_id)
        
        # Проверяем пересечение у преподавателя
        if teacher_id:
            teacher_conditions = conditions + [Lesson.teacher_id == teacher_id]
            existing_teacher = await session.execute(
                select(Lesson).where(and_(*teacher_conditions))
            )
            if existing_teacher.scalar_one_or_none():
                return "Пересечение времени у преподавателя"
        
        # Проверяем пересечение у группы
        if group_id:
            group_conditions = conditions + [Lesson.group_id == group_id]
            existing_group = await session.execute(
                select(Lesson).where(and_(*group_conditions))
            )
            if existing_group.scalar_one_or_none():
                return "Пересечение времени у группы"
        
        return None
    
    @staticmethod
    async def import_schedule(
        session: AsyncSession,
        file_content: bytes,
        filename: str,
        update_existing: bool = True
    ) -> Tuple[int, int, List[Dict[str, str]]]:
        """
        Импортировать расписание из файла
        
        Args:
            session: Сессия БД
            file_content: Содержимое файла
            filename: Имя файла
            update_existing: Если True, удаляет старые занятия за те же даты
        
        Returns:
            Tuple[обработано_строк, добавлено_записей, список_ошибок]
        """
        errors = []
        processed_count = 0
        imported_count = 0
        dates_to_update: Set[date] = set()
        
        try:
            # Парсим файл
            df = ScheduleImportService._parse_file(file_content, filename)
            
            if df.empty:
                return 0, 0, [{"row": 0, "error": "Файл пуст"}]
            
            # Нормализуем названия колонок
            column_mapping = ScheduleImportService._normalize_column_names(df)
            
            # Проверяем наличие обязательных колонок
            required_columns = ['teacher', 'group', 'subject', 'date', 'start_time', 'end_time']
            missing_columns = [col for col in required_columns if col not in column_mapping]
            
            if missing_columns:
                return 0, 0, [{"row": 0, "error": f"Отсутствуют обязательные колонки: {', '.join(missing_columns)}"}]
            
            # Загружаем справочники для валидации
            teachers_result = await session.execute(
                select(Teacher).options(selectinload(Teacher.user))
            )
            teachers_by_name = {t.full_name.lower(): t for t in teachers_result.scalars().all()}
            
            groups_result = await session.execute(select(Group))
            groups_by_name = {g.name.lower(): g for g in groups_result.scalars().all()}
            groups_by_code = {g.code.lower(): g for g in groups_result.scalars().all() if g.code}
            
            # Собираем все предметы из системы для валидации
            subjects_result = await session.execute(
                select(Lesson.subject).distinct()
            )
            existing_subjects = {s[0].lower() for s in subjects_result.all()}
            
            # Получаем предметы из teacher_subjects
            from bot.database.models import TeacherSubject
            teacher_subjects_result = await session.execute(
                select(TeacherSubject.subject).distinct()
            )
            existing_subjects.update({s[0].lower() for s in teacher_subjects_result.all()})
            
            # Обрабатываем каждую строку
            for idx, row in df.iterrows():
                row_num = idx + 2  # Учитываем заголовок
                processed_count += 1
                
                try:
                    # Извлекаем данные
                    teacher_name = str(row[column_mapping['teacher']]).strip()
                    group_identifier = str(row[column_mapping['group']]).strip()
                    subject = str(row[column_mapping['subject']]).strip()
                    
                    date_str = row[column_mapping['date']]
                    lesson_date = ScheduleImportService._parse_date(date_str)
                    
                    start_time_str = row[column_mapping['start_time']]
                    start_time = ScheduleImportService._parse_time(start_time_str)
                    
                    end_time_str = row[column_mapping['end_time']]
                    end_time = ScheduleImportService._parse_time(end_time_str)
                    
                    room = None
                    if 'room' in column_mapping:
                        room_val = row[column_mapping['room']]
                        if not pd.isna(room_val):
                            room = str(room_val).strip()
                    
                    # Валидация
                    teacher = teachers_by_name.get(teacher_name.lower())
                    if not teacher:
                        errors.append({"row": row_num, "error": f"Преподаватель '{teacher_name}' не найден"})
                        continue
                    
                    # Ищем группу по имени или коду
                    group = groups_by_name.get(group_identifier.lower())
                    if not group:
                        group = groups_by_code.get(group_identifier.lower())
                    if not group:
                        errors.append({"row": row_num, "error": f"Группа '{group_identifier}' не найдена"})
                        continue
                    
                    # Проверяем предмет (должен существовать в системе или у преподавателя)
                    subject_lower = subject.lower()
                    if subject_lower not in existing_subjects:
                        # Проверяем, есть ли предмет у преподавателя
                        teacher_subjects_result = await session.execute(
                            select(TeacherSubject).where(
                                TeacherSubject.teacher_id == teacher.id,
                                TeacherSubject.subject.ilike(subject)
                            )
                        )
                        if not teacher_subjects_result.scalar_one_or_none():
                            errors.append({"row": row_num, "error": f"Предмет '{subject}' не найден в системе"})
                            continue
                    
                    if not lesson_date:
                        errors.append({"row": row_num, "error": "Некорректная дата"})
                        continue
                    
                    if not start_time or not end_time:
                        errors.append({"row": row_num, "error": "Некорректное время"})
                        continue
                    
                    if end_time <= start_time:
                        errors.append({"row": row_num, "error": "Время окончания должно быть позже времени начала"})
                        continue
                    
                    # Проверяем пересечения
                    overlap_error = await ScheduleImportService._check_time_overlap(
                        session, teacher.id, group.id, lesson_date, start_time, end_time
                    )
                    if overlap_error:
                        errors.append({"row": row_num, "error": overlap_error})
                        continue
                    
                    # Собираем даты для обновления
                    if update_existing:
                        dates_to_update.add(lesson_date)
                    
                    # Создаём урок
                    lesson = Lesson(
                        teacher_id=teacher.id,
                        group_id=group.id,
                        subject=subject,
                        room=room,
                        date=lesson_date,
                        start_time=start_time,
                        end_time=end_time,
                        status=LessonStatus.SCHEDULED
                    )
                    session.add(lesson)
                    imported_count += 1
                    
                except ValueError as ve:
                    errors.append({"row": row_num, "error": str(ve)})
                    continue
                except Exception as e:
                    errors.append({"row": row_num, "error": f"Неизвестная ошибка: {str(e)}"})
                    continue
            
            # Если нужно обновить расписание, удаляем старые занятия за эти даты
            # Удаляем ДО добавления новых, чтобы избежать конфликтов
            if update_existing and dates_to_update:
                from sqlalchemy import delete as sql_delete
                await session.execute(
                    sql_delete(Lesson).where(Lesson.date.in_(list(dates_to_update)))
                )
            
            # Сохраняем изменения
            if imported_count > 0:
                await session.commit()
            
            return processed_count, imported_count, errors
            
        except Exception as e:
            await session.rollback()
            errors.append({"row": 0, "error": f"Критическая ошибка при обработке файла: {str(e)}"})
            return processed_count, 0, errors
    
    @staticmethod
    def generate_template() -> bytes:
        """
        Генерировать шаблон Excel для импорта расписания
        """
        df = pd.DataFrame(columns=[
            'Дата',
            'Время начала',
            'Время конца',
            'Группа',
            'Предмет',
            'Преподаватель',
            'Кабинет'
        ])
        df.loc[0] = ['2025-01-15', '09:00', '10:30', 'ИСП-21-1', 'Математика', 'Иванов Иван Иванович', '101']
        df.loc[1] = ['2025-01-15', '10:45', '12:15', 'ИСП-21-1', 'Физика', 'Петрова Анна Сергеевна', '102']
        
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Расписание')
        
        output.seek(0)
        return output.read()

