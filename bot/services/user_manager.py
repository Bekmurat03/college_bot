"""Вспомогательный модуль для работы с пользователем в контексте handler"""
from bot.services.user_service import UserService
from bot.database.session import async_session_maker
from bot.database.models import Role
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession


async def get_or_create_user(
    telegram_id: int,
    full_name: Optional[str] = None,
    username: Optional[str] = None,
    tg_lang: str = "kk"
) -> tuple:
    """Получить или создать пользователя и вернуть (user, session)"""
    async with async_session_maker() as session:
        # Определяем язык
        language = "ru" if tg_lang == "ru" else "kk"
        
        user = await UserService.get_or_create_user(
            session=session,
            telegram_id=telegram_id,
            full_name=full_name,
            username=username,
            language=language
        )
        
        # Если нет активной роли, устанавливаем первую доступную
        if not user.active_role:
            roles = await UserService.get_user_roles(session, telegram_id)
            if roles:
                await UserService.set_active_role(session, user.telegram_id, roles[0])
                user.active_role = roles[0]
        
        return user, session
