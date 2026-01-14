"""
Middleware для проверки ролей пользователей
"""
from functools import wraps
from typing import List, Callable, Any
from aiogram.types import Message, CallbackQuery
from sqlalchemy import select

from bot.database.models import User, UserRole, Role
from bot.database.session import get_session


def role_required(allowed_roles: List[Role]):
    """
    Декоратор для проверки роли пользователя
    
    Args:
        allowed_roles: Список разрешённых ролей
    
    Usage:
        @router.message(F.text == "Замены")
        @role_required([Role.ADMIN, Role.DEPUTY])
        async def replacements_menu(message: Message, lang: str):
            ...
    """
    def decorator(handler: Callable) -> Callable:
        @wraps(handler)
        async def wrapper(event: Message | CallbackQuery, *args, **kwargs) -> Any:
            # Получаем telegram_id
            telegram_id = event.from_user.id
            
            # Проверяем роли пользователя
            session_gen = get_session()
            session = await anext(session_gen)
            
            try:
                result = await session.execute(
                    select(UserRole)
                    .where(UserRole.user_id == telegram_id)
                )
                user_roles = result.scalars().all()
                
                # Проверяем, есть ли у пользователя хотя бы одна из разрешённых ролей
                user_role_values = [ur.role for ur in user_roles]
                has_permission = any(role in allowed_roles for role in user_role_values)
                
                if not has_permission:
                    # Пользователь не имеет доступа
                    if isinstance(event, Message):
                        await event.answer("❌ У вас нет доступа к этой функции")
                    elif isinstance(event, CallbackQuery):
                        await event.answer("❌ У вас нет доступа к этой функции", show_alert=True)
                    return
                
                # Пользователь имеет доступ, вызываем обработчик
                # Передаём все аргументы и kwargs (включая lang из i18n middleware)
                return await handler(event, *args, **kwargs)
            finally:
                await session.close()
                try:
                    await anext(session_gen)
                except StopAsyncIteration:
                    pass
        
        return wrapper
    return decorator
