"""
Обработчики для управления заменами преподавателей (Администрация и Заместитель)
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from datetime import datetime, date, timedelta
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload

from bot.database.session import get_session
from bot.database.models import Lesson, Teacher, Group, Replacement, User, Role
from bot.keyboards.admin.replacements_kb import (
    get_replacements_menu_kb,
    get_dates_kb,
    get_lessons_kb,
    get_teachers_kb,
    get_confirmation_kb,
)
from bot.middlewares.role_check import role_required

router = Router()


class ReplacementStates(StatesGroup):
    """Состояния FSM для назначения замены"""
    select_date = State()
    select_lesson = State()
    select_replacement_teacher = State()
    enter_reason = State()
    confirm = State()


@router.message(F.text.in_(["🔁 Замены", "🔁 Ауыстырулар"]))
@role_required([Role.ADMIN, Role.DEPUTY])
async def replacements_menu(message: Message, lang: str):
    """Главное меню замен"""
    if lang == 'kk':
        text = """
🔁 <b>Ауыстырулар</b>

Мұғалімдерді ауыстыруды басқару
"""
    else:
        text = """
🔁 <b>Замены преподавателей</b>

Управление заменами преподавателей
"""
    
    await message.answer(
        text,
        reply_markup=get_replacements_menu_kb(lang),
        parse_mode='HTML'
    )


@router.callback_query(F.data == "replacements_today")
@role_required([Role.ADMIN, Role.DEPUTY])
async def show_today_replacements(callback: CallbackQuery, lang: str):
    """Показать замены на сегодня"""
    await callback.answer()
    
    session_gen = get_session()
    session = await anext(session_gen)
    
    try:
        today = date.today()
        
        # Получаем замены на сегодня
        result = await session.execute(
            select(Replacement)
            .join(Lesson)
            .where(Lesson.date == today)
            .options(
                selectinload(Replacement.lesson).selectinload(Lesson.group),
                selectinload(Replacement.original_teacher),
                selectinload(Replacement.replacement_teacher)
            )
            .order_by(Lesson.start_time)
        )
        replacements = result.scalars().all()
        
        if not replacements:
            if lang == 'kk':
                text = f"📅 <b>{today.strftime('%d.%m.%Y')}</b>\n\n⚠️ Бүгінге ауыстырулар жоқ"
            else:
                text = f"📅 <b>{today.strftime('%d.%m.%Y')}</b>\n\n⚠️ На сегодня замен нет"
        else:
            if lang == 'kk':
                text = f"📅 <b>{today.strftime('%d.%m.%Y')}</b>\n\n🔁 <b>Ауыстырулар:</b>\n\n"
            else:
                text = f"📅 <b>{today.strftime('%d.%m.%Y')}</b>\n\n🔁 <b>Замены:</b>\n\n"
            
            for repl in replacements:
                lesson = repl.lesson
                time_str = f"{lesson.start_time.strftime('%H:%M')} - {lesson.end_time.strftime('%H:%M')}"
                
                if lang == 'kk':
                    text += f"⏰ {time_str}\n"
                    text += f"👥 Топ: {lesson.group.name}\n"
                    text += f"📚 Пән: {lesson.subject}\n"
                    text += f"❌ {repl.original_teacher.full_name}\n"
                    text += f"✅ {repl.replacement_teacher.full_name}\n"
                    if repl.reason:
                        text += f"💬 Себебі: {repl.reason}\n"
                    text += "\n"
                else:
                    text += f"⏰ {time_str}\n"
                    text += f"👥 Группа: {lesson.group.name}\n"
                    text += f"📚 Предмет: {lesson.subject}\n"
                    text += f"❌ {repl.original_teacher.full_name}\n"
                    text += f"✅ {repl.replacement_teacher.full_name}\n"
                    if repl.reason:
                        text += f"💬 Причина: {repl.reason}\n"
                    text += "\n"
    finally:
        await session.close()
        try:
            await anext(session_gen)
        except StopAsyncIteration:
            pass
    
    await callback.message.edit_text(
        text,
        reply_markup=get_replacements_menu_kb(lang),
        parse_mode='HTML'
    )


@router.callback_query(F.data == "create_replacement")
@role_required([Role.ADMIN, Role.DEPUTY])
async def start_create_replacement(callback: CallbackQuery, state: FSMContext, lang: str):
    """Начать процесс создания замены"""
    await callback.answer()
    
    if lang == 'kk':
        text = "📅 <b>Күнді таңдаңыз:</b>"
    else:
        text = "📅 <b>Выберите дату:</b>"
    
    await state.set_state(ReplacementStates.select_date)
    await callback.message.edit_text(
        text,
        reply_markup=get_dates_kb(lang),
        parse_mode='HTML'
    )


@router.callback_query(ReplacementStates.select_date, F.data.startswith("date_"))
async def select_date_handler(callback: CallbackQuery, state: FSMContext, lang: str):
    """Обработка выбора даты"""
    await callback.answer()
    
    date_str = callback.data.split("_")[1]
    selected_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    
    await state.update_data(selected_date=selected_date)
    
    # Получаем уроки на выбранную дату
    session_gen = get_session()
    session = await anext(session_gen)
    
    try:
        result = await session.execute(
            select(Lesson)
            .where(Lesson.date == selected_date)
            .options(
                selectinload(Lesson.group),
                selectinload(Lesson.teacher)
            )
            .order_by(Lesson.start_time)
        )
        lessons = result.scalars().all()
        
        if not lessons:
            if lang == 'kk':
                text = f"⚠️ {selected_date.strftime('%d.%m.%Y')} күніне сабақтар жоқ"
            else:
                text = f"⚠️ На {selected_date.strftime('%d.%m.%Y')} нет уроков"
            
            await callback.message.edit_text(text)
            await state.clear()
            return
        
        if lang == 'kk':
            text = f"📅 <b>{selected_date.strftime('%d.%m.%Y')}</b>\n\n📚 <b>Сабақты таңдаңыз:</b>"
        else:
            text = f"📅 <b>{selected_date.strftime('%d.%m.%Y')}</b>\n\n📚 <b>Выберите урок:</b>"
    finally:
        await session.close()
        try:
            await anext(session_gen)
        except StopAsyncIteration:
            pass
    
    await state.set_state(ReplacementStates.select_lesson)
    await callback.message.edit_text(
        text,
        reply_markup=get_lessons_kb(lessons, lang),
        parse_mode='HTML'
    )


@router.callback_query(ReplacementStates.select_lesson, F.data.startswith("lesson_"))
async def select_lesson_handler(callback: CallbackQuery, state: FSMContext, lang: str):
    """Обработка выбора урока"""
    await callback.answer()
    
    lesson_id = int(callback.data.split("_")[1])
    
    session_gen = get_session()
    session = await anext(session_gen)
    
    try:
        # Получаем урок
        result = await session.execute(
            select(Lesson)
            .where(Lesson.id == lesson_id)
            .options(
                selectinload(Lesson.group),
                selectinload(Lesson.teacher)
            )
        )
        lesson = result.scalar_one_or_none()
        
        if not lesson:
            await callback.message.edit_text("❌ Урок не найден")
            await state.clear()
            return
        
        await state.update_data(
            lesson_id=lesson_id,
            original_teacher_id=lesson.teacher_id,
            original_teacher_name=lesson.teacher.full_name,
            subject=lesson.subject,
            group_name=lesson.group.name
        )
        
        # Получаем всех преподавателей кроме оригинального
        result = await session.execute(
            select(Teacher)
            .where(Teacher.id != lesson.teacher_id)
            .order_by(Teacher.full_name)
        )
        teachers = result.scalars().all()
        
        if not teachers:
            if lang == 'kk':
                text = "⚠️ Ауыстыру үшін мұғалімдер жоқ"
            else:
                text = "⚠️ Нет преподавателей для замены"
            
            await callback.message.edit_text(text)
            await state.clear()
            return
        
        time_str = f"{lesson.start_time.strftime('%H:%M')} - {lesson.end_time.strftime('%H:%M')}"
        
        if lang == 'kk':
            text = f"""
📚 <b>Сабақ:</b> {lesson.subject}
👥 <b>Топ:</b> {lesson.group.name}
⏰ <b>Уақыт:</b> {time_str}
❌ <b>Жоқ:</b> {lesson.teacher.full_name}

👨‍🏫 <b>Ауыстыратын мұғалімді таңдаңыз:</b>
"""
        else:
            text = f"""
📚 <b>Урок:</b> {lesson.subject}
👥 <b>Группа:</b> {lesson.group.name}
⏰ <b>Время:</b> {time_str}
❌ <b>Отсутствует:</b> {lesson.teacher.full_name}

👨‍🏫 <b>Выберите заменяющего преподавателя:</b>
"""
    finally:
        await session.close()
        try:
            await anext(session_gen)
        except StopAsyncIteration:
            pass
    
    await state.set_state(ReplacementStates.select_replacement_teacher)
    await callback.message.edit_text(
        text,
        reply_markup=get_teachers_kb(teachers, lang),
        parse_mode='HTML'
    )


@router.callback_query(ReplacementStates.select_replacement_teacher, F.data.startswith("teacher_"))
async def select_replacement_teacher_handler(callback: CallbackQuery, state: FSMContext, lang: str):
    """Обработка выбора заменяющего преподавателя"""
    await callback.answer()
    
    teacher_id = int(callback.data.split("_")[1])
    
    session_gen = get_session()
    session = await anext(session_gen)
    
    try:
        result = await session.execute(
            select(Teacher).where(Teacher.id == teacher_id)
        )
        teacher = result.scalar_one_or_none()
        
        if not teacher:
            await callback.message.edit_text("❌ Преподаватель не найден")
            await state.clear()
            return
        
        await state.update_data(
            replacement_teacher_id=teacher_id,
            replacement_teacher_name=teacher.full_name
        )
    finally:
        await session.close()
        try:
            await anext(session_gen)
        except StopAsyncIteration:
            pass
    
    if lang == 'kk':
        text = """
💬 <b>Себебін жазыңыз</b> (міндетті емес)

Өткізу үшін /skip жазыңыз
"""
    else:
        text = """
💬 <b>Введите причину замены</b> (необязательно)

Для пропуска введите /skip
"""
    
    await state.set_state(ReplacementStates.enter_reason)
    await callback.message.edit_text(text, parse_mode='HTML')


@router.message(ReplacementStates.enter_reason)
async def enter_reason_handler(message: Message, state: FSMContext, lang: str):
    """Обработка ввода причины"""
    reason = None if message.text == "/skip" else message.text
    
    await state.update_data(reason=reason)
    
    # Получаем все данные
    data = await state.get_data()
    
    if lang == 'kk':
        text = f"""
✅ <b>Ауыстыруды растаңыз:</b>

📅 <b>Күні:</b> {data['selected_date'].strftime('%d.%m.%Y')}
📚 <b>Пән:</b> {data['subject']}
👥 <b>Топ:</b> {data['group_name']}

❌ <b>Жоқ:</b> {data['original_teacher_name']}
✅ <b>Ауыстырады:</b> {data['replacement_teacher_name']}
"""
        if reason:
            text += f"\n💬 <b>Себебі:</b> {reason}"
    else:
        text = f"""
✅ <b>Подтвердите замену:</b>

📅 <b>Дата:</b> {data['selected_date'].strftime('%d.%m.%Y')}
📚 <b>Предмет:</b> {data['subject']}
👥 <b>Группа:</b> {data['group_name']}

❌ <b>Отсутствует:</b> {data['original_teacher_name']}
✅ <b>Заменяет:</b> {data['replacement_teacher_name']}
"""
        if reason:
            text += f"\n💬 <b>Причина:</b> {reason}"
    
    await state.set_state(ReplacementStates.confirm)
    await message.answer(
        text,
        reply_markup=get_confirmation_kb(lang),
        parse_mode='HTML'
    )


@router.callback_query(ReplacementStates.confirm, F.data == "confirm_replacement")
async def confirm_replacement_handler(callback: CallbackQuery, state: FSMContext, lang: str):
    """Подтверждение и создание замены"""
    await callback.answer()
    
    data = await state.get_data()
    
    session_gen = get_session()
    session = await anext(session_gen)
    
    try:
        # Получаем урок
        result = await session.execute(
            select(Lesson)
            .where(Lesson.id == data['lesson_id'])
            .options(
                selectinload(Lesson.teacher).selectinload(Teacher.user),
                selectinload(Lesson.group)
            )
        )
        lesson = result.scalar_one_or_none()
        
        if not lesson:
            await callback.message.edit_text("❌ Урок не найден")
            await state.clear()
            return
        
        # Получаем заменяющего преподавателя
        result = await session.execute(
            select(Teacher)
            .where(Teacher.id == data['replacement_teacher_id'])
            .options(selectinload(Teacher.user))
        )
        replacement_teacher = result.scalar_one_or_none()
        
        # Обновляем урок
        lesson.current_teacher_id = data['replacement_teacher_id']
        lesson.is_replaced = True
        
        # Создаём запись о замене
        replacement = Replacement(
            lesson_id=lesson.id,
            original_teacher_id=data['original_teacher_id'],
            replacement_teacher_id=data['replacement_teacher_id'],
            reason=data.get('reason'),
            created_by_id=callback.from_user.id
        )
        session.add(replacement)
        
        await session.commit()
        
        # Отправляем уведомления
        from aiogram import Bot
        bot: Bot = callback.bot
        
        # Уведомление оригинальному преподавателю
        if lesson.teacher.user_id:
            teacher_lang = lesson.teacher.user.language if lesson.teacher.user else 'ru'
            if teacher_lang == 'kk':
                notif_text = f"""
🔁 <b>Ауыстыру туралы хабарлама</b>

📅 {data['selected_date'].strftime('%d.%m.%Y')}
⏰ {lesson.start_time.strftime('%H:%M')} - {lesson.end_time.strftime('%H:%M')}
📚 {lesson.subject}
👥 {lesson.group.name}

✅ Сізді ауыстырады: {replacement_teacher.full_name}
"""
                if data.get('reason'):
                    notif_text += f"\n💬 Себебі: {data['reason']}"
            else:
                notif_text = f"""
🔁 <b>Уведомление о замене</b>

📅 {data['selected_date'].strftime('%d.%m.%Y')}
⏰ {lesson.start_time.strftime('%H:%M')} - {lesson.end_time.strftime('%H:%M')}
📚 {lesson.subject}
👥 {lesson.group.name}

✅ Вас заменяет: {replacement_teacher.full_name}
"""
                if data.get('reason'):
                    notif_text += f"\n💬 Причина: {data['reason']}"
            
            try:
                await bot.send_message(
                    lesson.teacher.user_id,
                    notif_text,
                    parse_mode='HTML'
                )
            except Exception as e:
                print(f"Ошибка отправки уведомления: {e}")
        
        # Уведомление заменяющему преподавателю
        if replacement_teacher.user_id:
            repl_lang = replacement_teacher.user.language if replacement_teacher.user else 'ru'
            if repl_lang == 'kk':
                notif_text = f"""
🔁 <b>Ауыстыру туралы хабарлама</b>

📅 {data['selected_date'].strftime('%d.%m.%Y')}
⏰ {lesson.start_time.strftime('%H:%M')} - {lesson.end_time.strftime('%H:%M')}
📚 {lesson.subject}
👥 {lesson.group.name}

❌ Жоқ: {lesson.teacher.full_name}
✅ Сіз ауыстырасыз
"""
                if data.get('reason'):
                    notif_text += f"\n💬 Себебі: {data['reason']}"
            else:
                notif_text = f"""
🔁 <b>Уведомление о замене</b>

📅 {data['selected_date'].strftime('%d.%m.%Y')}
⏰ {lesson.start_time.strftime('%H:%M')} - {lesson.end_time.strftime('%H:%M')}
📚 {lesson.subject}
👥 {lesson.group.name}

❌ Отсутствует: {lesson.teacher.full_name}
✅ Вы заменяете
"""
                if data.get('reason'):
                    notif_text += f"\n💬 Причина: {data['reason']}"
            
            try:
                await bot.send_message(
                    replacement_teacher.user_id,
                    notif_text,
                    parse_mode='HTML'
                )
            except Exception as e:
                print(f"Ошибка отправки уведомления: {e}")
    finally:
        await session.close()
        try:
            await anext(session_gen)
        except StopAsyncIteration:
            pass
    
    if lang == 'kk':
        success_text = "✅ Ауыстыру сәтті жасалды!"
    else:
        success_text = "✅ Замена успешно создана!"
    
    await callback.message.edit_text(success_text)
    await state.clear()


@router.callback_query(ReplacementStates.confirm, F.data == "cancel_replacement")
async def cancel_replacement_handler(callback: CallbackQuery, state: FSMContext, lang: str):
    """Отмена создания замены"""
    await callback.answer()
    await state.clear()
    
    if lang == 'kk':
        text = "❌ Ауыстыру болдырылмады"
    else:
        text = "❌ Создание замены отменено"
    
    await callback.message.edit_text(text)


@router.callback_query(F.data == "replacements_history")
@role_required([Role.ADMIN, Role.DEPUTY])
async def show_replacements_history(callback: CallbackQuery, lang: str):
    """Показать историю замен"""
    await callback.answer()
    
    session_gen = get_session()
    session = await anext(session_gen)
    
    try:
        # Получаем последние 20 замен
        result = await session.execute(
            select(Replacement)
            .join(Lesson)
            .options(
                selectinload(Replacement.lesson).selectinload(Lesson.group),
                selectinload(Replacement.original_teacher),
                selectinload(Replacement.replacement_teacher)
            )
            .order_by(Replacement.created_at.desc())
            .limit(20)
        )
        replacements = result.scalars().all()
        
        if not replacements:
            if lang == 'kk':
                text = "📜 <b>Ауыстырулар тарихы</b>\n\n⚠️ Тарих бос"
            else:
                text = "📜 <b>История замен</b>\n\n⚠️ История пуста"
        else:
            if lang == 'kk':
                text = "📜 <b>Ауыстырулар тарихы</b>\n\n"
            else:
                text = "📜 <b>История замен</b>\n\n"
            
            for repl in replacements:
                lesson = repl.lesson
                date_str = lesson.date.strftime('%d.%m.%Y')
                time_str = f"{lesson.start_time.strftime('%H:%M')} - {lesson.end_time.strftime('%H:%M')}"
                
                if lang == 'kk':
                    text += f"📅 {date_str} | ⏰ {time_str}\n"
                    text += f"👥 {lesson.group.name} | 📚 {lesson.subject}\n"
                    text += f"❌ {repl.original_teacher.full_name}\n"
                    text += f"✅ {repl.replacement_teacher.full_name}\n"
                    if repl.reason:
                        text += f"💬 {repl.reason}\n"
                    text += "\n"
                else:
                    text += f"📅 {date_str} | ⏰ {time_str}\n"
                    text += f"👥 {lesson.group.name} | 📚 {lesson.subject}\n"
                    text += f"❌ {repl.original_teacher.full_name}\n"
                    text += f"✅ {repl.replacement_teacher.full_name}\n"
                    if repl.reason:
                        text += f"💬 {repl.reason}\n"
                    text += "\n"
    finally:
        await session.close()
        try:
            await anext(session_gen)
        except StopAsyncIteration:
            pass
    
    await callback.message.edit_text(
        text,
        reply_markup=get_replacements_menu_kb(lang),
        parse_mode='HTML'
    )
