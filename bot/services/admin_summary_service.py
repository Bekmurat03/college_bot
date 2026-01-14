"""
Сервис для администрации: сводка по колледжу
"""
from typing import Dict, List
from datetime import date, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload
from bot.database.models import (
    Group, Student, Attendance, AttendanceStatus, Replacement, Lesson
)
from bot.services.admin_group_service import AdminGroupService


class AdminSummaryService:
    """Сервис для администрации: сводка"""
    
    @staticmethod
    async def get_college_summary(
        session: AsyncSession,
        period_days: int = 30
    ) -> Dict:
        """
        Получить сводку по колледжу
        
        Returns:
            {
                'total_groups': int,
                'total_students': int,
                'overall_attendance_percentage': float,
                'total_replacements': int,
                'problem_groups': List[Dict]  # [{group_name, problem}]
            }
        """
        today = date.today()
        start_date = today - timedelta(days=period_days)
        
        # Общее количество групп
        groups_result = await session.execute(
            select(func.count(Group.id))
        )
        total_groups = groups_result.scalar() or 0
        
        # Общее количество студентов
        students_result = await session.execute(
            select(func.count(Student.id))
        )
        total_students = students_result.scalar() or 0
        
        # Общая посещаемость
        attendance_result = await session.execute(
            select(
                Attendance.status,
                func.count(Attendance.id).label("count")
            )
            .join(Lesson, Attendance.lesson_id == Lesson.id)
            .where(
                and_(
                    Lesson.date >= start_date,
                    Lesson.date <= today
                )
            )
            .group_by(Attendance.status)
        )
        
        attendance_stats = {}
        total_records = 0
        for row in attendance_result.all():
            status = row[0].value
            count = row[1]
            attendance_stats[status] = count
            total_records += count
        
        present_count = attendance_stats.get('present', 0)
        overall_attendance = (present_count / total_records * 100) if total_records > 0 else 0.0
        
        # Количество замен
        replacements_result = await session.execute(
            select(func.count(Replacement.id))
            .join(Lesson, Replacement.lesson_id == Lesson.id)
            .where(
                and_(
                    Lesson.date >= start_date,
                    Lesson.date <= today
                )
            )
        )
        total_replacements = replacements_result.scalar() or 0
        
        # Проблемные группы
        problem_groups = []
        if total_groups > 0:
            groups_result = await session.execute(
                select(Group).order_by(Group.name)
            )
            groups = list(groups_result.scalars().all())
            
            for group in groups:
                stats = await AdminGroupService.get_group_detailed_statistics(
                    session, group.id, period_days
                )
                problems = stats.get('problems', [])
                if problems:
                    # Берём первую проблему как основную
                    problem_groups.append({
                        'name': group.name,
                        'problem': problems[0] if problems else None
                    })
        
        return {
            'total_groups': total_groups,
            'total_students': total_students,
            'overall_attendance_percentage': overall_attendance,
            'total_replacements': total_replacements,
            'problem_groups': problem_groups
        }

