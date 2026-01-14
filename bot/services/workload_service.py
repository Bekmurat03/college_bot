"""
Сервис для расчёта нагрузки преподавателей
"""
from typing import Dict, List, Optional
from datetime import date, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func, or_
from sqlalchemy.orm import selectinload
from bot.database.models import (
    Teacher, Lesson, LessonStatus, Replacement
)


class WorkloadService:
    """Сервис для работы с нагрузкой преподавателей"""
    
    @staticmethod
    async def get_teacher_workload(
        session: AsyncSession,
        teacher_id: int,
        semester_start: Optional[date] = None,
        semester_end: Optional[date] = None
    ) -> Dict:
        """
        Получить нагрузку преподавателя за семестр
        
        ЛОГИКА РАСЧЁТА:
        - Всего пар = количество уроков где teacher_id (original) == teacher_id
        - Проведено = уроки где:
            * (is_replaced = false AND teacher_id == teacher_id) ИЛИ
            * (is_replaced = true AND current_teacher_id == teacher_id)
        - Отдал = количество Replacement где original_teacher_id == teacher_id
        - Принял = количество Replacement где replacement_teacher_id == teacher_id
        - Осталось = Всего пар - Отдал - Проведено как original
        
        Args:
            session: Сессия БД
            teacher_id: ID преподавателя
            semester_start: Начало семестра (если None - текущая дата)
            semester_end: Конец семестра (если None - текущая дата + 6 месяцев)
        
        Returns:
            Словарь с данными о нагрузке:
            {
                'teacher': Teacher,
                'total_lessons': int,      # Всего пар в семестре (оригинальных)
                'completed': int,          # Проведено (включая замены)
                'scheduled': int,          # Запланировано (осталось)
                'replacements_given': int, # Принял замен (заменял других)
                'replacements_taken': int  # Отдал замен (его заменяли)
            }
        """
        # Определяем границы семестра
        today = date.today()
        if semester_start is None:
            semester_start = today
        if semester_end is None:
            # Примерно 6 месяцев вперёд
            semester_end = today + timedelta(days=180)
        
        # Получаем преподавателя
        teacher = await session.get(Teacher, teacher_id)
        if not teacher:
            return {}
        
        # 1. ВСЕГО ПАР (оригинальных) - где teacher_id == teacher_id
        total_lessons_result = await session.execute(
            select(func.count(Lesson.id))
            .where(
                and_(
                    Lesson.teacher_id == teacher_id,
                    Lesson.date >= semester_start,
                    Lesson.date <= semester_end
                )
            )
        )
        total_lessons = total_lessons_result.scalar() or 0
        
        # 2. ПРОВЕДЕНО - уроки где:
        # (is_replaced = false AND teacher_id == teacher_id AND status = COMPLETED) ИЛИ
        # (is_replaced = true AND current_teacher_id == teacher_id AND status = COMPLETED)
        completed_result = await session.execute(
            select(func.count(Lesson.id))
            .where(
                and_(
                    Lesson.date >= semester_start,
                    Lesson.date <= semester_end,
                    Lesson.status == LessonStatus.COMPLETED,
                    or_(
                        # Провёл сам (без замены)
                        and_(
                            Lesson.is_replaced == False,
                            Lesson.teacher_id == teacher_id
                        ),
                        # Провёл как замена
                        and_(
                            Lesson.is_replaced == True,
                            Lesson.current_teacher_id == teacher_id
                        )
                    )
                )
            )
        )
        completed = completed_result.scalar() or 0
        
        # 3. ЗАПЛАНИРОВАНО (осталось) - уроки где:
        # (is_replaced = false AND teacher_id == teacher_id AND status IN (SCHEDULED, STARTED)) ИЛИ
        # (is_replaced = true AND current_teacher_id == teacher_id AND status IN (SCHEDULED, STARTED))
        scheduled_result = await session.execute(
            select(func.count(Lesson.id))
            .where(
                and_(
                    Lesson.date >= semester_start,
                    Lesson.date <= semester_end,
                    Lesson.status.in_([LessonStatus.SCHEDULED, LessonStatus.STARTED]),
                    or_(
                        # Запланирован для него (без замены)
                        and_(
                            Lesson.is_replaced == False,
                            Lesson.teacher_id == teacher_id
                        ),
                        # Запланирован как замена
                        and_(
                            Lesson.is_replaced == True,
                            Lesson.current_teacher_id == teacher_id
                        )
                    )
                )
            )
        )
        scheduled = scheduled_result.scalar() or 0
        
        # 4. ПРИНЯЛ ЗАМЕН (заменял других) - где replacement_teacher_id == teacher_id
        replacements_given_result = await session.execute(
            select(func.count(Replacement.id))
            .join(Lesson, Replacement.lesson_id == Lesson.id)
            .where(
                and_(
                    Replacement.replacement_teacher_id == teacher_id,
                    Lesson.date >= semester_start,
                    Lesson.date <= semester_end
                )
            )
        )
        replacements_given = replacements_given_result.scalar() or 0
        
        # 5. ОТДАЛ ЗАМЕН (его заменяли) - где original_teacher_id == teacher_id
        replacements_taken_result = await session.execute(
            select(func.count(Replacement.id))
            .join(Lesson, Replacement.lesson_id == Lesson.id)
            .where(
                and_(
                    Replacement.original_teacher_id == teacher_id,
                    Lesson.date >= semester_start,
                    Lesson.date <= semester_end
                )
            )
        )
        replacements_taken = replacements_taken_result.scalar() or 0
        
        return {
            'teacher': teacher,
            'total_lessons': total_lessons,
            'completed': completed,
            'scheduled': scheduled,
            'remaining': scheduled,  # Алиас для ясности
            'replacements_given': replacements_given,  # Принял (заменял других)
            'replacements_taken': replacements_taken   # Отдал (его заменяли)
        }
    
    @staticmethod
    async def get_all_teachers_workload(
        session: AsyncSession,
        semester_start: Optional[date] = None,
        semester_end: Optional[date] = None
    ) -> List[Dict]:
        """
        Получить нагрузку всех преподавателей
        
        Returns:
            Список словарей с нагрузкой каждого преподавателя
        """
        # Получаем всех преподавателей
        teachers_result = await session.execute(
            select(Teacher)
            .order_by(Teacher.full_name)
        )
        teachers = list(teachers_result.scalars().all())
        
        # Для каждого преподавателя получаем нагрузку
        workloads = []
        for teacher in teachers:
            workload = await WorkloadService.get_teacher_workload(
                session, teacher.id, semester_start, semester_end
            )
            workloads.append(workload)
        
        return workloads

