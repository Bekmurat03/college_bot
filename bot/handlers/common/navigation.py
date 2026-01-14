"""
Единая система навигации и управления состоянием меню
"""
from aiogram import Router, types
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from typing import Dict, Any, Optional
from bot.database.session import async_session_maker
from bot.services.user_service import UserService
from bot.keyboards.common import get_menu_by_role
from bot.database.models import Role


router = Router()


class NavigationState(StatesGroup):
    """Состояния навигации по меню"""
    main_menu = State()  # Главное меню
    # Для system_admin
    users = State()
    teachers = State()
    groups = State()
    students = State()
    schedule = State()
    # Для admin
    admin_groups = State()
    admin_absences = State()
    admin_summary = State()
    # Для deputy
    deputy_workload = State()
    deputy_replacements = State()
    deputy_schedule = State()
    # Для teacher
    teacher_lessons = State()
    teacher_current_lesson = State()
    teacher_attendance = State()
    teacher_replacements = State()
    # Для curator
    curator_group = State()
    curator_absences = State()
    curator_close_sick = State()
    curator_stats = State()


async def show_main_menu(
    message_or_callback: types.Message | types.CallbackQuery,
    user_role: Optional[Role] = None,
    i18n: Optional[Dict[str, Any]] = None,
    state: Optional[FSMContext] = None
) -> None:
    """
    Единая функция для показа главного меню
    
    Args:
        message_or_callback: Message или CallbackQuery объект
        user_role: Активная роль пользователя (если None - загрузится из БД)
        i18n: Словарь переводов (обязателен)
        state: FSM контекст (если None - не будет сброшен, но состояние установится)
    """
    if not i18n:
        raise ValueError("i18n обязателен для show_main_menu")
    
    # Определяем telegram_id и тип объекта
    if isinstance(message_or_callback, types.Message):
        telegram_id = message_or_callback.from_user.id
        send_method = message_or_callback.answer
        edit_method = None
        callback = None
    else:  # CallbackQuery
        telegram_id = message_or_callback.from_user.id
        send_method = message_or_callback.message.answer
        edit_method = message_or_callback.message.edit_text
        callback = message_or_callback
    
    # Получаем роль пользователя
    if not user_role:
        async with async_session_maker() as session:
            user = await UserService.get_user_with_roles(session, telegram_id)
            if not user or not user.active_role:
                if send_method:
                    await send_method(
                        i18n.get("common.error", "Ошибка") + ": " + "Роль не найдена"
                    )
                return
            user_role = user.active_role
    
    # Сбрасываем FSM состояние и устанавливаем main_menu
    if state:
        await state.clear()
        await state.set_state(NavigationState.main_menu)
    
    # Получаем меню по роли
    menu = get_menu_by_role(user_role, i18n)
    role_name = i18n.get(f"role.{user_role.value}", user_role.value)
    welcome_text = f"{i18n.get('start.welcome', 'Добро пожаловать')}, {role_name}"
    
    # Отправляем или редактируем сообщение
    if edit_method:
        try:
            await edit_method(welcome_text, reply_markup=menu)
            if callback:
                await callback.answer()
        except:
            # Если не удалось отредактировать (разные типы сообщений), отправляем новое
            await send_method(welcome_text, reply_markup=menu)
            if callback:
                await callback.answer()
    else:
        await send_method(welcome_text, reply_markup=menu)


@router.message(lambda m: m.text and "◀️" in m.text and ("Назад" in m.text or "Артқа" in m.text))
async def back_button_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """
    ЕДИНЫЙ обработчик кнопки "Назад"
    Всегда возвращает в главное меню
    """
    await show_main_menu(message, i18n=i18n, state=state)


@router.callback_query(lambda c: c.data == "back_to_main")
async def back_callback_handler(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """
    Обработчик inline кнопки "Назад"
    """
    await show_main_menu(callback, i18n=i18n, state=state)

