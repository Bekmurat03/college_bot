"""
Сервис для работы с заменами преподавателей
"""
from typing import List, Optional
from datetime import date
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload
from bot.database.models import Replacement, Lesson, Teacher, LessonStatus


class ReplacementService:
    """Сервис для работы с заменами"""
    
    @staticmethod
    async def create_replacement(
        session: AsyncSession,
        lesson_id: int,
        replacement_teacher_id: int,
        created_by_id: int,
        reason: Optional[str] = None
    ) -> Replacement:
        """
        Создать замену преподавателя
        
        Args:
            session: Сессия БД
            lesson_id: ID урока
            replacement_teacher_id: ID заменяющего преподавателя
            created_by_id: ID пользователя, создавшего замену
            reason: Причина замены
        
        Returns:
            Созданная замена
        """
        # Получаем урок
        lesson = await session.get(Lesson, lesson_id)
        if not lesson:
            raise ValueError("Урок не найден")
        
        # Проверяем, что заменяющий не совпадает с оригинальным
        if lesson.teacher_id == replacement_teacher_id:
            raise ValueError("Нельзя назначить того же преподавателя на замену")
        
        # Проверяем, нет ли уже замены для этого урока
        existing = await session.execute(
            select(Replacement)
            .where(Replacement.lesson_id == lesson_id)
        )
        if existing.scalar_one_or_none():
            raise ValueError("Для этого урока уже назначена замена")
        
        # Создаём замену
        replacement = Replacement(
            lesson_id=lesson_id,
            original_teacher_id=lesson.teacher_id,
            replacement_teacher_id=replacement_teacher_id,
            created_by_id=created_by_id,
            reason=reason
        )
        
        session.add(replacement)
        await session.commit()
        await session.refresh(replacement)
        
        return replacement
    
    @staticmethod
    async def get_all_replacements(
        session: AsyncSession,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> List[Replacement]:
        """Получить все замены за период"""
        conditions = []
        
        if start_date or end_date:
            # Фильтруем через join с Lesson
            query = select(Replacement).join(Lesson)
            
            if start_date:
                conditions.append(Lesson.date >= start_date)
            if end_date:
                conditions.append(Lesson.date <= end_date)
            
            if conditions:
                query = query.where(and_(*conditions))
        else:
            query = select(Replacement)
        
        result = await session.execute(
            query.options(
                selectinload(Replacement.lesson).selectinload(Lesson.group),
                selectinload(Replacement.lesson).selectinload(Lesson.teacher),
                selectinload(Replacement.original_teacher),
                selectinload(Replacement.replacement_teacher)
            ).order_by(Replacement.created_at.desc())
        )
        return list(result.scalars().all())
    
    @staticmethod
    async def get_upcoming_replacements(
        session: AsyncSession,
        limit: int = 10
    ) -> List[Replacement]:
        """Получить ближайшие замены"""
        today = date.today()
        
        result = await session.execute(
            select(Replacement)
            .join(Lesson)
            .where(Lesson.date >= today)
            .options(
                selectinload(Replacement.lesson).selectinload(Lesson.group),
                selectinload(Replacement.lesson).selectinload(Lesson.teacher),
                selectinload(Replacement.original_teacher),
                selectinload(Replacement.replacement_teacher)
            )
            .order_by(Lesson.date, Lesson.start_time)
            .limit(limit)
        )
        return list(result.scalars().all())
    
    @staticmethod
    async def get_lessons_for_replacement(
        session: AsyncSession,
        teacher_id: int,
        target_date: Optional[date] = None
    ) -> List[Lesson]:
        """
        Получить уроки, которые можно заменить (уроки указанного преподавателя)
        """
        conditions = [Lesson.teacher_id == teacher_id]
        
        if target_date:
            conditions.append(Lesson.date == target_date)
        else:
            # Только будущие уроки
            from datetime import date as date_type
            conditions.append(Lesson.date >= date_type.today())
        
        result = await session.execute(
            select(Lesson)
            .where(and_(*conditions))
            .options(
                selectinload(Lesson.group),
                selectinload(Lesson.teacher)
            )
            .where(Lesson.status == LessonStatus.SCHEDULED)
            .order_by(Lesson.date, Lesson.start_time)
        )
        return list(result.scalars().all())

