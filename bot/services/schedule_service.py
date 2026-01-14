"""
Сервис для управления расписанием
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import delete
from bot.database.models import Lesson


class ScheduleService:
    """Сервис для управления расписанием"""
    
    @staticmethod
    async def clear_all_lessons(session: AsyncSession) -> int:
        """
        Удалить все занятия из расписания
        
        Returns:
            Количество удалённых занятий
        """
        # Получаем количество перед удалением
        from sqlalchemy import select, func
        count_result = await session.execute(
            select(func.count(Lesson.id))
        )
        count = count_result.scalar() or 0
        
        # Удаляем все занятия
        await session.execute(delete(Lesson))
        await session.commit()
        
        return count

