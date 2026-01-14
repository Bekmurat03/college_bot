"""
Сервис уведомлений о занятиях
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from sqlalchemy.orm import selectinload
from datetime import datetime, timedelta, time, date
from typing import List, Optional
import logging

from bot.database.models import Lesson, Teacher, Group, Student

logger = logging.getLogger(__name__)


class NotificationService:
    """Сервис для отправки уведомлений о занятиях"""

    @staticmethod
    async def get_upcoming_lessons(
        session: AsyncSession,
        minutes_before: int = 10
    ) -> List[Lesson]:
        """
        Получить занятия, которые начнутся через указанное количество минут
        
        Args:
            session: Сессия БД
            minutes_before: За сколько минут до начала (по умолчанию 10)
        
        Returns:
            Список занятий
        """
        now = datetime.now()
        target_time = now + timedelta(minutes=minutes_before)
        
        # Получаем текущую дату и целевое время
        target_date = target_time.date()
        target_time_only = target_time.time()
        
        # Диапазон времени (±1 минута для учёта задержек)
        time_from = (target_time - timedelta(minutes=1)).time()
        time_to = (target_time + timedelta(minutes=1)).time()
        
        # Запрос занятий
        query = select(Lesson).where(
            and_(
                Lesson.date == target_date,
                Lesson.start_time >= time_from,
                Lesson.start_time <= time_to,
                Lesson.status == 'scheduled'  # Только запланированные
            )
        ).options(
            selectinload(Lesson.teacher).selectinload(Teacher.user),
            selectinload(Lesson.group).selectinload(Group.students)
        )
        
        result = await session.execute(query)
        lessons = list(result.scalars().all())
        
        logger.info(f"Найдено {len(lessons)} занятий, начинающихся в {target_time_only.strftime('%H:%M')}")
        
        return lessons

    @staticmethod
    async def get_lesson_notification_data(lesson: Lesson) -> Optional[dict]:
        """
        Получить данные для уведомления о занятии
        
        Args:
            lesson: Занятие
        
        Returns:
            Словарь с данными для уведомления или None
        """
        # Проверяем, что у преподавателя есть Telegram ID
        if not lesson.teacher or not lesson.teacher.user_id:
            logger.warning(f"Занятие {lesson.id}: преподаватель не подключён к Telegram")
            return None
        
        # Проверяем, что преподаватель подключён
        if not lesson.teacher.is_connected:
            logger.warning(f"Занятие {lesson.id}: преподаватель {lesson.teacher.full_name} не подключён")
            return None
        
        # Получаем количество студентов в группе
        students_count = len(lesson.group.students) if lesson.group and lesson.group.students else 0
        
        # Формируем данные
        notification_data = {
            'lesson_id': lesson.id,
            'teacher_telegram_id': lesson.teacher.user_id,
            'teacher_name': lesson.teacher.full_name,
            'subject': lesson.subject,
            'group_name': lesson.group.name if lesson.group else 'Неизвестная группа',
            'group_code': lesson.group.code if lesson.group else '',
            'students_count': students_count,
            'room': lesson.room or 'Не указан',
            'start_time': lesson.start_time.strftime('%H:%M'),
            'end_time': lesson.end_time.strftime('%H:%M'),
            'date': lesson.date.strftime('%d.%m.%Y'),
        }
        
        return notification_data

    @staticmethod
    def format_lesson_notification(data: dict, language: str = 'ru') -> str:
        """
        Форматировать текст уведомления о занятии
        
        Args:
            data: Данные занятия
            language: Язык (ru или kk)
        
        Returns:
            Отформатированный текст
        """
        if language == 'kk':
            text = f"""
🔔 <b>Сабақ туралы ескерту</b>

⏰ Басталуына <b>10 минут</b> қалды!

📚 <b>Пән:</b> {data['subject']}
👥 <b>Топ:</b> {data['group_name']} ({data['group_code']})
👨‍🎓 <b>Студенттер саны:</b> {data['students_count']}
🚪 <b>Кабинет:</b> {data['room']}
⏰ <b>Уақыт:</b> {data['start_time']} - {data['end_time']}
📅 <b>Күні:</b> {data['date']}

Сәттілік тілейміз! 🎓
"""
        else:  # ru
            text = f"""
🔔 <b>Напоминание о занятии</b>

⏰ До начала осталось <b>10 минут</b>!

📚 <b>Предмет:</b> {data['subject']}
👥 <b>Группа:</b> {data['group_name']} ({data['group_code']})
👨‍🎓 <b>Количество студентов:</b> {data['students_count']}
🚪 <b>Кабинет:</b> {data['room']}
⏰ <b>Время:</b> {data['start_time']} - {data['end_time']}
📅 <b>Дата:</b> {data['date']}

Удачи на занятии! 🎓
"""
        
        return text.strip()

    @staticmethod
    async def mark_lesson_notified(session: AsyncSession, lesson_id: int):
        """
        Пометить занятие как уведомлённое (можно добавить поле в модель)
        
        Args:
            session: Сессия БД
            lesson_id: ID занятия
        """
        # Пока просто логируем
        # В будущем можно добавить поле notified_at в модель Lesson
        logger.info(f"Занятие {lesson_id} помечено как уведомлённое")

    @staticmethod
    async def get_teacher_language(session: AsyncSession, telegram_id: int) -> str:
        """
        Получить язык преподавателя
        
        Args:
            session: Сессия БД
            telegram_id: Telegram ID преподавателя
        
        Returns:
            Код языка (ru или kk)
        """
        from bot.database.models import User
        
        result = await session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()
        
        if user:
            return user.language or 'ru'
        
        return 'ru'
