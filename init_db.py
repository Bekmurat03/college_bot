"""
Скрипт для инициализации базы данных
Запуск: python init_db.py
"""
import asyncio
from bot.database.session import engine
from bot.database.models import Base


async def init_db():
    """Создание всех таблиц в БД"""
    print("[*] Проверка подключения к БД...")
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        print("[OK] База данных инициализирована успешно!")
        print("   Все таблицы созданы.")
    except Exception as e:
        print(f"[ERROR] Ошибка при инициализации БД: {e}")
        print("\nПроверьте:")
        print("1. PostgreSQL запущен")
        print("2. База данных 'college_bot' создана")
        print("3. Параметры подключения в .env правильные")
        raise


if __name__ == "__main__":
    asyncio.run(init_db())

