"""
Сервис для администрации: работа с отсутствиями студентов
"""
from typing import List, Dict
from datetime import date
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from sqlalchemy.orm import selectinload
from bot.database.models import (
    Absence, AbsenceReason, Student, Group
)


class AdminAbsenceService:
    """Сервис для администрации: отсутствия студентов"""
    
    @staticmethod
    async def get_sick_students(
        session: AsyncSession
    ) -> List[Dict]:
        """
        Получить список студентов, которые болеют в данный момент
        
        Returns:
            Список словарей:
            {
                'student': Student,
                'group': Group,
                'absence': Absence
            }
        """
        today = date.today()
        
        result = await session.execute(
            select(Absence)
            .join(Student, Absence.student_id == Student.id)
            .join(Group, Student.group_id == Group.id)
            .where(
                and_(
                    Absence.reason == AbsenceReason.SICK,
                    Absence.is_closed == False,
                    Absence.start_date <= today,
                    or_(
                        Absence.end_date.is_(None),
                        Absence.end_date >= today
                    )
                )
            )
            .options(
                selectinload(Absence.student).selectinload(Student.group)
            )
            .order_by(Absence.start_date.desc())
        )
        
        absences = list(result.scalars().all())
        
        return [
            {
                'student': absence.student,
                'group': absence.student.group,
                'absence': absence
            }
            for absence in absences
        ]
    
    @staticmethod
    async def get_closed_sick_leaves(
        session: AsyncSession,
        limit: int = 50
    ) -> List[Dict]:
        """
        Получить список закрытых больничных
        
        Returns:
            Список словарей:
            {
                'student': Student,
                'group': Group,
                'absence': Absence
            }
        """
        result = await session.execute(
            select(Absence)
            .join(Student, Absence.student_id == Student.id)
            .join(Group, Student.group_id == Group.id)
            .where(
                and_(
                    Absence.reason == AbsenceReason.SICK,
                    Absence.is_closed == True,
                    Absence.medical_cert_file_id.isnot(None)
                )
            )
            .options(
                selectinload(Absence.student).selectinload(Student.group)
            )
            .order_by(Absence.closed_at.desc())
            .limit(limit)
        )
        
        absences = list(result.scalars().all())
        
        return [
            {
                'student': absence.student,
                'group': absence.student.group,
                'absence': absence
            }
            for absence in absences
        ]

