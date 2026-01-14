"""
Планировщик задач для уведомлений
"""
import asyncio
import logging
from datetime import datetime
from typing import Optional
from aiogram import Bot
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from bot.services.notification_service import NotificationService

logger = logging.getLogger(__name__)


class SchedulerService:
    """Сервис планировщика задач"""

    def __init__(self, bot: Bot, database_url: str):
        """
        Инициализация планировщика
        
        Args:
            bot: Экземпляр бота
            database_url: URL базы данных
        """
        self.bot = bot
        self.database_url = database_url
        self.engine = None
        self.async_session = None
        self.is_running = False
        self.task: Optional[asyncio.Task] = None

    async def start(self):
        """Запустить планировщик"""
        if self.is_running:
            logger.warning("Планировщик уже запущен")
            return

        # Создаём движок БД
        self.engine = create_async_engine(self.database_url, echo=False)
        self.async_session = sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )

        self.is_running = True
        self.task = asyncio.create_task(self._run_scheduler())
        logger.info("✅ Планировщик уведомлений запущен")

    async def stop(self):
        """Остановить планировщик"""
        if not self.is_running:
            return

        self.is_running = False
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass

        if self.engine:
            await self.engine.dispose()

        logger.info("⛔ Планировщик уведомлений остановлен")

    async def _run_scheduler(self):
        """Основной цикл планировщика"""
        logger.info("🔄 Планировщик начал работу")

        while self.is_running:
            try:
                await self._check_and_send_notifications()
            except Exception as e:
                logger.error(f"Ошибка в планировщике: {e}", exc_info=True)

            # Ждём 1 минуту до следующей проверки
            await asyncio.sleep(60)

    async def _check_and_send_notifications(self):
        """Проверить расписание и отправить уведомления"""
        async with self.async_session() as session:
            try:
                # Получаем занятия, которые начнутся через 10 минут
                lessons = await NotificationService.get_upcoming_lessons(
                    session, minutes_before=10
                )

                if not lessons:
                    logger.debug("Нет занятий для уведомления")
                    return

                logger.info(f"📋 Найдено {len(lessons)} занятий для уведомления")

                # Отправляем уведомления
                for lesson in lessons:
                    try:
                        await self._send_lesson_notification(session, lesson)
                    except Exception as e:
                        logger.error(
                            f"Ошибка отправки уведомления для занятия {lesson.id}: {e}",
                            exc_info=True
                        )

            except Exception as e:
                logger.error(f"Ошибка проверки расписания: {e}", exc_info=True)

    async def _send_lesson_notification(self, session: AsyncSession, lesson):
        """
        Отправить уведомление о занятии
        
        Args:
            session: Сессия БД
            lesson: Занятие
        """
        # Получаем данные для уведомления
        notification_data = await NotificationService.get_lesson_notification_data(lesson)

        if not notification_data:
            logger.warning(f"Не удалось получить данные для занятия {lesson.id}")
            return

        teacher_telegram_id = notification_data['teacher_telegram_id']

        # Получаем язык преподавателя
        language = await NotificationService.get_teacher_language(
            session, teacher_telegram_id
        )

        # Форматируем текст уведомления
        text = NotificationService.format_lesson_notification(
            notification_data, language
        )

        # Отправляем уведомление
        try:
            await self.bot.send_message(
                chat_id=teacher_telegram_id,
                text=text,
                parse_mode='HTML'
            )

            logger.info(
                f"✅ Уведомление отправлено преподавателю {notification_data['teacher_name']} "
                f"(ID: {teacher_telegram_id}) о занятии {lesson.id}"
            )

            # Помечаем как уведомлённое
            await NotificationService.mark_lesson_notified(session, lesson.id)

        except Exception as e:
            logger.error(
                f"❌ Ошибка отправки уведомления преподавателю {teacher_telegram_id}: {e}",
                exc_info=True
            )
