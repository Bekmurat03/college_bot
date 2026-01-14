from typing import Optional
from datetime import date, datetime
from sqlalchemy.ext.asyncio import AsyncSession
from bot.database.models import Absence, AbsenceReason, Student


class AbsenceService:
    """Сервис для работы с отсутствиями студентов"""
    
    @staticmethod
    async def create_absence(
        session: AsyncSession,
        student_id: int,
        reason: AbsenceReason,
        start_date: date,
        end_date: Optional[date] = None,
        comment: Optional[str] = None
    ) -> Absence:
        """Создать отсутствие студента"""
        absence = Absence(
            student_id=student_id,
            reason=reason,
            start_date=start_date,
            end_date=end_date,
            comment=comment,
            is_closed=False
        )
        session.add(absence)
        await session.commit()
        await session.refresh(absence)
        return absence
    
    @staticmethod
    async def close_sick_leave(
        session: AsyncSession,
        absence_id: int,
        file_id: str
    ) -> Absence:
        """Закрыть больничный (требуется файл справки)"""
        absence = await session.get(Absence, absence_id)
        if absence and absence.reason == AbsenceReason.SICK:
            absence.is_closed = True
            absence.medical_cert_file_id = file_id
            absence.closed_at = datetime.utcnow()
            await session.commit()
            await session.refresh(absence)
        return absence
    
    @staticmethod
    async def get_absence(
        session: AsyncSession,
        absence_id: int
    ) -> Optional[Absence]:
        """Получить отсутствие по ID"""
        return await session.get(Absence, absence_id)

