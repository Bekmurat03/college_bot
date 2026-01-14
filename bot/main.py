import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from bot.config.settings import settings
from bot.middlewares.i18n import I18nMiddleware
from bot.services.scheduler_service import SchedulerService
from bot.handlers import (
    start_router,
    language_router,
    navigation_router,
    teacher_connection_router,
    role_connection_router,
    teacher_router,
    curator_router,
    deputy_router,
    admin_router,
    system_admin_router,
)
from bot.handlers.admin import replacements, reports

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def main():
    """Основная функция запуска бота"""
    # Создаём бота и диспетчер
    bot = Bot(token=settings.BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    
    # Подключаем middleware
    i18n_middleware = I18nMiddleware()
    dp.message.middleware(i18n_middleware)
    dp.callback_query.middleware(i18n_middleware)
    
    # Регистрируем роутеры
    # navigation_router должен быть первым, чтобы обработчик "Назад" работал правильно
    dp.include_router(navigation_router)
    dp.include_router(start_router)
    dp.include_router(role_connection_router)
    dp.include_router(teacher_connection_router)
    dp.include_router(language_router)
    dp.include_router(replacements.router)  # Роутер замен
    dp.include_router(reports.router)  # Роутер отчётов
    dp.include_router(teacher_router)
    dp.include_router(curator_router)
    dp.include_router(deputy_router)
    dp.include_router(admin_router)
    dp.include_router(system_admin_router)
    
    # Создаём и запускаем планировщик уведомлений
    scheduler = SchedulerService(bot, settings.DATABASE_URL)
    await scheduler.start()
    
    # Запускаем бота
    logger.info("🤖 Бот запущен")
    logger.info("📅 Планировщик уведомлений активен")
    try:
        await dp.start_polling(bot)
    finally:
        # Останавливаем планировщик при завершении
        await scheduler.stop()
        await bot.session.close()
        logger.info("⛔ Бот остановлен")


if __name__ == "__main__":
    asyncio.run(main())
