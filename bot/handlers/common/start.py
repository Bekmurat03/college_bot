from aiogram import Router, types
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from bot.services.user_manager import get_or_create_user
from bot.database.models import Role
from bot.database.session import async_session_maker
from bot.services.user_service import UserService
from bot.handlers.common.navigation import show_main_menu
from typing import Dict, Any

router = Router()


@router.message(CommandStart())
async def start_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработчик команды /start"""
    user, session = await get_or_create_user(
        telegram_id=message.from_user.id,
        full_name=message.from_user.full_name,
        username=message.from_user.username,
        tg_lang=message.from_user.language_code or "kk",
    )
    
    # Проверяем, не заблокирован ли пользователь
    is_active = getattr(user, 'is_active', True)
    if not is_active:
        blocked_text = i18n.get("common.error", "Ошибка") + ": " + "Ваш аккаунт заблокирован. Обратитесь к системному администратору."
        await message.answer(
            text=blocked_text,
            reply_markup=None
        )
        return
    
    # Получаем роли пользователя
    roles = await UserService.get_user_roles(session, user.telegram_id)
    
    if not roles:
        # Пользователь без ролей - предлагаем подключиться к системе
        welcome_text = (
            "👋 <b>Добро пожаловать!</b>\n\n"
            "У вас пока нет назначенных ролей.\n\n"
            "Для подключения к системе вам нужен код подключения, который можно получить у системного администратора."
        )
        if i18n.get("lang") == "kk":
            welcome_text = (
                "👋 <b>Қош келдіңіз!</b>\n\n"
                "Сізде әлі тағайындалған рөлдер жоқ.\n\n"
                "Жүйеге қосылу үшін сізге жүйелік әкімшіден алуға болатын қосылу коды қажет."
            )
        
        keyboard = [
            [types.InlineKeyboardButton(
                text="🔗 Подключиться к системе" if i18n.get("lang") == "ru" else "🔗 Жүйеге қосылу",
                callback_data="connect_to_system"
            )]
        ]
        
        await message.answer(
            text=welcome_text,
            reply_markup=types.InlineKeyboardMarkup(inline_keyboard=keyboard)
        )
        return
    
    # Если нет активной роли, устанавливаем первую
    if not user.active_role:
        await UserService.set_active_role(session, user.telegram_id, roles[0])
        user.active_role = roles[0]
    
    # Используем единую функцию показа главного меню
    await show_main_menu(message, user_role=user.active_role, i18n=i18n, state=state)
