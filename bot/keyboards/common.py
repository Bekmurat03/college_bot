from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from bot.database.models import Role


def teacher_menu(i18n: dict) -> ReplyKeyboardMarkup:
    """Главное меню преподавателя"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=i18n["menu.teacher.my_lessons"])],
            [KeyboardButton(text=i18n["menu.teacher.current_lesson"])],
            [KeyboardButton(text=i18n["menu.teacher.attendance"])],
            [KeyboardButton(text=i18n["menu.teacher.replacements"])],
            [
                KeyboardButton(text=i18n["menu.switch_profile"]),
                KeyboardButton(text=i18n["menu.switch_language"]),
            ],
        ],
        resize_keyboard=True,
    )


def curator_menu(i18n: dict) -> ReplyKeyboardMarkup:
    """Главное меню куратора"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=i18n["menu.curator.my_group"])],
            [KeyboardButton(text=i18n["menu.curator.absences"])],
            [KeyboardButton(text=i18n["menu.curator.close_sick"])],
            [KeyboardButton(text=i18n["menu.curator.stats"])],
            [
                KeyboardButton(text=i18n["menu.switch_profile"]),
                KeyboardButton(text=i18n["menu.switch_language"]),
            ],
        ],
        resize_keyboard=True,
    )


def deputy_menu(i18n: dict) -> ReplyKeyboardMarkup:
    """Главное меню заместителя директора"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=i18n["menu.deputy.today"])],
            [KeyboardButton(text=i18n["menu.deputy.workload"])],
            [KeyboardButton(text=i18n.get("menu.deputy.replacements", "🔁 Замены"))],
            [KeyboardButton(text=i18n.get("menu.deputy.reports", "📊 Сводка"))],
            [KeyboardButton(text=i18n["menu.deputy.schedule"])],
            [
                KeyboardButton(text=i18n["menu.switch_profile"]),
                KeyboardButton(text=i18n["menu.switch_language"]),
            ],
        ],
        resize_keyboard=True,
    )


def admin_menu(i18n: dict) -> ReplyKeyboardMarkup:
    """Главное меню администрации"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=i18n["menu.admin.current_lessons"])],
            [KeyboardButton(text=i18n["menu.admin.groups"])],
            [KeyboardButton(text=i18n.get("menu.admin.replacements", "🔁 Замены"))],
            [KeyboardButton(text=i18n.get("menu.admin.reports", "📊 Сводка"))],
            [KeyboardButton(text=i18n["menu.admin.absences"])],
            [
                KeyboardButton(text=i18n["menu.switch_profile"]),
                KeyboardButton(text=i18n["menu.switch_language"]),
            ],
        ],
        resize_keyboard=True,
    )


def system_admin_menu(i18n: dict) -> ReplyKeyboardMarkup:
    """Главное меню системного администратора"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=i18n["menu.system_admin.users"])],
            [KeyboardButton(text=i18n["menu.system_admin.teachers"])],
            [KeyboardButton(text=i18n["menu.system_admin.groups"])],
            [KeyboardButton(text=i18n["menu.system_admin.students"])],
            [KeyboardButton(text=i18n["menu.system_admin.schedule"])],
            [
                KeyboardButton(text=i18n["menu.switch_profile"]),
                KeyboardButton(text=i18n["menu.switch_language"]),
            ],
        ],
        resize_keyboard=True,
    )


def get_menu_by_role(role, i18n: dict) -> ReplyKeyboardMarkup:
    """Получить меню по роли"""
    menu_map = {
        Role.TEACHER: teacher_menu,
        Role.CURATOR: curator_menu,
        Role.DEPUTY: deputy_menu,
        Role.ADMIN: admin_menu,
        Role.SYSTEM_ADMIN: system_admin_menu,
    }
    menu_func = menu_map.get(role)
    if menu_func:
        return menu_func(i18n)
    return ReplyKeyboardMarkup(keyboard=[[]], resize_keyboard=True)


def switch_language_keyboard(i18n: dict) -> InlineKeyboardMarkup:
    """Клавиатура для переключения языка"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Қазақша", callback_data="lang:kk"),
                InlineKeyboardButton(text="Русский", callback_data="lang:ru"),
            ],
            [
                InlineKeyboardButton(
                    text=i18n["common.cancel"],
                    callback_data="cancel_lang"
                )
            ]
        ]
    )


def back_keyboard(i18n: dict) -> ReplyKeyboardMarkup:
    """Кнопка назад"""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=i18n["menu.back"])]],
        resize_keyboard=True,
    )


def lesson_actions_keyboard(i18n: dict) -> ReplyKeyboardMarkup:
    """Клавиатура для действий с уроком"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=i18n["lesson.start"])],
            [KeyboardButton(text=i18n["lesson.finish"])],
            [KeyboardButton(text=i18n["menu.back"])],
        ],
        resize_keyboard=True,
    )


def absence_reason_keyboard(i18n: dict) -> InlineKeyboardMarkup:
    """Клавиатура для выбора причины отсутствия"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=i18n["absence.reason.sick"],
                    callback_data="absence_reason:sick"
                )
            ],
            [
                InlineKeyboardButton(
                    text=i18n["absence.reason.excused"],
                    callback_data="absence_reason:excused"
                )
            ],
            [
                InlineKeyboardButton(
                    text=i18n["absence.reason.absent"],
                    callback_data="absence_reason:absent"
                )
            ],
            [
                InlineKeyboardButton(
                    text=i18n["common.cancel"],
                    callback_data="cancel_absence"
                )
            ]
        ]
    )


def confirm_keyboard(i18n: dict, action: str) -> InlineKeyboardMarkup:
    """Клавиатура подтверждения"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=i18n["common.confirm"],
                    callback_data=f"confirm:{action}"
                ),
                InlineKeyboardButton(
                    text=i18n["common.cancel"],
                    callback_data=f"cancel:{action}"
                )
            ]
        ]
    )
