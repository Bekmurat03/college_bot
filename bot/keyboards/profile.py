"""
Клавиатуры для работы с профилем пользователя
"""
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from bot.database.models import Role


def switch_profile_keyboard(roles: list[Role], i18n: dict) -> InlineKeyboardMarkup:
    """Клавиатура для переключения профиля"""
    buttons = []
    for role in roles:
        role_text = i18n.get(f"role.{role.value}", role.value)
        buttons.append([
            InlineKeyboardButton(
                text=role_text,
                callback_data=f"switch_role:{role.value}"
            )
        ])
    buttons.append([
        InlineKeyboardButton(
            text=i18n["common.cancel"],
            callback_data="cancel_switch_role"
        )
    ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

