"""
Универсальные обработчики для подключения всех ролей к Telegram
"""
from aiogram import Router, types, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from bot.database.session import async_session_maker
from bot.services.connection_code_service import ConnectionCodeService
from bot.handlers.common.navigation import show_main_menu
from bot.database.models import Role
from typing import Dict, Any

router = Router()


class RoleConnectionStates(StatesGroup):
    """Состояния для подключения к системе"""
    waiting_for_code = State()


# Словарь названий ролей
ROLE_NAMES = {
    Role.TEACHER: {
        "ru": "Преподаватель",
        "kk": "Оқытушы"
    },
    Role.CURATOR: {
        "ru": "Куратор",
        "kk": "Куратор"
    },
    Role.DEPUTY: {
        "ru": "Заместитель директора",
        "kk": "Директордың орынбасары"
    },
    Role.ADMIN: {
        "ru": "Администратор",
        "kk": "Әкімші"
    },
    Role.SYSTEM_ADMIN: {
        "ru": "Системный администратор",
        "kk": "Жүйелік әкімші"
    }
}


def get_role_name(role: Role, lang: str = "ru") -> str:
    """Получить название роли на нужном языке"""
    return ROLE_NAMES.get(role, {}).get(lang, str(role))


@router.callback_query(F.data == "connect_to_system")
async def start_role_connection(
    callback: types.CallbackQuery,
    i18n: Dict[str, Any],
    state: FSMContext
):
    """Начать процесс подключения к системе"""
    await callback.answer()
    
    lang = i18n.get("lang", "ru")
    
    text = (
        "🔗 <b>Подключение к системе</b>\n\n"
        "Для подключения вам нужен <b>код подключения</b>, который можно получить у системного администратора.\n\n"
        "Код подключения определяет вашу роль в системе:\n"
        "• 👨‍🏫 Преподаватель\n"
        "• 👥 Куратор\n"
        "• 👔 Заместитель директора\n"
        "• 🔧 Администратор\n\n"
        "📝 Введите код подключения:"
    )
    
    if lang == "kk":
        text = (
            "🔗 <b>Жүйеге қосылу</b>\n\n"
            "Қосылу үшін сізге жүйелік әкімшіден алуға болатын <b>қосылу коды</b> қажет.\n\n"
            "Қосылу коды жүйедегі рөліңізді анықтайды:\n"
            "• 👨‍🏫 Оқытушы\n"
            "• 👥 Куратор\n"
            "• 👔 Директордың орынбасары\n"
            "• 🔧 Әкімші\n\n"
            "📝 Қосылу кодын енгізіңіз:"
        )
    
    await callback.message.edit_text(
        text=text,
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(
                text="❌ Отмена" if lang == "ru" else "❌ Болдырмау",
                callback_data="cancel_connection"
            )]
        ])
    )
    
    await state.set_state(RoleConnectionStates.waiting_for_code)


@router.callback_query(F.data == "cancel_connection")
async def cancel_connection(
    callback: types.CallbackQuery,
    i18n: Dict[str, Any],
    state: FSMContext
):
    """Отменить подключение"""
    await callback.answer()
    await state.clear()
    
    lang = i18n.get("lang", "ru")
    
    text = "❌ Подключение отменено"
    if lang == "kk":
        text = "❌ Қосылу болдырылмады"
    
    await callback.message.edit_text(
        text=text,
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(
                text="🔙 Назад" if lang == "ru" else "🔙 Артқа",
                callback_data="back_to_start"
            )]
        ])
    )


@router.callback_query(F.data == "back_to_start")
async def back_to_start(
    callback: types.CallbackQuery,
    i18n: Dict[str, Any],
    state: FSMContext
):
    """Вернуться к началу"""
    await callback.answer()
    await state.clear()
    
    lang = i18n.get("lang", "ru")
    
    # Показываем меню для пользователя без роли
    text = "👋 Добро пожаловать!\n\nВыберите действие:"
    if lang == "kk":
        text = "👋 Қош келдіңіз!\n\nӘрекетті таңдаңыз:"
    
    keyboard = [
        [types.InlineKeyboardButton(
            text="🔗 Подключиться к системе" if lang == "ru" else "🔗 Жүйеге қосылу",
            callback_data="connect_to_system"
        )]
    ]
    
    await callback.message.edit_text(
        text=text,
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=keyboard)
    )


@router.message(RoleConnectionStates.waiting_for_code)
async def process_connection_code(
    message: types.Message,
    i18n: Dict[str, Any],
    state: FSMContext
):
    """Обработать введённый код подключения"""
    code = message.text.strip().upper()
    lang = i18n.get("lang", "ru")
    
    # Валидация кода (только буквы и цифры, 6-10 символов)
    if not code.isalnum() or len(code) < 6 or len(code) > 10:
        error_text = (
            "❌ Неверный формат кода\n\n"
            "Код должен содержать только буквы и цифры (6-10 символов).\n\n"
            "Попробуйте ещё раз:"
        )
        if lang == "kk":
            error_text = (
                "❌ Код форматы дұрыс емес\n\n"
                "Код тек әріптер мен сандардан тұруы керек (6-10 таңба).\n\n"
                "Қайталап көріңіз:"
            )
        
        await message.answer(text=error_text)
        return
    
    async with async_session_maker() as session:
        # Используем код
        success, msg, role = await ConnectionCodeService.use_code(
            session=session,
            code=code,
            telegram_id=message.from_user.id,
            full_name=message.from_user.full_name,
            username=message.from_user.username,
            language=lang
        )
        
        if not success:
            error_text = f"❌ Ошибка подключения\n\n{msg}"
            if lang == "kk":
                error_text = f"❌ Қосылу қатесі\n\n{msg}"
            
            # Переводим сообщения об ошибках
            if "не найден" in msg.lower() or "not found" in msg.lower():
                error_text = (
                    "❌ Код не найден\n\n"
                    "Проверьте правильность кода и попробуйте ещё раз.\n\n"
                    "Если проблема сохраняется, обратитесь к системному администратору."
                )
                if lang == "kk":
                    error_text = (
                        "❌ Код табылмады\n\n"
                        "Кодтың дұрыстығын тексеріп, қайталап көріңіз.\n\n"
                        "Егер мәселе сақталса, жүйелік әкімшіге хабарласыңыз."
                    )
            elif "использован" in msg.lower() or "used" in msg.lower():
                error_text = (
                    "❌ Код уже использован\n\n"
                    "Этот код уже был использован другим пользователем.\n\n"
                    "Обратитесь к системному администратору для получения нового кода."
                )
                if lang == "kk":
                    error_text = (
                        "❌ Код қолданылған\n\n"
                        "Бұл код басқа пайдаланушы қолданған.\n\n"
                        "Жаңа код алу үшін жүйелік әкімшіге хабарласыңыз."
                    )
            elif "истёк" in msg.lower() or "expired" in msg.lower():
                error_text = (
                    "❌ Срок действия кода истёк\n\n"
                    "Этот код больше не действителен.\n\n"
                    "Обратитесь к системному администратору для получения нового кода."
                )
                if lang == "kk":
                    error_text = (
                        "❌ Кодтың мерзімі өтті\n\n"
                        "Бұл код енді жарамсыз.\n\n"
                        "Жаңа код алу үшін жүйелік әкімшіге хабарласыңыз."
                    )
            
            await message.answer(text=error_text)
            await state.clear()
            return
        
        # Успешное подключение
        role_name = get_role_name(role, lang)
        
        success_text = (
            f"✅ <b>Успешно подключено!</b>\n\n"
            f"Вы подключены к системе с ролью:\n"
            f"🎭 <b>{role_name}</b>\n\n"
            f"Теперь вы будете получать уведомления и сможете использовать функции системы."
        )
        if lang == "kk":
            success_text = (
                f"✅ <b>Сәтті қосылды!</b>\n\n"
                f"Сіз жүйеге рөлмен қосылдыңыз:\n"
                f"🎭 <b>{role_name}</b>\n\n"
                f"Енді сіз хабарландырулар аласыз және жүйе функцияларын пайдалана аласыз."
            )
        
        await message.answer(text=success_text)
        await state.clear()
        
        # Показываем главное меню для назначенной роли
        await show_main_menu(
            message,
            user_role=role,
            i18n=i18n,
            state=state
        )
