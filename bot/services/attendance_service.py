from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload
from bot.database.models import (
    Attendance, Lesson, Student, AttendanceStatus,
    Absence, AbsenceReason
)
from datetime import date


class AttendanceService:
    """Сервис для работы с посещаемостью"""
    
    @staticmethod
    async def mark_attendance(
        session: AsyncSession,
        lesson_id: int,
        student_id: int,
        status: AttendanceStatus,
        is_late: bool = False
    ) -> Attendance:
        """Отметить посещаемость студента"""
        # Проверяем, есть ли уже отметка
        result = await session.execute(
            select(Attendance)
            .where(
                and_(
                    Attendance.lesson_id == lesson_id,
                    Attendance.student_id == student_id
                )
            )
        )
        attendance = result.scalar_one_or_none()
        
        if attendance:
            attendance.status = status
            attendance.is_late = is_late
        else:
            attendance = Attendance(
                lesson_id=lesson_id,
                student_id=student_id,
                status=status,
                is_late=is_late
            )
            session.add(attendance)
        
        await session.commit()
        await session.refresh(attendance)
        return attendance
    
    @staticmethod
    async def get_lesson_attendances(
        session: AsyncSession,
        lesson_id: int
    ) -> List[Attendance]:
        """Получить посещаемость урока"""
        result = await session.execute(
            select(Attendance)
            .options(selectinload(Attendance.student))
            .where(Attendance.lesson_id == lesson_id)
            .order_by(Attendance.student_id)
        )
        return list(result.scalars().all())
    
    @staticmethod
    async def get_student_absences_for_lesson(
        session: AsyncSession,
        lesson_id: int,
        student_id: int
    ) -> List[Absence]:
        """Получить отсутствия студента, которые покрывают дату урока"""
        lesson = await session.get(Lesson, lesson_id)
        if not lesson:
            return []
        
        result = await session.execute(
            select(Absence)
            .where(
                and_(
                    Absence.student_id == student_id,
                    Absence.start_date <= lesson.date,
                    or_(
                        Absence.end_date.is_(None),
                        Absence.end_date >= lesson.date
                    )
                )
            )
        )
        return list(result.scalars().all())
    
    @staticmethod
    async def get_group_attendances_for_lesson(
        session: AsyncSession,
        lesson_id: int
    ) -> List[dict]:
        """Получить информацию о посещаемости группы на уроке
        с учётом отсутствий от куратора"""
        lesson = await session.get(Lesson, lesson_id)
        if not lesson:
            return []
        
        # Получаем всех студентов группы
        result = await session.execute(
            select(Student)
            .where(Student.group_id == lesson.group_id)
            .order_by(Student.id)
        )
        students = list(result.scalars().all())
        
        attendances = await AttendanceService.get_lesson_attendances(session, lesson_id)
        attendance_dict = {att.student_id: att for att in attendances}
        
        result_list = []
        for student in students:
            attendance = attendance_dict.get(student.id)
            absences = await AttendanceService.get_student_absences_for_lesson(
                session, lesson_id, student.id
            )
            
            # Определяем статус
            if attendance:
                status = attendance.status
                is_late = attendance.is_late
            elif absences:
                # Если есть отсутствие от куратора
                absence = absences[0]
                if absence.reason == AbsenceReason.SICK:
                    status = AttendanceStatus.SICK
                elif absence.reason == AbsenceReason.EXCUSED:
                    status = AttendanceStatus.EXCUSED
                else:
                    status = AttendanceStatus.ABSENT
                is_late = False
            else:
                status = None  # Ещё не отмечено
                is_late = False
            
            result_list.append({
                "student": student,
                "attendance": attendance,
                "status": status,
                "is_late": is_late,
                "absences": absences
            })
        
        return result_list

