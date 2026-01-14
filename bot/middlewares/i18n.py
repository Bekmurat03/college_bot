import json
from pathlib import Path
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery
from typing import Callable, Dict, Any, Awaitable
from bot.database.session import async_session_maker
from bot.services.user_service import UserService

BASE_DIR = Path(__file__).resolve().parent.parent
LOCALES_DIR = BASE_DIR / "locales"


class I18nMiddleware(BaseMiddleware):
    """Middleware для интернационализации"""
    
    def __init__(self):
        self.translations = {
            "kk": self._load("kk.json"),
            "ru": self._load("ru.json"),
        }

    def _load(self, filename: str) -> dict:
        """Загрузить переводы из JSON"""
        with open(LOCALES_DIR / filename, encoding="utf-8") as f:
            return json.load(f)

    async def __call__(
        self,
        handler: Callable[[Message | CallbackQuery, Dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: Dict[str, Any]
    ) -> Any:
        """Обработка события с установкой языка"""
        # Получаем язык из пользователя БД, если есть
        user_id = None
        if isinstance(event, Message):
            user_id = event.from_user.id if event.from_user else None
        elif isinstance(event, CallbackQuery):
            user_id = event.from_user.id if event.from_user else None
        
        lang = "kk"  # По умолчанию казахский
        
        if user_id:
            async with async_session_maker() as session:
                user = await UserService.get_user_with_roles(session, user_id)
                if user and user.language:
                    lang = user.language
                elif isinstance(event, Message) and event.from_user:
                    # Если языка нет в БД, определяем по языку Telegram
                    if event.from_user.language_code == "ru":
                        lang = "ru"
        
        # Устанавливаем переводы в контекст
        data["i18n"] = self.translations.get(lang, self.translations["kk"])
        data["lang"] = lang
        
        return await handler(event, data)
