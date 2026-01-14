"""
Сервис для управления семестрами и архивацией
"""
from datetime import date, datetime
from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from sqlalchemy.orm import selectinload

# Импортируем модели из bot
import sys
from pathlib import Path
bot_path = Path(__file__).resolve().parent.parent.parent.parent / "bot"
sys.path.insert(0, str(bot_path))

from bot.database.models import (
    Semester, LessonArchive, AttendanceArchive, ReplacementArchive,
    Lesson, Attendance, Replacement, Group
)


class SemesterService:
    """Сервис для работы с семестрами"""
    
    @staticmethod
    async def close_semester(
        session: AsyncSession,
        semester_name: str,
        start_date: date,
        end_date: date
    ) -> Dict[str, Any]:
        """
        Закрыть текущий семестр и создать архив
        
        Процесс:
        1. Создать запись Semester
        2. Скопировать lessons → lessons_archive
        3. Скопировать attendance → attendance_archive
        4. Скопировать replacements → replacements_archive
        5. Очистить рабочие таблицы
        6. Деактивировать все группы
        7. Создать новый активный семестр
        
        Args:
            session: Сессия БД
            semester_name: Название семестра (например: "Осень 2025")
            start_date: Дата начала семестра
            end_date: Дата окончания семестра
        
        Returns:
            Статистика архивации
        """
        try:
            # 1. Создаём запись семестра
            semester = Semester(
                name=semester_name,
                start_date=start_date,
                end_date=end_date,
                is_active=False,
                closed_at=datetime.utcnow()
            )
            session.add(semester)
            await session.flush()  # Получаем ID семестра
            
            # 2. Копируем уроки в архив
            result = await session.execute(select(Lesson))
            lessons = result.scalars().all()
            
            lesson_mapping = {}  # {old_id: new_archive_id}
            
            for lesson in lessons:
                lesson_archive = LessonArchive(
                    semester_id=semester.id,
                    original_lesson_id=lesson.id,
                    teacher_id=lesson.teacher_id,
                    current_teacher_id=lesson.current_teacher_id,
                    group_id=lesson.group_id,
                    subject=lesson.subject,
                    room=lesson.room,
                    date=lesson.date,
                    start_time=lesson.start_time,
                    end_time=lesson.end_time,
                    status=lesson.status.value if hasattr(lesson.status, 'value') else str(lesson.status),
                    is_replaced=lesson.is_replaced,
                    started_at=lesson.started_at,
                    completed_at=lesson.completed_at,
                    created_at=lesson.created_at
                )
                session.add(lesson_archive)
                await session.flush()
                lesson_mapping[lesson.id] = lesson_archive.id
            
            # 3. Копируем посещаемость в архив
            result = await session.execute(select(Attendance))
            attendances = result.scalars().all()
            
            for attendance in attendances:
                if attendance.lesson_id in lesson_mapping:
                    attendance_archive = AttendanceArchive(
                        semester_id=semester.id,
                        lesson_archive_id=lesson_mapping[attendance.lesson_id],
                        original_attendance_id=attendance.id,
                        original_lesson_id=attendance.lesson_id,
                        student_id=attendance.student_id,
                        status=attendance.status.value if hasattr(attendance.status, 'value') else str(attendance.status),
                        is_late=attendance.is_late,
                        created_at=attendance.created_at
                    )
                    session.add(attendance_archive)
            
            # 4. Копируем замены в архив
            result = await session.execute(select(Replacement))
            replacements = result.scalars().all()
            
            for replacement in replacements:
                replacement_archive = ReplacementArchive(
                    semester_id=semester.id,
                    original_replacement_id=replacement.id,
                    original_lesson_id=replacement.lesson_id,
                    original_teacher_id=replacement.original_teacher_id,
                    replacement_teacher_id=replacement.replacement_teacher_id,
                    reason=replacement.reason,
                    created_at=replacement.created_at,
                    created_by_id=replacement.created_by_id
                )
                session.add(replacement_archive)
            
            # Сохраняем архив
            await session.flush()
            
            # 5. Очищаем рабочие таблицы
            await session.execute(delete(Attendance))
            await session.execute(delete(Replacement))
            await session.execute(delete(Lesson))
            
            # 6. Коммитим транзакцию
            await session.commit()
            
            # Статистика
            return {
                "success": True,
                "semester_id": semester.id,
                "semester_name": semester_name,
                "lessons_archived": len(lessons),
                "attendances_archived": len(attendances),
                "replacements_archived": len(replacements)
            }
            
        except Exception as e:
            await session.rollback()
            return {
                "success": False,
                "error": str(e)
            }
    
    @staticmethod
    async def get_semesters_list(session: AsyncSession) -> List[Dict[str, Any]]:
        """
        Получить список всех семестров
        
        Returns:
            Список семестров с статистикой
        """
        result = await session.execute(
            select(Semester)
            .order_by(Semester.end_date.desc())
        )
        semesters = result.scalars().all()
        
        semesters_list = []
        
        for semester in semesters:
            # Подсчитываем статистику
            result = await session.execute(
                select(LessonArchive)
                .where(LessonArchive.semester_id == semester.id)
            )
            lessons_count = len(result.scalars().all())
            
            result = await session.execute(
                select(AttendanceArchive)
                .where(AttendanceArchive.semester_id == semester.id)
            )
            attendances_count = len(result.scalars().all())
            
            result = await session.execute(
                select(ReplacementArchive)
                .where(ReplacementArchive.semester_id == semester.id)
            )
            replacements_count = len(result.scalars().all())
            
            semesters_list.append({
                "id": semester.id,
                "name": semester.name,
                "start_date": semester.start_date.isoformat(),
                "end_date": semester.end_date.isoformat(),
                "is_active": semester.is_active,
                "closed_at": semester.closed_at.isoformat() if semester.closed_at else None,
                "lessons_count": lessons_count,
                "attendances_count": attendances_count,
                "replacements_count": replacements_count
            })
        
        return semesters_list
    
    @staticmethod
    async def get_semester_report(
        session: AsyncSession,
        semester_id: int
    ) -> Optional[Dict[str, Any]]:
        """
        Получить отчёт по семестру
        
        Returns:
            Детальная статистика семестра
        """
        # Получаем семестр
        semester = await session.get(Semester, semester_id)
        if not semester:
            return None
        
        # Получаем уроки
        result = await session.execute(
            select(LessonArchive)
            .where(LessonArchive.semester_id == semester_id)
        )
        lessons = result.scalars().all()
        
        # Получаем посещаемость
        result = await session.execute(
            select(AttendanceArchive)
            .where(AttendanceArchive.semester_id == semester_id)
        )
        attendances = result.scalars().all()
        
        # Получаем замены
        result = await session.execute(
            select(ReplacementArchive)
            .where(ReplacementArchive.semester_id == semester_id)
        )
        replacements = result.scalars().all()
        
        # Подсчитываем статистику посещаемости
        present_count = sum(1 for a in attendances if a.status == "present")
        absent_count = sum(1 for a in attendances if a.status == "absent")
        late_count = sum(1 for a in attendances if a.status == "late")
        
        total_records = len(attendances)
        attendance_rate = round((present_count / total_records * 100), 2) if total_records > 0 else 0
        
        # Группируем уроки по предметам
        subjects = {}
        for lesson in lessons:
            if lesson.subject not in subjects:
                subjects[lesson.subject] = 0
            subjects[lesson.subject] += 1
        
        return {
            "semester": {
                "id": semester.id,
                "name": semester.name,
                "start_date": semester.start_date.isoformat(),
                "end_date": semester.end_date.isoformat(),
                "closed_at": semester.closed_at.isoformat() if semester.closed_at else None
            },
            "statistics": {
                "total_lessons": len(lessons),
                "total_attendances": total_records,
                "total_replacements": len(replacements),
                "present_count": present_count,
                "absent_count": absent_count,
                "late_count": late_count,
                "attendance_rate": attendance_rate
            },
            "subjects": subjects
        }
    
    @staticmethod
    async def create_new_semester(
        session: AsyncSession,
        semester_name: str,
        start_date: date
    ) -> Semester:
        """
        Создать новый активный семестр
        
        Args:
            session: Сессия БД
            semester_name: Название семестра
            start_date: Дата начала
        
        Returns:
            Созданный семестр
        """
        # Деактивируем все существующие семестры
        result = await session.execute(select(Semester))
        existing_semesters = result.scalars().all()
        for sem in existing_semesters:
            sem.is_active = False
        
        # Создаём новый активный семестр
        # Конец семестра - через 6 месяцев
        from datetime import timedelta
        end_date = start_date + timedelta(days=180)
        
        new_semester = Semester(
            name=semester_name,
            start_date=start_date,
            end_date=end_date,
            is_active=True
        )
        session.add(new_semester)
        await session.commit()
        
        return new_semester
