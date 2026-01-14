"""
Обработчики для подключения преподавателя к Telegram
"""
from aiogram import Router, types, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from bot.database.session import async_session_maker
from bot.services.teacher_connection_service import TeacherConnectionService
from bot.handlers.common.navigation import show_main_menu
from typing import Dict, Any

router = Router()


class TeacherConnectionStates(StatesGroup):
    """Состояния для подключения преподавателя"""
    waiting_for_code = State()


@router.callback_query(F.data == "connect_as_teacher")
async def start_teacher_connection(
    callback: types.CallbackQuery,
    i18n: Dict[str, Any],
    state: FSMContext
):
    """Начать процесс подключения как преподаватель"""
    await callback.answer()
    
    text = (
        "🔗 <b>Подключение как преподаватель</b>\n\n"
        "Для подключения вам нужен <b>код подключения</b>, который можно получить у системного администратора.\n\n"
        "📝 Введите код подключения:"
    )
    
    if i18n.get("lang") == "kk":
        text = (
            "🔗 <b>Оқытушы ретінде қосылу</b>\n\n"
            "Қосылу үшін сізге жүйелік әкімшіден алуға болатын <b>қосылу коды</b> қажет.\n\n"
            "📝 Қосылу кодын енгізіңіз:"
        )
    
    await callback.message.edit_text(
        text=text,
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(
                text="❌ Отмена" if i18n.get("lang") == "ru" else "❌ Болдырмау",
                callback_data="cancel_connection"
            )]
        ])
    )
    
    await state.set_state(TeacherConnectionStates.waiting_for_code)


@router.callback_query(F.data == "cancel_connection")
async def cancel_connection(
    callback: types.CallbackQuery,
    i18n: Dict[str, Any],
    state: FSMContext
):
    """Отменить подключение"""
    await callback.answer()
    await state.clear()
    
    text = "❌ Подключение отменено"
    if i18n.get("lang") == "kk":
        text = "❌ Қосылу болдырылмады"
    
    await callback.message.edit_text(
        text=text,
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(
                text="🔙 Назад" if i18n.get("lang") == "ru" else "🔙 Артқа",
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
    
    # Показываем меню для пользователя без роли
    text = "👋 Добро пожаловать!\n\nВыберите действие:"
    if i18n.get("lang") == "kk":
        text = "👋 Қош келдіңіз!\n\nӘрекетті таңдаңыз:"
    
    keyboard = [
        [types.InlineKeyboardButton(
            text="🔗 Подключиться как преподаватель" if i18n.get("lang") == "ru" else "🔗 Оқытушы ретінде қосылу",
            callback_data="connect_as_teacher"
        )]
    ]
    
    await callback.message.edit_text(
        text=text,
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=keyboard)
    )


@router.message(TeacherConnectionStates.waiting_for_code)
async def process_connection_code(
    message: types.Message,
    i18n: Dict[str, Any],
    state: FSMContext
):
    """Обработать введённый код подключения"""
    code = message.text.strip().upper()
    
    # Валидация кода (только буквы и цифры, 6-10 символов)
    if not code.isalnum() or len(code) < 6 or len(code) > 10:
        error_text = (
            "❌ Неверный формат кода\n\n"
            "Код должен содержать только буквы и цифры (6-10 символов).\n\n"
            "Попробуйте ещё раз:"
        )
        if i18n.get("lang") == "kk":
            error_text = (
                "❌ Код форматы дұрыс емес\n\n"
                "Код тек әріптер мен сандардан тұруы керек (6-10 таңба).\n\n"
                "Қайталап көріңіз:"
            )
        
        await message.answer(text=error_text)
        return
    
    async with async_session_maker() as session:
        # Ищем преподавателя по коду
        teacher = await TeacherConnectionService.find_teacher_by_code(session, code)
        
        if not teacher:
            error_text = (
                "❌ Код не найден\n\n"
                "Проверьте правильность кода и попробуйте ещё раз.\n\n"
                "Если проблема сохраняется, обратитесь к системному администратору."
            )
            if i18n.get("lang") == "kk":
                error_text = (
                    "❌ Код табылмады\n\n"
                    "Кодтың дұрыстығын тексеріп, қайталап көріңіз.\n\n"
                    "Егер мәселе сақталса, жүйелік әкімшіге хабарласыңыз."
                )
            
            await message.answer(text=error_text)
            return
        
        # Проверяем, не подключён ли уже
        if teacher.is_connected and teacher.user_id:
            error_text = (
                "❌ Этот преподаватель уже подключён к другому аккаунту\n\n"
                "Обратитесь к системному администратору."
            )
            if i18n.get("lang") == "kk":
                error_text = (
                    "❌ Бұл оқытушы басқа аккаунтқа қосылған\n\n"
                    "Жүйелік әкімшіге хабарласыңыз."
                )
            
            await message.answer(text=error_text)
            await state.clear()
            return
        
        # Подключаем преподавателя
        success, msg = await TeacherConnectionService.connect_teacher(
            session=session,
            teacher_id=teacher.id,
            telegram_id=message.from_user.id,
            full_name=message.from_user.full_name,
            username=message.from_user.username,
            language=i18n.get("lang", "kk")
        )
        
        if not success:
            error_text = f"❌ Ошибка подключения\n\n{msg}"
            if i18n.get("lang") == "kk":
                error_text = f"❌ Қосылу қатесі\n\n{msg}"
            
            await message.answer(text=error_text)
            await state.clear()
            return
        
        # Успешное подключение
        success_text = (
            f"✅ <b>Успешно подключено!</b>\n\n"
            f"Вы подключены как преподаватель:\n"
            f"👤 {teacher.full_name}\n\n"
            f"Теперь вы будете получать уведомления о занятиях и других событиях."
        )
        if i18n.get("lang") == "kk":
            success_text = (
                f"✅ <b>Сәтті қосылды!</b>\n\n"
                f"Сіз оқытушы ретінде қосылдыңыз:\n"
                f"👤 {teacher.full_name}\n\n"
                f"Енді сіз сабақтар мен басқа оқиғалар туралы хабарландырулар аласыз."
            )
        
        await message.answer(text=success_text)
        await state.clear()
        
        # Показываем главное меню преподавателя
        from bot.database.models import Role
        await show_main_menu(
            message,
            user_role=Role.TEACHER,
            i18n=i18n,
            state=state
        )
