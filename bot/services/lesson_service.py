from typing import List, Optional
from datetime import date, datetime, time
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from sqlalchemy.orm import selectinload
from bot.database.models import Lesson, Teacher, LessonStatus, Replacement


class LessonService:
    """Сервис для работы с занятиями"""
    
    @staticmethod
    async def get_teacher_lessons_today_tomorrow(
        session: AsyncSession,
        teacher_id: int
    ) -> List[Lesson]:
        """Получить занятия преподавателя на сегодня и завтра"""
        today = date.today()
        tomorrow = date(today.year, today.month, today.day + 1) if today.day < 28 else date(today.year + (1 if today.month == 12 else 0), (today.month % 12) + 1, 1)
        
        result = await session.execute(
            select(Lesson)
            .options(selectinload(Lesson.group))
            .where(
                and_(
                    Lesson.teacher_id == teacher_id,
                    or_(
                        Lesson.date == today,
                        Lesson.date == tomorrow
                    )
                )
            )
            .order_by(Lesson.date, Lesson.start_time)
        )
        return list(result.scalars().all())
    
    @staticmethod
    async def get_current_lesson(
        session: AsyncSession,
        teacher_id: int
    ) -> Optional[Lesson]:
        """Получить текущий активный урок преподавателя"""
        now = datetime.now()
        current_date = now.date()
        current_time = now.time()
        
        result = await session.execute(
            select(Lesson)
            .options(selectinload(Lesson.group))
            .where(
                and_(
                    Lesson.teacher_id == teacher_id,
                    Lesson.date == current_date,
                    Lesson.start_time <= current_time,
                    Lesson.end_time >= current_time,
                    Lesson.status.in_([LessonStatus.SCHEDULED, LessonStatus.STARTED])
                )
            )
            .order_by(Lesson.start_time)
            .limit(1)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def start_lesson(
        session: AsyncSession,
        lesson_id: int
    ) -> Lesson:
        """Начать урок"""
        lesson = await session.get(Lesson, lesson_id)
        if lesson:
            lesson.status = LessonStatus.STARTED
            lesson.started_at = datetime.utcnow()
            await session.commit()
            await session.refresh(lesson)
        return lesson
    
    @staticmethod
    async def complete_lesson(
        session: AsyncSession,
        lesson_id: int
    ) -> Lesson:
        """Завершить урок"""
        lesson = await session.get(Lesson, lesson_id)
        if lesson:
            lesson.status = LessonStatus.COMPLETED
            lesson.completed_at = datetime.utcnow()
            await session.commit()
            await session.refresh(lesson)
        return lesson
    
    @staticmethod
    async def get_lessons_by_date(
        session: AsyncSession,
        target_date: date
    ) -> List[Lesson]:
        """Получить все занятия на дату"""
        result = await session.execute(
            select(Lesson)
            .options(
                selectinload(Lesson.teacher),
                selectinload(Lesson.group)
            )
            .where(Lesson.date == target_date)
            .order_by(Lesson.start_time)
        )
        return list(result.scalars().all())
    
    @staticmethod
    async def get_ongoing_lessons(
        session: AsyncSession
    ) -> List[Lesson]:
        """Получить все текущие занятия"""
        now = datetime.now()
        current_date = now.date()
        current_time = now.time()
        
        result = await session.execute(
            select(Lesson)
            .options(
                selectinload(Lesson.teacher),
                selectinload(Lesson.group)
            )
            .where(
                and_(
                    Lesson.date == current_date,
                    Lesson.start_time <= current_time,
                    Lesson.end_time >= current_time,
                    Lesson.status.in_([LessonStatus.SCHEDULED, LessonStatus.STARTED])
                )
            )
            .order_by(Lesson.start_time)
        )
        return list(result.scalars().all())
    
    @staticmethod
    async def get_teacher_replacements(
        session: AsyncSession,
        teacher_id: int,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> List[Replacement]:
        """Получить замены преподавателя (где он заменяет или его заменяют)"""
        conditions = [
            or_(
                Replacement.original_teacher_id == teacher_id,
                Replacement.replacement_teacher_id == teacher_id
            )
        ]
        
        # TODO: Добавить фильтрацию по датам через join с Lesson
        
        result = await session.execute(
            select(Replacement)
            .options(
                selectinload(Replacement.lesson).selectinload(Lesson.group),
                selectinload(Replacement.original_teacher),
                selectinload(Replacement.replacement_teacher)
            )
            .where(and_(*conditions))
        )
        return list(result.scalars().all())

