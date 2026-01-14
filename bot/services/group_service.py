from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload
from bot.database.models import (
    Group, Student, Curator, Absence, AbsenceReason,
    Attendance, AttendanceStatus
)
from datetime import date, timedelta


class GroupService:
    """Сервис для работы с группами"""
    
    @staticmethod
    async def get_group_by_id(
        session: AsyncSession,
        group_id: int
    ) -> Optional[Group]:
        """Получить группу по ID"""
        result = await session.execute(
            select(Group)
            .options(selectinload(Group.students))
            .where(Group.id == group_id)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_curator_group(
        session: AsyncSession,
        curator_id: int
    ) -> Optional[Group]:
        """Получить группу куратора"""
        result = await session.execute(
            select(Curator)
            .options(selectinload(Curator.group).selectinload(Group.students))
            .where(Curator.id == curator_id)
        )
        curator = result.scalar_one_or_none()
        return curator.group if curator else None
    
    @staticmethod
    async def get_group_students_with_status(
        session: AsyncSession,
        group_id: int,
        target_date: Optional[date] = None
    ) -> List[dict]:
        """Получить студентов группы со статусами на дату"""
        if target_date is None:
            target_date = date.today()
        
        result = await session.execute(
            select(Student)
            .where(Student.group_id == group_id)
            .order_by(Student.id)
        )
        students = list(result.scalars().all())
        
        result_list = []
        for student in students:
            # Получаем отсутствия на эту дату
            absences_result = await session.execute(
                select(Absence)
                .where(
                    and_(
                        Absence.student_id == student.id,
                        Absence.start_date <= target_date,
                        or_(
                            Absence.end_date.is_(None),
                            Absence.end_date >= target_date
                        )
                    )
                )
                .limit(1)
            )
            absence = absences_result.scalar_one_or_none()
            
            if absence:
                if absence.reason == AbsenceReason.SICK:
                    status = "sick"
                elif absence.reason == AbsenceReason.EXCUSED:
                    status = "excused"
                else:
                    status = "absent"
            else:
                status = "present"
            
            result_list.append({
                "student": student,
                "status": status,
                "absence": absence
            })
        
        return result_list
    
    @staticmethod
    async def get_students_with_open_sick_leave(
        session: AsyncSession,
        group_id: int
    ) -> List[dict]:
        """Получить студентов с открытым больничным"""
        today = date.today()
        
        result = await session.execute(
            select(Student)
            .join(Absence, Student.id == Absence.student_id)
            .where(
                and_(
                    Student.group_id == group_id,
                    Absence.reason == AbsenceReason.SICK,
                    Absence.is_closed == False,
                    Absence.start_date <= today,
                    or_(
                        Absence.end_date.is_(None),
                        Absence.end_date >= today
                    )
                )
            )
            .distinct()
        )
        students = list(result.scalars().all())
        
        result_list = []
        for student in students:
            # Получаем открытый больничный
            absence_result = await session.execute(
                select(Absence)
                .where(
                    and_(
                        Absence.student_id == student.id,
                        Absence.reason == AbsenceReason.SICK,
                        Absence.is_closed == False,
                        Absence.start_date <= today,
                        or_(
                            Absence.end_date.is_(None),
                            Absence.end_date >= today
                        )
                    )
                )
                .order_by(Absence.start_date.desc())
                .limit(1)
            )
            absence = absence_result.scalar_one_or_none()
            
            result_list.append({
                "student": student,
                "absence": absence
            })
        
        return result_list
    
    @staticmethod
    async def get_group_statistics(
        session: AsyncSession,
        group_id: int,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> dict:
        """Получить статистику группы"""
        if start_date is None:
            start_date = date.today() - timedelta(days=30)
        if end_date is None:
            end_date = date.today()
        
        # Получаем студентов группы
        students_result = await session.execute(
            select(Student.id)
            .where(Student.group_id == group_id)
        )
        student_ids = [row[0] for row in students_result.all()]
        
        # Статистика отсутствий
        absences_result = await session.execute(
            select(
                Absence.reason,
                func.count(Absence.id).label("count")
            )
            .where(
                and_(
                    Absence.student_id.in_(student_ids),
                    Absence.start_date <= end_date,
                    or_(
                        Absence.end_date.is_(None),
                        Absence.end_date >= start_date
                    )
                )
            )
            .group_by(Absence.reason)
        )
        
        absences_stats = {row[0].value: row[1] for row in absences_result.all()}
        
        # Общая статистика посещаемости
        attendance_result = await session.execute(
            select(
                Attendance.status,
                func.count(Attendance.id).label("count")
            )
            .where(Attendance.student_id.in_(student_ids))
            .group_by(Attendance.status)
        )
        
        attendance_stats = {row[0].value: row[1] for row in attendance_result.all()}
        
        return {
            "total_students": len(student_ids),
            "absences_by_reason": absences_stats,
            "attendance_by_status": attendance_stats
        }

