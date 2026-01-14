"""
Клавиатуры для модуля замен
"""
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from datetime import date, timedelta
from typing import List


def get_replacements_menu_kb(language: str = 'ru') -> InlineKeyboardMarkup:
    """Главное меню замен"""
    if language == 'kk':
        buttons = [
            [InlineKeyboardButton(text="📅 Бүгін", callback_data="replacements_today")],
            [InlineKeyboardButton(text="➕ Ауыстыру жасау", callback_data="create_replacement")],
            [InlineKeyboardButton(text="📜 Тарих", callback_data="replacements_history")],
        ]
    else:
        buttons = [
            [InlineKeyboardButton(text="📅 Сегодня", callback_data="replacements_today")],
            [InlineKeyboardButton(text="➕ Назначить замену", callback_data="create_replacement")],
            [InlineKeyboardButton(text="📜 История", callback_data="replacements_history")],
        ]
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_dates_kb(language: str = 'ru') -> InlineKeyboardMarkup:
    """Клавиатура выбора даты"""
    today = date.today()
    buttons = []
    
    # Сегодня + следующие 6 дней
    for i in range(7):
        current_date = today + timedelta(days=i)
        date_str = current_date.strftime('%Y-%m-%d')
        
        if i == 0:
            label = f"📅 Сегодня ({current_date.strftime('%d.%m')})" if language == 'ru' else f"📅 Бүгін ({current_date.strftime('%d.%m')})"
        elif i == 1:
            label = f"📅 Завтра ({current_date.strftime('%d.%m')})" if language == 'ru' else f"📅 Ертең ({current_date.strftime('%d.%m')})"
        else:
            weekdays_ru = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']
            weekdays_kk = ['Дс', 'Сс', 'Ср', 'Бс', 'Жм', 'Сн', 'Жс']
            weekday = weekdays_kk[current_date.weekday()] if language == 'kk' else weekdays_ru[current_date.weekday()]
            label = f"📅 {weekday} ({current_date.strftime('%d.%m')})"
        
        buttons.append([InlineKeyboardButton(text=label, callback_data=f"date_{date_str}")])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_lessons_kb(lessons: List, language: str = 'ru') -> InlineKeyboardMarkup:
    """Клавиатура выбора урока"""
    buttons = []
    
    for lesson in lessons:
        time_str = f"{lesson.start_time.strftime('%H:%M')} - {lesson.end_time.strftime('%H:%M')}"
        label = f"⏰ {time_str} | 📚 {lesson.subject} | 👥 {lesson.group.name}"
        
        # Показываем если уже есть замена
        if lesson.is_replaced:
            label += " 🔁"
        
        buttons.append([InlineKeyboardButton(text=label, callback_data=f"lesson_{lesson.id}")])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_teachers_kb(teachers: List, language: str = 'ru') -> InlineKeyboardMarkup:
    """Клавиатура выбора преподавателя"""
    buttons = []
    
    for teacher in teachers:
        label = f"👨‍🏫 {teacher.full_name}"
        
        # Показываем статус подключения
        if teacher.is_connected:
            label += " ✅"
        else:
            label += " ⚠️"
        
        buttons.append([InlineKeyboardButton(text=label, callback_data=f"teacher_{teacher.id}")])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_confirmation_kb(language: str = 'ru') -> InlineKeyboardMarkup:
    """Клавиатура подтверждения"""
    if language == 'kk':
        buttons = [
            [InlineKeyboardButton(text="✅ Растау", callback_data="confirm_replacement")],
            [InlineKeyboardButton(text="❌ Болдырмау", callback_data="cancel_replacement")],
        ]
    else:
        buttons = [
            [InlineKeyboardButton(text="✅ Подтвердить", callback_data="confirm_replacement")],
            [InlineKeyboardButton(text="❌ Отменить", callback_data="cancel_replacement")],
        ]
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)
