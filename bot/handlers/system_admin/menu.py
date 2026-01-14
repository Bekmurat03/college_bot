from aiogram import Router, types
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, BufferedInputFile
from bot.database.session import async_session_maker
from bot.services.user_service import UserService
from bot.services.user_admin_service import UserAdminService
from bot.services.teacher_admin_service import TeacherAdminService
from bot.services.teacher_import_service import TeacherImportService
from bot.services.group_admin_service import GroupAdminService
from bot.services.group_import_service import GroupImportService
from bot.services.schedule_import_service import ScheduleImportService
from bot.services.schedule_service import ScheduleService
from bot.services.student_import_service import StudentImportService
from bot.database.models import Role, User, TeacherSubject
from bot.keyboards.common import get_menu_by_role, back_keyboard
from bot.handlers.common.navigation import NavigationState, show_main_menu
from typing import Dict, Any

router = Router()


class UserManagementStates(StatesGroup):
    """Состояния для управления пользователями"""
    waiting_telegram_id = State()
    waiting_role_add = State()
    waiting_role_remove = State()


class TeacherManagementStates(StatesGroup):
    """Состояния для управления преподавателями"""
    waiting_name = State()
    waiting_user_id = State()
    waiting_import_file = State()
    waiting_link_user_id = State()
    waiting_subject_add = State()
    waiting_subject_remove = State()


class GroupManagementStates(StatesGroup):
    """Состояния для управления группами"""
    waiting_group_code = State()
    waiting_group_specialty = State()
    waiting_group_year = State()
    waiting_group_study_form = State()
    waiting_student_name = State()
    waiting_curator = State()
    waiting_import_file = State()


class ScheduleImportStates(StatesGroup):
    """Состояния для импорта расписания"""
    waiting_file = State()
    waiting_clear_confirm = State()


class StudentImportStates(StatesGroup):
    """Состояния для импорта студентов"""
    waiting_file = State()


@router.message(lambda m: m.text and "👤" in m.text and ("Пользователи" in m.text or "Пайдаланушылар" in m.text))
async def users_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Показать список пользователей"""
    # Проверяем активную роль
    async with async_session_maker() as session:
        user = await UserService.get_user_with_roles(session, message.from_user.id)
        if not user or user.active_role != Role.SYSTEM_ADMIN:
            return  # Игнорируем, если не system_admin
        
        # Устанавливаем состояние навигации (всегда, чтобы handlers работали)
        await state.set_state(NavigationState.users)
        users = await UserAdminService.get_all_users(session)
        
        if not users:
            await message.answer(
                i18n.get("system_admin.users.no_users", "Нет пользователей"),
                reply_markup=back_keyboard(i18n)
            )
            return
        
        # Создаём клавиатуру с пользователями
        keyboard_buttons = []
        for user in users[:50]:  # Ограничиваем 50 пользователями
            status_text = i18n.get("system_admin.users.blocked", "Заблокирован") if not getattr(user, 'is_active', True) else i18n.get("system_admin.users.active", "Активен")
            display_name = user.full_name or f"ID: {user.telegram_id}"
            keyboard_buttons.append([
                InlineKeyboardButton(
                    text=f"{display_name} ({status_text})",
                    callback_data=f"sysadmin_user:{user.telegram_id}"
                )
            ])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        text = i18n.get("system_admin.users.list", "Список пользователей:") + "\n\n"
        text += f"Всего: {len(users)}"
        
        await message.answer(text, reply_markup=keyboard)


@router.callback_query(lambda c: c.data and c.data.startswith("sysadmin_user:"))
async def user_details_callback(callback: types.CallbackQuery, i18n: Dict[str, Any]):
    """Показать детали пользователя и действия"""
    telegram_id = int(callback.data.split(":")[1])
    
    async with async_session_maker() as session:
        user_details = await UserAdminService.get_user_details(session, telegram_id)
        
        if not user_details:
            await callback.answer("Пользователь не найден", show_alert=True)
            return
        
        user = user_details['user']
        roles = user_details['roles']
        is_blocked = user_details['is_blocked']
        
        # Формируем текст
        roles_text = ", ".join([i18n.get(f"role.{r.value}", r.value) for r in roles]) if roles else i18n.get("system_admin.users.no_roles", "Нет ролей")
        status_text = i18n.get("system_admin.users.blocked", "Заблокирован") if is_blocked else i18n.get("system_admin.users.active", "Активен")
        
        text = i18n.get("system_admin.users.details", 
            "Пользователь: {name}\nID: {id}\nUsername: @{username}\nРоли: {roles}\nСтатус: {status}").format(
            name=user.full_name or "Не указано",
            id=user.telegram_id,
            username=user.username or "нет",
            roles=roles_text,
            status=status_text
        )
        
        # Создаём клавиатуру действий
        keyboard_buttons = []
        
        # Добавить роль
        keyboard_buttons.append([
            InlineKeyboardButton(
                text=i18n.get("system_admin.users.add_role", "➕ Назначить роль"),
                callback_data=f"sysadmin_add_role:{telegram_id}"
            )
        ])
        
        # Снять роль (если есть роли)
        if roles:
            keyboard_buttons.append([
                InlineKeyboardButton(
                    text=i18n.get("system_admin.users.remove_role", "➖ Снять роль"),
                    callback_data=f"sysadmin_remove_role:{telegram_id}"
                )
            ])
        
        # Блокировка/разблокировка
        if is_blocked:
            keyboard_buttons.append([
                InlineKeyboardButton(
                    text=i18n.get("system_admin.users.unblock", "🔓 Разблокировать"),
                    callback_data=f"sysadmin_unblock:{telegram_id}"
                )
            ])
        else:
            keyboard_buttons.append([
                InlineKeyboardButton(
                    text=i18n.get("system_admin.users.block", "🔒 Заблокировать"),
                    callback_data=f"sysadmin_block:{telegram_id}"
                )
            ])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        await callback.message.edit_text(text, reply_markup=keyboard)
        await callback.answer()


@router.callback_query(lambda c: c.data and c.data.startswith("sysadmin_add_role:"))
async def add_role_start_callback(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Начать процесс добавления роли"""
    telegram_id = int(callback.data.split(":")[1])
    
    # Получаем текущие роли пользователя
    async with async_session_maker() as session:
        user_details = await UserAdminService.get_user_details(session, telegram_id)
        if not user_details:
            await callback.answer("Пользователь не найден", show_alert=True)
            return
        
        current_roles = user_details['roles']
        
        # Создаём клавиатуру с доступными ролями (кроме уже имеющихся)
        keyboard_buttons = []
        for role in Role:
            if role not in current_roles:
                keyboard_buttons.append([
                    InlineKeyboardButton(
                        text=i18n.get(f"role.{role.value}", role.value),
                        callback_data=f"sysadmin_role_add:{telegram_id}:{role.value}"
                    )
                ])
        
        if not keyboard_buttons:
            await callback.answer("Все роли уже назначены", show_alert=True)
            return
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        await state.update_data(user_id=telegram_id)
        
        await callback.message.edit_text(
            i18n.get("system_admin.users.select_role_to_add", "Выберите роль для назначения:"),
            reply_markup=keyboard
        )
        await callback.answer()


@router.callback_query(lambda c: c.data and c.data.startswith("sysadmin_role_add:"))
async def add_role_confirm_callback(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Подтвердить добавление роли"""
    parts = callback.data.split(":")
    telegram_id = int(parts[1])
    role_value = parts[2]
    role = Role(role_value)
    
    async with async_session_maker() as session:
        success = await UserAdminService.add_role_to_user(session, telegram_id, role)
        
        if success:
            role_name = i18n.get(f"role.{role.value}", role.value)
            await callback.message.edit_text(
                i18n.get("system_admin.users.role_added", "Роль {role} назначена").format(role=role_name)
            )
        else:
            await callback.answer("Ошибка: роль уже назначена", show_alert=True)
            return
    
    await state.clear()
    await callback.answer()


@router.callback_query(lambda c: c.data and c.data.startswith("sysadmin_remove_role:"))
async def remove_role_start_callback(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Начать процесс снятия роли"""
    telegram_id = int(callback.data.split(":")[1])
    
    async with async_session_maker() as session:
        user_details = await UserAdminService.get_user_details(session, telegram_id)
        if not user_details:
            await callback.answer("Пользователь не найден", show_alert=True)
            return
        
        roles = user_details['roles']
        
        if not roles:
            await callback.answer("У пользователя нет ролей", show_alert=True)
            return
        
        # Создаём клавиатуру с ролями для снятия
        keyboard_buttons = []
        for role in roles:
            keyboard_buttons.append([
                InlineKeyboardButton(
                    text=i18n.get(f"role.{role.value}", role.value),
                    callback_data=f"sysadmin_role_remove:{telegram_id}:{role.value}"
                )
            ])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        await state.update_data(user_id=telegram_id)
        
        await callback.message.edit_text(
            i18n.get("system_admin.users.select_role_to_remove", "Выберите роль для снятия:"),
            reply_markup=keyboard
        )
        await callback.answer()


@router.callback_query(lambda c: c.data and c.data.startswith("sysadmin_role_remove:"))
async def remove_role_confirm_callback(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Подтвердить снятие роли"""
    parts = callback.data.split(":")
    telegram_id = int(parts[1])
    role_value = parts[2]
    role = Role(role_value)
    
    async with async_session_maker() as session:
        success = await UserAdminService.remove_role_from_user(session, telegram_id, role)
        
        if success:
            role_name = i18n.get(f"role.{role.value}", role.value)
            await callback.message.edit_text(
                i18n.get("system_admin.users.role_removed", "Роль {role} снята").format(role=role_name)
            )
        else:
            await callback.answer("Ошибка: роль не найдена", show_alert=True)
            return
    
    await state.clear()
    await callback.answer()


@router.callback_query(lambda c: c.data and c.data.startswith("sysadmin_block:"))
async def block_user_callback(callback: types.CallbackQuery, i18n: Dict[str, Any]):
    """Заблокировать пользователя"""
    telegram_id = int(callback.data.split(":")[1])
    
    async with async_session_maker() as session:
        success = await UserAdminService.block_user(session, telegram_id)
        
        if success:
            await callback.message.edit_text(
                i18n.get("system_admin.users.user_blocked", "Пользователь заблокирован")
            )
        else:
            await callback.answer("Ошибка: пользователь не найден", show_alert=True)
            return
    
    await callback.answer()


@router.callback_query(lambda c: c.data and c.data.startswith("sysadmin_unblock:"))
async def unblock_user_callback(callback: types.CallbackQuery, i18n: Dict[str, Any]):
    """Разблокировать пользователя"""
    telegram_id = int(callback.data.split(":")[1])
    
    async with async_session_maker() as session:
        success = await UserAdminService.unblock_user(session, telegram_id)
        
        if success:
            await callback.message.edit_text(
                i18n.get("system_admin.users.user_unblocked", "Пользователь разблокирован")
            )
        else:
            await callback.answer("Ошибка: пользователь не найден", show_alert=True)
            return
    
    await callback.answer()


@router.message(lambda m: m.text and "👨‍🏫" in m.text and ("Преподаватели" in m.text or "Оқытушылар" in m.text))
async def teachers_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Показать список преподавателей"""
    async with async_session_maker() as session:
        user = await UserService.get_user_with_roles(session, message.from_user.id)
        if not user or user.active_role != Role.SYSTEM_ADMIN:
            return
        
        # Устанавливаем состояние навигации
        await state.set_state(NavigationState.teachers)
        teachers = await TeacherAdminService.get_all_teachers(session)
        
        # Создаём клавиатуру с преподавателями (всегда показываем кнопки действий)
        keyboard_buttons = []
        keyboard_buttons.append([
            InlineKeyboardButton(
                text=i18n.get("system_admin.teachers.add", "➕ Добавить преподавателя"),
                callback_data="sysadmin_teacher_add"
            )
        ])
        keyboard_buttons.append([
            InlineKeyboardButton(
                text=i18n.get("system_admin.teachers.download_template", "📥 Скачать шаблон"),
                callback_data="sysadmin_teacher_download_template"
            ),
            InlineKeyboardButton(
                text=i18n.get("system_admin.teachers.import", "📥 Загрузить из Excel"),
                callback_data="sysadmin_teacher_import"
            )
        ])
        
        # Добавляем кнопки для каждого преподавателя
        for teacher in teachers:
            keyboard_buttons.append([
                InlineKeyboardButton(
                    text=teacher.full_name,
                    callback_data=f"sysadmin_teacher:{teacher.id}"
                )
            ])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        text = i18n.get("system_admin.teachers.list", "Список преподавателей:") + "\n\n"
        if teachers:
            text += f"Всего: {len(teachers)}"
        else:
            text += i18n.get("system_admin.teachers.no_teachers", "Нет преподавателей")
        
        await message.answer(text, reply_markup=keyboard)


@router.callback_query(lambda c: c.data == "sysadmin_teacher_add")
async def add_teacher_start_callback(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Начать процесс добавления преподавателя"""
    await state.set_state(TeacherManagementStates.waiting_name)
    
    await callback.message.edit_text(
        i18n.get("system_admin.teachers.enter_name", "Введите ФИО преподавателя:")
    )
    await callback.answer()


@router.message(TeacherManagementStates.waiting_name)
async def add_teacher_name_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка ввода ФИО преподавателя"""
    full_name = message.text.strip()
    
    if not full_name:
        await message.answer("ФИО не может быть пустым")
        return
    
    await state.update_data(full_name=full_name)
    await state.set_state(TeacherManagementStates.waiting_user_id)
    
    await message.answer(
        i18n.get("system_admin.teachers.enter_telegram_id", "Введите Telegram ID пользователя (или 'пропустить'):")
    )


@router.message(TeacherManagementStates.waiting_user_id)
async def add_teacher_user_id_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка ввода Telegram ID и создание преподавателя"""
    text = message.text.strip().lower()
    
    # Если пользователь ввёл "пропустить" или оставил пустым, создаём без Telegram ID
    user_id = None
    if text and text not in ["пропустить", "skip", "өткізу", ""]:
        try:
            user_id = int(text)
        except ValueError:
            await message.answer(i18n.get("system_admin.teachers.invalid_id", "Telegram ID должен быть числом или 'пропустить'"))
            return
    
    data = await state.get_data()
    full_name = data.get("full_name")
    
    async with async_session_maker() as session:
        try:
            teacher = await TeacherAdminService.create_teacher(
                session, full_name, user_id=user_id
            )
            
            success_text = i18n.get("system_admin.teachers.created", "Преподаватель создан")
            if not user_id:
                success_text += "\n" + i18n.get("system_admin.teachers.no_telegram", "Telegram ID не привязан. Можно привязать позже.")
            
            await message.answer(success_text, reply_markup=back_keyboard(i18n))
        except ValueError as e:
            await message.answer(f"Ошибка: {str(e)}")
    
    await state.clear()


@router.callback_query(lambda c: c.data and c.data.startswith("sysadmin_teacher:"))
async def teacher_details_callback(callback: types.CallbackQuery, i18n: Dict[str, Any]):
    """Показать детали преподавателя"""
    teacher_id = int(callback.data.split(":")[1])
    
    async with async_session_maker() as session:
        teacher = await TeacherAdminService.get_teacher_details(session, teacher_id)
        
        if not teacher:
            await callback.answer("Преподаватель не найден", show_alert=True)
            return
        
        # Получаем предметы
        subjects = await TeacherAdminService.get_teacher_subjects(session, teacher_id)
        subjects_text = ", ".join(subjects) if subjects else i18n.get("system_admin.teachers.no_subjects", "Предметы не указаны")
        
        # Информация о Telegram ID
        telegram_info = ""
        if teacher.user_id:
            telegram_info = f"\nTelegram ID: {teacher.user_id}"
            if teacher.user:
                telegram_info += f" (@{teacher.user.username or 'нет username'})"
        else:
            telegram_info = "\n" + i18n.get("system_admin.teachers.no_telegram_id", "Telegram ID не привязан")
        
        text = i18n.get("system_admin.teachers.details",
            "Преподаватель: {name}\nID: {id}\nПредметы: {subjects}").format(
            name=teacher.full_name,
            id=teacher.id,
            subjects=subjects_text
        )
        text += telegram_info
        
        # Создаём клавиатуру действий
        keyboard_buttons = []
        keyboard_buttons.append([
            InlineKeyboardButton(
                text=i18n.get("system_admin.teachers.add_subject", "➕ Добавить предмет"),
                callback_data=f"sysadmin_teacher_add_subject:{teacher_id}"
            ),
            InlineKeyboardButton(
                text=i18n.get("system_admin.teachers.remove_subject", "➖ Удалить предмет"),
                callback_data=f"sysadmin_teacher_remove_subject:{teacher_id}"
            )
        ])
        if not teacher.user_id:
            keyboard_buttons.append([
                InlineKeyboardButton(
                    text=i18n.get("system_admin.teachers.link_telegram", "🔗 Привязать Telegram ID"),
                    callback_data=f"sysadmin_teacher_link:{teacher_id}"
                )
            ])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        await callback.message.edit_text(text, reply_markup=keyboard)
        await callback.answer()


@router.callback_query(lambda c: c.data == "sysadmin_teacher_download_template")
async def download_teachers_template_callback(callback: types.CallbackQuery, i18n: Dict[str, Any]):
    """Отправить шаблон Excel для импорта преподавателей"""
    try:
        # Генерируем шаблон
        template_bytes = TeacherImportService.generate_template()
        
        # Отправляем файл
        await callback.message.answer_document(
            document=BufferedInputFile(file=template_bytes, filename="teachers_template.xlsx"),
            caption=i18n.get("system_admin.teachers.template.sent", "Шаблон отправлен")
        )
        
        await callback.answer()
    except Exception as e:
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)


@router.callback_query(lambda c: c.data == "sysadmin_teacher_import")
async def teacher_import_start_callback(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Начать процесс импорта преподавателей"""
    await state.set_state(TeacherManagementStates.waiting_import_file)
    
    text = i18n.get("system_admin.teachers.import.upload", "Загрузите файл с преподавателями (Excel или CSV):") + "\n\n"
    text += "Поддерживаемые форматы: .xlsx, .xls, .csv\n\n"
    text += "Обязательные колонки:\n"
    text += "- ФИО\n\n"
    text += "Опциональные колонки:\n"
    text += "- Предметы (через запятую) - должны существовать в системе\n"
    text += "- Telegram ID"
    
    await callback.message.edit_text(text, reply_markup=back_keyboard(i18n))
    await callback.answer()


@router.message(TeacherManagementStates.waiting_import_file, lambda m: m.document)
async def teacher_import_file_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка загруженного файла с преподавателями"""
    file_id = message.document.file_id
    filename = message.document.file_name
    
    if not file_id:
        await message.answer(i18n.get("system_admin.teachers.import.no_file", "Файл не найден"))
        return
    
    # Проверяем расширение файла
    file_ext = filename.split('.')[-1].lower() if filename else "xlsx"
    if file_ext not in ['xlsx', 'xls', 'csv']:
        await message.answer(
            i18n.get("system_admin.teachers.import.error_format", 
                "Неподдерживаемый формат файла. Используйте .xlsx, .xls или .csv")
        )
        return
    
    # Скачиваем файл
    await message.answer(i18n.get("system_admin.teachers.import.processing", "Файл получен. Обработка..."))
    
    try:
        bot = message.bot
        file = await bot.get_file(file_id)
        file_content = await bot.download_file(file.file_path)
        file_bytes = file_content.read()
        
        async with async_session_maker() as session:
            processed_count, imported_count, errors = await TeacherImportService.import_teachers(
                session, file_bytes, filename or "teachers.xlsx"
            )
            
            # Формируем ответ
            if processed_count == 0:
                text = i18n.get("system_admin.teachers.import.no_data", "Нет данных для импорта")
            else:
                text = i18n.get("system_admin.teachers.import.success", 
                    "Преподаватели успешно загружены!\nОбработано строк: {processed}\nДобавлено: {added}").format(
                    processed=processed_count,
                    added=imported_count
                )
                
                if errors:
                    text += "\n\n" + i18n.get("system_admin.teachers.import.errors", "Ошибки при обработке:") + "\n"
                    # Показываем первые 15 ошибок (с номерами строк)
                    for error in errors[:15]:
                        row_num = error.get("row", "?")
                        error_msg = error.get("error", "Неизвестная ошибка")
                        text += f"Строка {row_num}: {error_msg}\n"
                    if len(errors) > 15:
                        text += f"... и ещё {len(errors) - 15} ошибок"
            
            await message.answer(text, reply_markup=back_keyboard(i18n))
            
    except Exception as e:
        await message.answer(
            f"Ошибка при обработке файла: {str(e)}",
            reply_markup=back_keyboard(i18n)
        )
    
    await state.clear()


@router.callback_query(lambda c: c.data and c.data.startswith("sysadmin_teacher_link:"))
async def teacher_link_start_callback(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Начать процесс привязки Telegram ID"""
    teacher_id = int(callback.data.split(":")[1])
    
    await state.update_data(teacher_id=teacher_id)
    await state.set_state(TeacherManagementStates.waiting_link_user_id)
    
    await callback.message.edit_text(
        i18n.get("system_admin.teachers.link.enter_id", "Введите Telegram ID пользователя для привязки:")
    )
    await callback.answer()


@router.message(TeacherManagementStates.waiting_link_user_id)
async def teacher_link_user_id_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка привязки Telegram ID"""
    try:
        user_id = int(message.text.strip())
    except ValueError:
        await message.answer(i18n.get("system_admin.teachers.link.invalid_id", "Telegram ID должен быть числом"))
        return
    
    data = await state.get_data()
    teacher_id = data.get("teacher_id")
    
    async with async_session_maker() as session:
        try:
            await TeacherAdminService.link_telegram_user(session, teacher_id, user_id)
            await message.answer(
                i18n.get("system_admin.teachers.link.success", "Telegram ID успешно привязан"),
                reply_markup=back_keyboard(i18n)
            )
        except ValueError as e:
            await message.answer(f"Ошибка: {str(e)}")
    
    await state.clear()


@router.callback_query(lambda c: c.data and c.data.startswith("sysadmin_teacher_add_subject:"))
async def add_subject_start_callback(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Начать процесс добавления предмета преподавателю"""
    teacher_id = int(callback.data.split(":")[1])
    
    async with async_session_maker() as session:
        from sqlalchemy import select
        
        # Получаем все доступные предметы
        all_subjects = await TeacherAdminService.get_all_subjects(session)
        # Получаем предметы преподавателя
        teacher_subjects = await TeacherAdminService.get_teacher_subjects(session, teacher_id)
        
        # Исключаем уже добавленные предметы
        available_subjects = [s for s in all_subjects if s not in teacher_subjects]
        
        if not available_subjects:
            await callback.answer(
                i18n.get("system_admin.teachers.no_available_subjects", "Все предметы уже добавлены или нет доступных предметов"),
                show_alert=True
            )
            return
        
        await state.update_data(teacher_id=teacher_id, available_subjects=available_subjects)
        await state.set_state(TeacherManagementStates.waiting_subject_add)
        
        # Формируем список доступных предметов
        subjects_text = "\n".join([f"{i+1}. {subj}" for i, subj in enumerate(available_subjects)])
        
        text = i18n.get("system_admin.teachers.enter_subject", "Введите название предмета для добавления:") + "\n\n"
        text += i18n.get("system_admin.teachers.available_subjects", "Доступные предметы:") + "\n"
        text += subjects_text
        
        await callback.message.edit_text(text, reply_markup=back_keyboard(i18n))
        await callback.answer()


@router.message(TeacherManagementStates.waiting_subject_add)
async def add_subject_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка добавления предмета"""
    subject = message.text.strip()
    
    if not subject:
        await message.answer(i18n.get("system_admin.teachers.subject_empty", "Название предмета не может быть пустым"))
        return
    
    data = await state.get_data()
    teacher_id = data.get("teacher_id")
    available_subjects = data.get("available_subjects", [])
    
    # Проверяем, есть ли предмет в доступных
    if available_subjects and subject not in available_subjects:
        await message.answer(
            i18n.get("system_admin.teachers.subject_not_available", "Предмет не найден в списке доступных. Используйте точное название из списка.")
        )
        return
    
    async with async_session_maker() as session:
        try:
            await TeacherAdminService.add_subject_to_teacher(session, teacher_id, subject)
            await message.answer(
                i18n.get("system_admin.teachers.subject_added", "Предмет успешно добавлен") + f": {subject}",
                reply_markup=back_keyboard(i18n)
            )
        except ValueError as e:
            await message.answer(f"Ошибка: {str(e)}", reply_markup=back_keyboard(i18n))
    
    await state.clear()


@router.callback_query(lambda c: c.data and c.data.startswith("sysadmin_teacher_remove_subject:"))
async def remove_subject_start_callback(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Начать процесс удаления предмета у преподавателя"""
    teacher_id = int(callback.data.split(":")[1])
    
    async with async_session_maker() as session:
        from sqlalchemy import select
        
        # Получаем предметы преподавателя из таблицы teacher_subjects
        result = await session.execute(
            select(TeacherSubject).where(TeacherSubject.teacher_id == teacher_id)
        )
        teacher_subjects_list = list(result.scalars().all())
        
        if not teacher_subjects_list:
            await callback.answer(
                i18n.get("system_admin.teachers.no_subjects_to_remove", "Нет предметов для удаления"),
                show_alert=True
            )
            return
        
        # Получаем только предметы, которые можно удалить (из teacher_subjects, не из занятий)
        subjects_to_remove = [ts.subject for ts in teacher_subjects_list]
        
        await state.update_data(teacher_id=teacher_id, subjects_to_remove=subjects_to_remove)
        await state.set_state(TeacherManagementStates.waiting_subject_remove)
        
        # Формируем список предметов для удаления
        subjects_text = "\n".join([f"{i+1}. {subj}" for i, subj in enumerate(subjects_to_remove)])
        
        text = i18n.get("system_admin.teachers.enter_subject_to_remove", "Введите название предмета для удаления:") + "\n\n"
        text += i18n.get("system_admin.teachers.subjects_to_remove", "Предметы преподавателя:") + "\n"
        text += subjects_text
        
        await callback.message.edit_text(text, reply_markup=back_keyboard(i18n))
        await callback.answer()


@router.message(TeacherManagementStates.waiting_subject_remove)
async def remove_subject_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка удаления предмета"""
    subject = message.text.strip()
    
    if not subject:
        await message.answer(i18n.get("system_admin.teachers.subject_empty", "Название предмета не может быть пустым"))
        return
    
    data = await state.get_data()
    teacher_id = data.get("teacher_id")
    subjects_to_remove = data.get("subjects_to_remove", [])
    
    # Проверяем, есть ли предмет в списке для удаления
    if subjects_to_remove and subject not in subjects_to_remove:
        await message.answer(
            i18n.get("system_admin.teachers.subject_not_found", "Предмет не найден. Используйте точное название из списка.")
        )
        return
    
    async with async_session_maker() as session:
        try:
            await TeacherAdminService.remove_subject_from_teacher(session, teacher_id, subject)
            await message.answer(
                i18n.get("system_admin.teachers.subject_removed", "Предмет успешно удалён") + f": {subject}",
                reply_markup=back_keyboard(i18n)
            )
        except ValueError as e:
            await message.answer(f"Ошибка: {str(e)}", reply_markup=back_keyboard(i18n))
    
    await state.clear()


@router.message(lambda m: m.text and "👥" in m.text and ("Группы" in m.text or "Топтар" in m.text))
async def groups_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Показать список групп"""
    async with async_session_maker() as session:
        user = await UserService.get_user_with_roles(session, message.from_user.id)
        if not user or user.active_role != Role.SYSTEM_ADMIN:
            return
        
        # Устанавливаем состояние навигации
        await state.set_state(NavigationState.groups)
        groups = await GroupAdminService.get_all_groups(session)
        
        # Создаём клавиатуру с группами
        keyboard_buttons = []
        keyboard_buttons.append([
            InlineKeyboardButton(
                text=i18n.get("system_admin.groups.add", "➕ Создать группу"),
                callback_data="sysadmin_group_add"
            )
        ])
        keyboard_buttons.append([
            InlineKeyboardButton(
                text=i18n.get("system_admin.groups.download_template", "📥 Скачать шаблон"),
                callback_data="sysadmin_group_download_template"
            ),
            InlineKeyboardButton(
                text=i18n.get("system_admin.groups.import", "📥 Загрузить из Excel"),
                callback_data="sysadmin_group_import"
            )
        ])
        
        for group in groups:
            keyboard_buttons.append([
                InlineKeyboardButton(
                    text=group.name,
                    callback_data=f"sysadmin_group:{group.id}"
                )
            ])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        text = i18n.get("system_admin.groups.list", "Список групп:") + "\n\n"
        if groups:
            text += f"Всего: {len(groups)}"
        else:
            text += i18n.get("system_admin.groups.no_groups", "Нет групп")
        
        await message.answer(text, reply_markup=keyboard)


@router.callback_query(lambda c: c.data == "sysadmin_group_add")
async def add_group_start_callback(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Начать процесс создания группы"""
    await state.set_state(GroupManagementStates.waiting_group_code)
    
    await callback.message.edit_text(
        i18n.get("system_admin.groups.enter_code", "Введите код группы (уникальный):"),
        reply_markup=back_keyboard(i18n)
    )
    await callback.answer()


@router.message(GroupManagementStates.waiting_group_code)
async def add_group_code_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка ввода кода группы"""
    code = message.text.strip()
    
    if not code:
        await message.answer(i18n.get("system_admin.groups.code_empty", "Код группы не может быть пустым"))
        return
    
    await state.update_data(code=code)
    await state.set_state(GroupManagementStates.waiting_group_specialty)
    
    await message.answer(i18n.get("system_admin.groups.enter_specialty", "Введите название специальности:"))


@router.message(GroupManagementStates.waiting_group_specialty)
async def add_group_specialty_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка ввода специальности"""
    specialty = message.text.strip()
    
    if not specialty:
        await message.answer(i18n.get("system_admin.groups.specialty_empty", "Специальность не может быть пустой"))
        return
    
    await state.update_data(specialty=specialty)
    await state.set_state(GroupManagementStates.waiting_group_year)
    
    await message.answer(i18n.get("system_admin.groups.enter_year", "Введите год набора:"))


@router.message(GroupManagementStates.waiting_group_year)
async def add_group_year_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка ввода года набора"""
    try:
        year = int(message.text.strip())
        if year < 1900 or year > 2100:
            await message.answer(i18n.get("system_admin.groups.year_invalid", "Год должен быть от 1900 до 2100"))
            return
    except ValueError:
        await message.answer(i18n.get("system_admin.groups.year_not_number", "Год должен быть числом"))
        return
    
    await state.update_data(year=year)
    await state.set_state(GroupManagementStates.waiting_group_study_form)
    
    # Создаём клавиатуру для выбора формы обучения
    from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
    form_keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Бюджет"), KeyboardButton(text="Платное")],
            [KeyboardButton(text=i18n.get("menu.back", "◀️ Назад"))]
        ],
        resize_keyboard=True
    )
    
    await message.answer(
        i18n.get("system_admin.groups.enter_study_form", "Выберите форму обучения:"),
        reply_markup=form_keyboard
    )


@router.message(GroupManagementStates.waiting_group_study_form)
async def add_group_study_form_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка выбора формы обучения"""
    study_form = message.text.strip()
    
    if study_form not in ["Бюджет", "Платное"]:
        await message.answer(i18n.get("system_admin.groups.study_form_invalid", "Форма обучения должна быть 'Бюджет' или 'Платное'"))
        return
    
    data = await state.get_data()
    code = data.get("code")
    specialty = data.get("specialty")
    year = data.get("year")
    
    async with async_session_maker() as session:
        try:
            group = await GroupAdminService.create_group(session, code, specialty, year, study_form)
            await message.answer(
                i18n.get("system_admin.groups.created", "Группа создана") + f": {group.name}",
                reply_markup=back_keyboard(i18n)
            )
        except ValueError as e:
            await message.answer(f"Ошибка: {str(e)}", reply_markup=back_keyboard(i18n))
    
    await state.clear()


@router.callback_query(lambda c: c.data and c.data.startswith("sysadmin_group:"))
async def group_details_callback(callback: types.CallbackQuery, i18n: Dict[str, Any]):
    """Показать детали группы"""
    group_id = int(callback.data.split(":")[1])
    
    async with async_session_maker() as session:
        group = await GroupAdminService.get_group_details(session, group_id)
        
        if not group:
            await callback.answer("Группа не найдена", show_alert=True)
            return
        
        students_count = len(group.students) if group.students else 0
        curator_name = group.curator.full_name if group.curator else i18n.get("system_admin.groups.no_curator", "Куратор не назначен")
        
        text = i18n.get("system_admin.groups.details",
            "Группа: {name}\nСтудентов: {students}\nКуратор: {curator}").format(
            name=group.name,
            students=students_count,
            curator=curator_name
        )
        
        # Создаём клавиатуру действий
        keyboard_buttons = []
        
        # Назначить куратора
        if not group.curator:
            keyboard_buttons.append([
                InlineKeyboardButton(
                    text=i18n.get("system_admin.groups.assign_curator", "Назначить куратора"),
                    callback_data=f"sysadmin_group_curator:{group_id}"
                )
            ])
        
        # Добавить студентов
        keyboard_buttons.append([
            InlineKeyboardButton(
                text=i18n.get("system_admin.groups.add_students", "➕ Добавить студентов"),
                callback_data=f"sysadmin_group_students:{group_id}"
            )
        ])
        
        # Удалить группу
        keyboard_buttons.append([
            InlineKeyboardButton(
                text=i18n.get("system_admin.groups.delete", "🗑 Удалить группу"),
                callback_data=f"sysadmin_group_delete:{group_id}"
            )
        ])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        await callback.message.edit_text(text, reply_markup=keyboard)
        await callback.answer()


@router.callback_query(lambda c: c.data and c.data.startswith("sysadmin_group_curator:"))
async def assign_curator_start_callback(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Начать процесс назначения куратора"""
    group_id = int(callback.data.split(":")[1])
    
    async with async_session_maker() as session:
        available_curators = await GroupAdminService.get_available_curators(session)
        
        if not available_curators:
            await callback.answer("Нет доступных кураторов. Сначала назначьте роль CURATOR пользователю.", show_alert=True)
            return
        
        keyboard_buttons = []
        for user in available_curators:
            display_name = user.full_name or f"ID: {user.telegram_id}"
            keyboard_buttons.append([
                InlineKeyboardButton(
                    text=display_name,
                    callback_data=f"sysadmin_curator_assign:{group_id}:{user.telegram_id}"
                )
            ])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        await state.update_data(group_id=group_id)
        
        await callback.message.edit_text(
            i18n.get("system_admin.groups.select_curator", "Выберите куратора:"),
            reply_markup=keyboard
        )
        await callback.answer()


@router.callback_query(lambda c: c.data and c.data.startswith("sysadmin_curator_assign:"))
async def assign_curator_confirm_callback(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Подтвердить назначение куратора"""
    parts = callback.data.split(":")
    group_id = int(parts[1])
    user_id = int(parts[2])
    
    async with async_session_maker() as session:
        # Получаем пользователя для ФИО
        user = await session.get(User, user_id)
        full_name = user.full_name if user else f"ID: {user_id}"
        
        try:
            curator = await GroupAdminService.assign_curator(session, group_id, user_id, full_name)
            await callback.message.edit_text(
                i18n.get("system_admin.groups.curator_assigned", "Куратор назначен")
            )
        except ValueError as e:
            await callback.answer(f"Ошибка: {str(e)}", show_alert=True)
            return
    
    await state.clear()
    await callback.answer()


@router.callback_query(lambda c: c.data and c.data.startswith("sysadmin_group_delete:"))
async def delete_group_callback(callback: types.CallbackQuery, i18n: Dict[str, Any]):
    """Удалить группу с проверками"""
    group_id = int(callback.data.split(":")[1])
    
    async with async_session_maker() as session:
        success, error_message = await GroupAdminService.delete_group(session, group_id)
        
        if success:
            await callback.message.edit_text(
                i18n.get("system_admin.groups.deleted", "Группа успешно удалена"),
                reply_markup=None
            )
            await callback.answer()
        else:
            await callback.answer(error_message or "Ошибка при удалении группы", show_alert=True)


@router.callback_query(lambda c: c.data and c.data.startswith("sysadmin_group_students:"))
async def add_students_start_callback(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Начать процесс добавления студентов"""
    group_id = int(callback.data.split(":")[1])
    
    await state.update_data(group_id=group_id)
    await state.set_state(GroupManagementStates.waiting_student_name)
    
    await callback.message.edit_text(
        i18n.get("system_admin.groups.enter_student_name", "Введите ФИО студента (или 'готово' для завершения):")
    )
    await callback.answer()


@router.message(GroupManagementStates.waiting_student_name)
async def add_student_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка добавления студентов"""
    text = message.text.strip().lower()
    
    if text in ["готово", "done", "дайын"]:
        await state.clear()
        await message.answer("Добавление студентов завершено", reply_markup=back_keyboard(i18n))
        return
    
    student_name = message.text.strip()
    if not student_name:
        await message.answer("ФИО не может быть пустым")
        return
    
    data = await state.get_data()
    group_id = data.get("group_id")
    
    async with async_session_maker() as session:
        try:
            student = await GroupAdminService.add_student_to_group(session, group_id, student_name)
            await message.answer(
                i18n.get("system_admin.groups.student_added", "Студент добавлен") + f": {student.full_name}"
            )
        except ValueError as e:
            await message.answer(f"Ошибка: {str(e)}")


@router.callback_query(lambda c: c.data == "sysadmin_group_download_template")
async def download_groups_template_callback(callback: types.CallbackQuery, i18n: Dict[str, Any]):
    """Отправить шаблон Excel для импорта групп"""
    try:
        # Генерируем шаблон
        template_bytes = GroupImportService.generate_template()
        
        # Отправляем файл
        await callback.message.answer_document(
            document=BufferedInputFile(file=template_bytes, filename="groups_template.xlsx"),
            caption=i18n.get("system_admin.groups.template.sent", "Шаблон отправлен")
        )
        
        await callback.answer()
    except Exception as e:
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)


@router.callback_query(lambda c: c.data == "sysadmin_group_import")
async def import_groups_start_callback(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Начать процесс импорта групп"""
    await state.set_state(GroupManagementStates.waiting_import_file)
    
    text = i18n.get("system_admin.groups.import.upload", "Загрузите файл с группами (Excel или CSV):") + "\n\n"
    text += "Поддерживаемые форматы: .xlsx, .xls, .csv\n\n"
    text += "Обязательные колонки:\n"
    text += "- Код группы (уникальный)\n"
    text += "- Специальность\n"
    text += "- Год набора\n"
    text += "- Форма обучения (Бюджет / Платное)"
    
    await callback.message.edit_text(text, reply_markup=back_keyboard(i18n))
    await callback.answer()


@router.message(GroupManagementStates.waiting_import_file, lambda m: m.document)
async def groups_file_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка загруженного файла с группами"""
    if not message.document:
        await message.answer(i18n.get("system_admin.groups.import.no_file", "Файл не найден"))
        return
    
    file_id = message.document.file_id
    filename = message.document.file_name
    
    # Проверяем расширение файла
    if filename:
        file_ext = filename.split('.')[-1].lower()
        if file_ext not in ['xlsx', 'xls', 'csv']:
            await message.answer(
                i18n.get("system_admin.groups.import.error_format", 
                    "Неподдерживаемый формат файла. Используйте .xlsx, .xls или .csv")
            )
            return
    
    # Скачиваем файл
    await message.answer(
        i18n.get("system_admin.groups.import.processing", "Файл получен. Обработка...")
    )
    
    try:
        bot = message.bot
        file = await bot.get_file(file_id)
        file_content = await bot.download_file(file.file_path)
        file_bytes = file_content.read()
        
        async with async_session_maker() as session:
            processed_count, imported_count, errors = await GroupImportService.import_groups(
                session, file_bytes, filename or "groups.xlsx"
            )
            
            # Формируем ответ
            if processed_count == 0:
                text = i18n.get("system_admin.groups.import.no_data", "Нет данных для импорта")
            else:
                text = i18n.get("system_admin.groups.import.success", 
                    "Группы успешно загружены!\nОбработано строк: {processed}\nДобавлено: {added}").format(
                    processed=processed_count,
                    added=imported_count
                )
                
                if errors:
                    text += "\n\n" + i18n.get("system_admin.groups.import.errors", "Ошибки при обработке:") + "\n"
                    # Показываем первые 15 ошибок (с номерами строк)
                    for error in errors[:15]:
                        row_num = error.get("row", "?")
                        error_msg = error.get("error", "Неизвестная ошибка")
                        text += f"Строка {row_num}: {error_msg}\n"
                    if len(errors) > 15:
                        text += f"... и ещё {len(errors) - 15} ошибок"
            
            await message.answer(text, reply_markup=back_keyboard(i18n))
            
    except Exception as e:
        await message.answer(
            f"Ошибка при обработке файла: {str(e)}",
            reply_markup=back_keyboard(i18n)
        )
    
    await state.clear()


@router.message(GroupManagementStates.waiting_import_file)
async def groups_file_invalid_handler(message: types.Message, i18n: Dict[str, Any]):
    """Обработка некорректного типа сообщения"""
    await message.answer(
        i18n.get("system_admin.groups.import.upload", "Загрузите файл с группами (Excel или CSV)")
    )


@router.message(lambda m: m.text and "📋" in m.text and ("Расписание" in m.text or "Кесте" in m.text))
async def schedule_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Показать меню расписания"""
    async with async_session_maker() as session:
        user = await UserService.get_user_with_roles(session, message.from_user.id)
        if not user or user.active_role != Role.SYSTEM_ADMIN:
            return
        
        # Устанавливаем состояние навигации
        await state.set_state(NavigationState.schedule)
        
        # Создаём клавиатуру
        keyboard_buttons = [
            [
                InlineKeyboardButton(
                    text=i18n.get("system_admin.schedule.download_template", "📥 Скачать шаблон"),
                    callback_data="sysadmin_schedule_download_template"
                ),
                InlineKeyboardButton(
                    text=i18n.get("system_admin.schedule.import", "📥 Загрузить из Excel"),
                    callback_data="sysadmin_schedule_import"
                )
            ],
            [
                InlineKeyboardButton(
                    text=i18n.get("system_admin.schedule.clear", "🗑 Очистить расписание"),
                    callback_data="sysadmin_schedule_clear"
                )
            ]
        ]
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        await message.answer(
            i18n.get("system_admin.schedule.menu", "Управление расписанием:"),
            reply_markup=keyboard
        )


@router.callback_query(lambda c: c.data == "sysadmin_schedule_download_template")
async def download_schedule_template_callback(callback: types.CallbackQuery, i18n: Dict[str, Any]):
    """Отправить шаблон Excel для импорта расписания"""
    try:
        # Генерируем шаблон
        template_bytes = ScheduleImportService.generate_template()
        
        # Отправляем файл
        await callback.message.answer_document(
            document=BufferedInputFile(file=template_bytes, filename="schedule_template.xlsx"),
            caption=i18n.get("system_admin.schedule.template.sent", "Шаблон отправлен")
        )
        
        await callback.answer()
    except Exception as e:
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)


@router.callback_query(lambda c: c.data == "sysadmin_schedule_import")
async def schedule_import_start_callback(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Начать процесс импорта расписания"""
    await state.set_state(ScheduleImportStates.waiting_file)
    
    text = i18n.get("system_admin.schedule.upload", "Загрузите файл расписания (Excel или CSV):") + "\n\n"
    text += i18n.get("system_admin.schedule.format", "Формат файла:") + "\n"
    text += "- Дата (YYYY-MM-DD или DD.MM.YYYY)\n"
    text += "- Время начала (HH:MM)\n"
    text += "- Время окончания (HH:MM)\n"
    text += "- Группа (название или код)\n"
    text += "- Предмет\n"
    text += "- Преподаватель (ФИО)\n"
    text += "- Кабинет (опционально)\n\n"
    text += i18n.get("system_admin.schedule.update_note", "Примечание: Если загружаются даты, которые уже есть в расписании, старые занятия за эти даты будут удалены.")
    
    await callback.message.edit_text(text, reply_markup=back_keyboard(i18n))
    await callback.answer()


@router.message(ScheduleImportStates.waiting_file, lambda m: m.document)
async def schedule_file_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка загруженного файла расписания"""
    file_id = message.document.file_id
    filename = message.document.file_name
    
    if not file_id:
        await message.answer(
            i18n.get("system_admin.schedule.no_file", "Файл не найден")
        )
        return
    
    # Проверяем расширение файла
    file_ext = filename.split('.')[-1].lower() if filename else "xlsx"
    if file_ext not in ['xlsx', 'xls', 'csv']:
        await message.answer(
            i18n.get("system_admin.schedule.error_format", 
                "Неподдерживаемый формат файла. Используйте .xlsx, .xls или .csv")
        )
        return
    
    # Скачиваем файл
    await message.answer(
        i18n.get("system_admin.schedule.processing", "Файл получен. Обработка...")
    )
    
    try:
        bot = message.bot
        file = await bot.get_file(file_id)
        file_content = await bot.download_file(file.file_path)
        file_bytes = file_content.read()
        
        async with async_session_maker() as session:
            processed_count, imported_count, errors = await ScheduleImportService.import_schedule(
                session, file_bytes, filename or "schedule.xlsx", update_existing=True
            )
            
            text = i18n.get("system_admin.schedule.success", 
                "Расписание успешно загружено!\nОбработано строк: {processed}\nДобавлено: {added}").format(
                processed=processed_count,
                added=imported_count
            )
            
            if errors:
                text += "\n\n" + i18n.get("system_admin.schedule.errors", "Ошибки при обработке:") + "\n"
                for error in errors[:20]:  # Показываем первые 20 ошибок
                    text += f"Строка {error.get('row', '?')}: {error.get('error', 'Неизвестная ошибка')}\n"
                if len(errors) > 20:
                    text += f"... и ещё {len(errors) - 20} ошибок"
            
            await message.answer(text, reply_markup=back_keyboard(i18n))
            
    except Exception as e:
        await message.answer(
            f"Ошибка при обработке файла: {str(e)}",
            reply_markup=back_keyboard(i18n)
        )
    
    await state.clear()


@router.message(ScheduleImportStates.waiting_file)
async def schedule_file_invalid_handler(message: types.Message, i18n: Dict[str, Any]):
    """Обработка некорректного ввода при загрузке файла"""
    await message.answer(
        i18n.get("system_admin.schedule.upload", "Загрузите файл расписания (Excel или CSV)")
    )


@router.callback_query(lambda c: c.data == "sysadmin_schedule_clear")
async def schedule_clear_start_callback(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Начать процесс очистки расписания"""
    await state.set_state(ScheduleImportStates.waiting_clear_confirm)
    
    text = i18n.get("system_admin.schedule.clear.confirm", 
        "⚠️ ВНИМАНИЕ!\n\nВы собираетесь удалить ВСЕ занятия из расписания.\n\nЭто действие нельзя отменить.\n\nВведите 'ПОДТВЕРДИТЬ' для продолжения:")
    
    keyboard_buttons = [[
        InlineKeyboardButton(
            text=i18n.get("menu.back", "◀️ Назад"),
            callback_data="back_to_schedule_menu"
        )
    ]]
    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()


@router.message(ScheduleImportStates.waiting_clear_confirm)
async def schedule_clear_confirm_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка подтверждения очистки расписания"""
    text = message.text.strip().upper()
    
    if text not in ["ПОДТВЕРДИТЬ", "CONFIRM", "РАСТЫҚТАУ"]:
        await message.answer(
            i18n.get("system_admin.schedule.clear.invalid", 
                "Для подтверждения введите 'ПОДТВЕРДИТЬ'")
        )
        return
    
    async with async_session_maker() as session:
        try:
            deleted_count = await ScheduleService.clear_all_lessons(session)
            await message.answer(
                i18n.get("system_admin.schedule.clear.success",
                    "Расписание очищено. Удалено занятий: {count}").format(count=deleted_count),
                reply_markup=back_keyboard(i18n)
            )
        except Exception as e:
            await message.answer(
                f"Ошибка при очистке расписания: {str(e)}",
                reply_markup=back_keyboard(i18n)
            )
    
    await state.clear()


@router.callback_query(lambda c: c.data == "back_to_schedule_menu")
async def back_to_schedule_menu_callback(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Вернуться в меню расписания"""
    await state.clear()
    await state.set_state(NavigationState.schedule)
    
    keyboard_buttons = [
        [
            InlineKeyboardButton(
                text=i18n.get("system_admin.schedule.download_template", "📥 Скачать шаблон"),
                callback_data="sysadmin_schedule_download_template"
            ),
            InlineKeyboardButton(
                text=i18n.get("system_admin.schedule.import", "📥 Загрузить из Excel"),
                callback_data="sysadmin_schedule_import"
            )
        ],
        [
            InlineKeyboardButton(
                text=i18n.get("system_admin.schedule.clear", "🗑 Очистить расписание"),
                callback_data="sysadmin_schedule_clear"
            )
        ]
    ]
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    
    await callback.message.edit_text(
        i18n.get("system_admin.schedule.menu", "Управление расписанием:"),
        reply_markup=keyboard
    )
    await callback.answer()


# Обработчик "Назад" перенесён в bot/handlers/common/navigation.py


@router.message(lambda m: m.text and "🎓" in m.text and ("Студенты" in m.text or "Студенттер" in m.text))
async def students_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Показать меню управления студентами"""
    async with async_session_maker() as session:
        user = await UserService.get_user_with_roles(session, message.from_user.id)
        if not user or user.active_role != Role.SYSTEM_ADMIN:
            return
        
        # Устанавливаем состояние навигации
        await state.set_state(NavigationState.students)
    
    # Создаём клавиатуру с действиями
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=i18n.get("system_admin.students.download_template", "📥 Скачать шаблон"),
                    callback_data="sysadmin_students_download_template"
                )
            ],
            [
                InlineKeyboardButton(
                    text=i18n.get("system_admin.teachers.import", "📥 Загрузить из Excel"),
                    callback_data="sysadmin_students_import"
                )
            ]
        ]
    )
    
    text = i18n.get("system_admin.students", "🎓 Студенты") + "\n\n"
    text += i18n.get("system_admin.students.upload", "Загрузите файл со студентами (Excel или CSV):")
    
    await message.answer(text, reply_markup=keyboard)


@router.callback_query(lambda c: c.data == "sysadmin_students_download_template")
async def download_students_template_callback(callback: types.CallbackQuery, i18n: Dict[str, Any]):
    """Отправить шаблон Excel для импорта студентов"""
    try:
        # Генерируем шаблон
        template_bytes = StudentImportService.generate_template()
        
        # Отправляем файл
        await callback.message.answer_document(
            document=BufferedInputFile(file=template_bytes, filename="students_template.xlsx"),
            caption=i18n.get("system_admin.students.template.sent", "Шаблон отправлен")
        )
        
        await callback.answer()
    except Exception as e:
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)


@router.callback_query(lambda c: c.data == "sysadmin_students_import")
async def import_students_start_callback(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Начать процесс импорта студентов"""
    await state.set_state(StudentImportStates.waiting_file)
    
    text = i18n.get("system_admin.students.upload", "Загрузите файл со студентами (Excel или CSV):") + "\n\n"
    text += "Поддерживаемые форматы: .xlsx, .xls, .csv\n\n"
    text += "Обязательные колонки:\n"
    text += "- ФИО\n"
    text += "- Группа\n\n"
    text += "Опциональные колонки:\n"
    text += "- ИИН (12 цифр)\n"
    text += "- Пол (М или Ж)\n"
    text += "- Дата рождения (YYYY-MM-DD, DD.MM.YYYY или DD/MM/YYYY)\n\n"
    text += "Формат даты: ISO (YYYY-MM-DD) рекомендуется"
    
    await callback.message.edit_text(text, reply_markup=back_keyboard(i18n))
    await callback.answer()


@router.message(StudentImportStates.waiting_file, lambda m: m.document)
async def students_file_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка загруженного файла со студентами"""
    if not message.document:
        await message.answer(i18n.get("system_admin.students.upload.no_file", "Файл не найден"))
        return
    
    file_id = message.document.file_id
    filename = message.document.file_name
    
    # Проверяем расширение файла
    if filename:
        file_ext = filename.split('.')[-1].lower()
        if file_ext not in ['xlsx', 'xls', 'csv']:
            await message.answer(
                i18n.get("system_admin.students.upload.error_format", 
                    "Неподдерживаемый формат файла. Используйте .xlsx, .xls или .csv")
            )
            return
    
    # Скачиваем файл
    await message.answer(
        i18n.get("system_admin.students.upload.processing", "Файл получен. Обработка...")
    )
    
    try:
        bot = message.bot
        file = await bot.get_file(file_id)
        file_content = await bot.download_file(file.file_path)
        file_bytes = file_content.read()
        
        async with async_session_maker() as session:
            processed_count, imported_count, errors = await StudentImportService.import_students(
                session, file_bytes, filename or "students.xlsx"
            )
            
            # Формируем ответ
            if processed_count == 0:
                text = i18n.get("system_admin.students.upload.no_data", "Нет данных для импорта")
            else:
                text = i18n.get("system_admin.students.upload.success", 
                    "Студенты успешно загружены!\nОбработано строк: {processed}\nДобавлено: {added}").format(
                    processed=processed_count,
                    added=imported_count
                )
                
                if errors:
                    text += "\n\n" + i18n.get("system_admin.students.upload.errors", "Ошибки при обработке:") + "\n"
                    # Показываем первые 15 ошибок (с номерами строк)
                    for error in errors[:15]:
                        row_num = error.get("row", "?")
                        error_msg = error.get("error", "Неизвестная ошибка")
                        text += f"Строка {row_num}: {error_msg}\n"
                    if len(errors) > 15:
                        text += f"... и ещё {len(errors) - 15} ошибок"
            
            await message.answer(text, reply_markup=back_keyboard(i18n))
            
    except Exception as e:
        await message.answer(
            f"Ошибка при обработке файла: {str(e)}",
            reply_markup=back_keyboard(i18n)
        )
    
    await state.clear()


@router.message(StudentImportStates.waiting_file)
async def students_file_invalid_handler(message: types.Message, i18n: Dict[str, Any]):
    """Обработка некорректного типа сообщения"""
    await message.answer(
        i18n.get("system_admin.students.upload", "Загрузите файл со студентами (Excel или CSV)")
    )

