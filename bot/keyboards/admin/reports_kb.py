"""
Клавиатуры для отчётов и аналитики
"""
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def get_reports_menu_kb(lang: str) -> InlineKeyboardMarkup:
    """Клавиатура главного меню отчётов"""
    if lang == 'kk':
        buttons = [
            [InlineKeyboardButton(text="📅 Бүгін", callback_data="report_today")],
            [InlineKeyboardButton(text="👥 Топтар бойынша", callback_data="report_groups")],
            [InlineKeyboardButton(text="👨‍🏫 Мұғалімдер бойынша", callback_data="report_teachers")],
            [InlineKeyboardButton(text="🔁 Ауыстырулар", callback_data="report_replacements")],
        ]
    else:
        buttons = [
            [InlineKeyboardButton(text="📅 Сегодня", callback_data="report_today")],
            [InlineKeyboardButton(text="👥 По группам", callback_data="report_groups")],
            [InlineKeyboardButton(text="👨‍🏫 По преподавателям", callback_data="report_teachers")],
            [InlineKeyboardButton(text="🔁 Замены", callback_data="report_replacements")],
        ]
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_period_kb(lang: str, report_type: str) -> InlineKeyboardMarkup:
    """Клавиатура выбора периода"""
    if lang == 'kk':
        buttons = [
            [InlineKeyboardButton(text="📅 Апта", callback_data=f"report_{report_type}_week")],
            [InlineKeyboardButton(text="📅 Ай", callback_data=f"report_{report_type}_month")],
            [InlineKeyboardButton(text="📅 Барлығы", callback_data=f"report_{report_type}_all")],
            [InlineKeyboardButton(text="◀️ Артқа", callback_data="back_to_reports")],
        ]
    else:
        buttons = [
            [InlineKeyboardButton(text="📅 Неделя", callback_data=f"report_{report_type}_week")],
            [InlineKeyboardButton(text="📅 Месяц", callback_data=f"report_{report_type}_month")],
            [InlineKeyboardButton(text="📅 Всё время", callback_data=f"report_{report_type}_all")],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_reports")],
        ]
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)
