"""
Сервис для работы администрации с группами
"""
from typing import List, Dict, Optional
from datetime import date, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from sqlalchemy.orm import selectinload
from bot.database.models import (
    Group, Student, Absence, AbsenceReason,
    Attendance, AttendanceStatus, Lesson
)


class AdminGroupService:
    """Сервис для администрации: работа с группами"""
    
    @staticmethod
    async def get_all_groups(session: AsyncSession) -> List[Group]:
        """Получить все группы"""
        result = await session.execute(
            select(Group)
            .options(selectinload(Group.students))
            .order_by(Group.name)
        )
        return list(result.scalars().all())
    
    @staticmethod
    async def get_group_detailed_statistics(
        session: AsyncSession,
        group_id: int,
        period_days: int = 30
    ) -> Dict:
        """
        Получить детальную статистику группы для администрации
        
        Returns:
            {
                'group': Group,
                'total_students': int,
                'attendance_stats': dict,
                'absence_stats': dict,
                'problems': List[str],  # Проблемные ситуации
                'attendance_percentage': float  # Процент посещаемости
            }
        """
        group = await session.get(Group, group_id)
        if not group:
            return {}
        
        today = date.today()
        start_date = today - timedelta(days=period_days)
        
        # Получаем студентов группы
        students_result = await session.execute(
            select(Student)
            .where(Student.group_id == group_id)
        )
        students = list(students_result.scalars().all())
        student_ids = [s.id for s in students]
        
        if not student_ids:
            return {
                'group': group,
                'total_students': 0,
                'attendance_stats': {},
                'absence_stats': {},
                'problems': [],
                'attendance_percentage': 0.0
            }
        
        # Статистика посещаемости
        attendance_result = await session.execute(
            select(
                Attendance.status,
                func.count(Attendance.id).label("count")
            )
            .join(Lesson, Attendance.lesson_id == Lesson.id)
            .where(
                and_(
                    Attendance.student_id.in_(student_ids),
                    Lesson.date >= start_date,
                    Lesson.date <= today
                )
            )
            .group_by(Attendance.status)
        )
        
        attendance_stats = {}
        total_attendance_records = 0
        for row in attendance_result.all():
            status = row[0].value
            count = row[1]
            attendance_stats[status] = count
            total_attendance_records += count
        
        # Статистика отсутствий
        absences_result = await session.execute(
            select(
                Absence.reason,
                func.count(Absence.id).label("count")
            )
            .where(
                and_(
                    Absence.student_id.in_(student_ids),
                    Absence.start_date <= today,
                    or_(
                        Absence.end_date.is_(None),
                        Absence.end_date >= start_date
                    )
                )
            )
            .group_by(Absence.reason)
        )
        
        absence_stats = {}
        for row in absences_result.all():
            reason = row[0].value
            count = row[1]
            absence_stats[reason] = count
        
        # Вычисляем процент посещаемости
        present_count = attendance_stats.get('present', 0)
        total_records = total_attendance_records if total_attendance_records > 0 else 1
        attendance_percentage = (present_count / total_records) * 100
        
        # Определяем проблемные ситуации
        problems = []
        
        # Низкая посещаемость (менее 80%)
        if attendance_percentage < 80:
            problems.append(f"Низкая посещаемость: {attendance_percentage:.1f}%")
        
        # Частые больничные
        sick_count = absence_stats.get('sick', 0)
        if sick_count > len(students) * 0.3:  # Более 30% студентов
            problems.append(f"Много больничных: {sick_count} случаев")
        
        # Регулярные отпросы
        excused_count = absence_stats.get('excused', 0)
        if excused_count > len(students) * 0.5:  # Более 50% студентов
            problems.append(f"Частые отпросы: {excused_count} случаев")
        
        # Высокий процент неявок
        absent_count = attendance_stats.get('absent', 0)
        absent_percentage = (absent_count / total_records) * 100 if total_records > 0 else 0
        if absent_percentage > 15:  # Более 15% неявок
            problems.append(f"Высокий процент неявок: {absent_percentage:.1f}%")
        
        return {
            'group': group,
            'total_students': len(students),
            'attendance_stats': attendance_stats,
            'absence_stats': absence_stats,
            'problems': problems,
            'attendance_percentage': attendance_percentage,
            'total_attendance_records': total_attendance_records
        }

