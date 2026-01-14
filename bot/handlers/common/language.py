from aiogram import Router, types
from aiogram.filters import Command
from aiogram.types import CallbackQuery
from aiogram.fsm.context import FSMContext
from bot.database.session import async_session_maker
from bot.services.user_service import UserService
from bot.keyboards.common import switch_language_keyboard, get_menu_by_role
from bot.keyboards.profile import switch_profile_keyboard
from typing import Dict, Any

router = Router()


@router.message(lambda m: m.text and ("🌍" in m.text or "Тіл" in m.text or "язык" in m.text.lower()))
async def switch_language_message(message: types.Message, i18n: Dict[str, Any]):
    """Обработчик переключения языка через кнопку"""
    await message.answer(
        text="Выберите язык / Тілді таңдаңыз:",
        reply_markup=switch_language_keyboard(i18n)
    )


@router.callback_query(lambda c: c.data and c.data.startswith("lang:"))
async def switch_language_callback(callback: CallbackQuery, i18n: Dict[str, Any]):
    """Обработчик переключения языка"""
    lang = callback.data.split(":")[1]  # "kk" или "ru"
    
    async with async_session_maker() as session:
        await UserService.set_language(session, callback.from_user.id, lang)
        
        # Обновляем i18n для нового языка
        from bot.middlewares.i18n import I18nMiddleware
        i18n_middleware = I18nMiddleware()
        new_i18n = i18n_middleware.translations.get(lang, i18n_middleware.translations["kk"])
        
        # Получаем пользователя для показа меню
        user = await UserService.get_user_with_roles(session, callback.from_user.id)
        if user and user.active_role:
            from bot.keyboards.common import get_menu_by_role
            menu = get_menu_by_role(user.active_role, new_i18n)
        else:
            menu = None
        
        await callback.message.edit_text(
            text=new_i18n.get("common.language_changed", "Язык изменён"),
            reply_markup=None
        )
        
        await callback.message.answer(
            text=new_i18n.get("start.welcome", "Добро пожаловать"),
            reply_markup=menu
        )
    
    await callback.answer()


@router.callback_query(lambda c: c.data == "cancel_lang")
async def cancel_language_callback(callback: CallbackQuery, i18n: Dict[str, Any]):
    """Отмена переключения языка"""
    await callback.message.delete()
    await callback.answer()


@router.message(lambda m: m.text and ("👤" in m.text or "Профиль" in m.text or "профиль" in m.text.lower()))
async def switch_profile_message(message: types.Message, i18n: Dict[str, Any]):
    """Обработчик переключения профиля через кнопку"""
    from bot.database.session import async_session_maker
    from bot.services.user_service import UserService
    
    async with async_session_maker() as session:
        user = await UserService.get_user_with_roles(session, message.from_user.id)
        if not user:
            await message.answer(i18n.get("common.error", "Ошибка"))
            return
        
        roles = await UserService.get_user_roles(session, user.telegram_id)
        
        if len(roles) <= 1:
            await message.answer(
                text=i18n.get("common.error", "Ошибка") + ": " + "У вас только одна роль"
            )
            return
        
        await message.answer(
            text=i18n.get("start.select_profile", "Выберите профиль:"),
            reply_markup=switch_profile_keyboard(roles, i18n)
        )


@router.callback_query(lambda c: c.data and c.data.startswith("switch_role:"))
async def switch_role_callback(callback: CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Обработчик переключения роли"""
    role_value = callback.data.split(":")[1]
    from bot.database.models import Role
    from bot.database.session import async_session_maker
    from bot.services.user_service import UserService
    from bot.handlers.common.navigation import show_main_menu
    
    new_role = Role(role_value)
    
    async with async_session_maker() as session:
        await UserService.set_active_role(session, callback.from_user.id, new_role)
        
        role_name = i18n.get(f"role.{new_role.value}", new_role.value)
        
        # Сбрасываем FSM и показываем главное меню с новой ролью
        await show_main_menu(callback, user_role=new_role, i18n=i18n, state=state)
        
        # Уведомляем о переключении
        await callback.answer(
            text=i18n.get('common.profile_switched', 'Профиль переключён') + f": {role_name}",
            show_alert=False
        )


@router.callback_query(lambda c: c.data == "cancel_switch_role")
async def cancel_switch_role_callback(callback: CallbackQuery, i18n: Dict[str, Any]):
    """Отмена переключения роли"""
    await callback.message.delete()
    await callback.answer()
