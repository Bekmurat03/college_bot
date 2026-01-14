"""
Database connection для FastAPI backend
Использует ту же БД, что и Telegram-бот
"""
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    AsyncSession,
    async_sessionmaker,
)
from pathlib import Path
import sys
import os

# Добавляем корневую директорию проекта в путь
BASE_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE_DIR))

from bot.config.settings import settings

# Создаём async engine
engine = create_async_engine(
    settings.database_url,
    echo=False,  # В продакшене False
    future=True,
)

# Создаём session factory
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_session() -> AsyncSession:
    """Dependency для получения сессии БД"""
    async with async_session_maker() as session:
        yield session
