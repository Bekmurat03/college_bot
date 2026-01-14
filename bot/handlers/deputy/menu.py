from aiogram import Router, types
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from bot.database.session import async_session_maker
from bot.services.user_service import UserService
from bot.services.lesson_service import LessonService
from bot.services.workload_service import WorkloadService
from bot.services.replacement_service import ReplacementService
from bot.database.models import Teacher, Group, Lesson
from bot.keyboards.common import get_menu_by_role, back_keyboard, confirm_keyboard
from datetime import date
from typing import Dict, Any
from sqlalchemy import select
from sqlalchemy.orm import selectinload

router = Router()


class ReplacementStates(StatesGroup):
    """Состояния для создания замены"""
    waiting_teacher = State()
    waiting_lesson = State()
    waiting_replacement_teacher = State()
    waiting_reason = State()


@router.message(lambda m: m.text and "📅" in m.text and ("Сегодня" in m.text or "Бүгін" in m.text))
async def today_handler(message: types.Message, i18n: Dict[str, Any]):
    """Показать текущие занятия"""
    async with async_session_maker() as session:
        lessons = await LessonService.get_ongoing_lessons(session)
        
        if not lessons:
            await message.answer(
                i18n.get("deputy.today.no_lessons", "Нет активных занятий"),
                reply_markup=back_keyboard(i18n)
            )
            return
        
        text = i18n.get("deputy.today.ongoing", "Сейчас идут занятия:") + "\n\n"
        for lesson in lessons:
            end_time_str = lesson.end_time.strftime("%H:%M")
            text += i18n.get("deputy.today.lesson", "Преподаватель: {teacher}\nГруппа: {group}\nОкончание: {end_time}").format(
                teacher=lesson.teacher.full_name,
                group=lesson.group.name,
                end_time=end_time_str
            )
            text += "\n\n"
        
        await message.answer(text, reply_markup=back_keyboard(i18n))


@router.message(lambda m: m.text and "📊" in m.text and ("Нагрузка" in m.text or "жүктемесі" in m.text))
async def workload_handler(message: types.Message, i18n: Dict[str, Any]):
    """Показать нагрузку преподавателей"""
    async with async_session_maker() as session:
        # Получаем нагрузку всех преподавателей
        workloads = await WorkloadService.get_all_teachers_workload(session)
        
        if not workloads:
            await message.answer(
                "Нет данных о преподавателях",
                reply_markup=back_keyboard(i18n)
            )
            return
        
        # Формируем текст
        text = "📊 Нагрузка преподавателей:\n\n"
        
        for workload in workloads:
            teacher = workload.get('teacher')
            if not teacher:
                continue
            
            text += i18n.get("deputy.workload.teacher", "Преподаватель: {name}").format(
                name=teacher.full_name
            ) + "\n"
            
            text += i18n.get("deputy.workload.total", "Всего пар: {total}").format(
                total=workload.get('total_lessons', 0)
            ) + "\n"
            
            text += i18n.get("deputy.workload.completed", "Проведено: {completed}").format(
                completed=workload.get('completed', 0)
            ) + "\n"
            
            text += i18n.get("deputy.workload.remaining", "Осталось: {remaining}").format(
                remaining=workload.get('remaining', 0)
            ) + "\n"
            
            text += i18n.get("deputy.workload.replacements_given", "Принял замен: {given}").format(
                given=workload.get('replacements_given', 0)
            ) + "\n"
            
            text += i18n.get("deputy.workload.replacements_taken", "Отдал замен: {taken}").format(
                taken=workload.get('replacements_taken', 0)
            ) + "\n\n"
        
        # Telegram имеет ограничение на длину сообщения (4096 символов)
        # Разбиваем на несколько сообщений, если текст слишком длинный
        if len(text) > 4000:
            # Разбиваем по преподавателям
            current_text = "📊 Нагрузка преподавателей:\n\n"
            for workload in workloads:
                teacher = workload.get('teacher')
                if not teacher:
                    continue
                
                teacher_text = (
                    i18n.get("deputy.workload.teacher", "Преподаватель: {name}").format(
                        name=teacher.full_name
                    ) + "\n" +
                    i18n.get("deputy.workload.total", "Всего пар: {total}").format(
                        total=workload.get('total_lessons', 0)
                    ) + "\n" +
                    i18n.get("deputy.workload.completed", "Проведено: {completed}").format(
                        completed=workload.get('completed', 0)
                    ) + "\n" +
                    i18n.get("deputy.workload.remaining", "Осталось: {remaining}").format(
                        remaining=workload.get('remaining', 0)
                    ) + "\n" +
                    i18n.get("deputy.workload.replacements_given", "Принял замен: {given}").format(
                        given=workload.get('replacements_given', 0)
                    ) + "\n" +
                    i18n.get("deputy.workload.replacements_taken", "Отдал замен: {taken}").format(
                        taken=workload.get('replacements_taken', 0)
                    ) + "\n\n"
                )
                
                if len(current_text + teacher_text) > 4000:
                    await message.answer(current_text, reply_markup=back_keyboard(i18n))
                    current_text = teacher_text
                else:
                    current_text += teacher_text
            
            if current_text.strip():
                await message.answer(current_text, reply_markup=back_keyboard(i18n))
        else:
            await message.answer(text, reply_markup=back_keyboard(i18n))


@router.message(lambda m: m.text and "🔁" in m.text and ("Замены" in m.text or "Ауыстырулар" in m.text))
async def replacements_handler(message: types.Message, i18n: Dict[str, Any]):
    """Показать список замен и предложить создать новую"""
    async with async_session_maker() as session:
        # Получаем ближайшие замены
        replacements = await ReplacementService.get_upcoming_replacements(session)
        
        text = i18n.get("deputy.replacement.list", "Список замен:") + "\n\n"
        
        if replacements:
            for repl in replacements[:10]:  # Показываем первые 10
                lesson = repl.lesson
                date_str = lesson.date.strftime("%d.%m.%Y")
                time_str = f"{lesson.start_time.strftime('%H:%M')}-{lesson.end_time.strftime('%H:%M')}"
                
                text += i18n.get("deputy.replacement.format", 
                    "{date} | {time} | {group} | {subject}\nОригинальный: {original}\nЗаменяющий: {replacement}").format(
                    date=date_str,
                    time=time_str,
                    group=lesson.group.name,
                    subject=lesson.subject,
                    original=repl.original_teacher.full_name,
                    replacement=repl.replacement_teacher.full_name
                )
                if repl.reason:
                    text += f"\nПричина: {repl.reason}"
                text += "\n\n"
        else:
            text += i18n.get("deputy.replacement.no_replacements", "Нет назначенных замен")
        
        text += "\n\nДля создания новой замены отправьте /create_replacement"
        
        await message.answer(text, reply_markup=back_keyboard(i18n))


@router.message(lambda m: m.text and m.text.startswith("/create_replacement"))
async def create_replacement_start(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Начать процесс создания замены"""
    async with async_session_maker() as session:
        # Получаем всех преподавателей
        teachers_result = await session.execute(
            select(Teacher).order_by(Teacher.full_name)
        )
        teachers = list(teachers_result.scalars().all())
        
        if not teachers:
            await message.answer("Нет преподавателей в системе", reply_markup=back_keyboard(i18n))
            return
        
        # Создаём клавиатуру с преподавателями
        keyboard_buttons = []
        for idx, teacher in enumerate(teachers, 1):
            keyboard_buttons.append([
                InlineKeyboardButton(
                    text=f"{idx}. {teacher.full_name}",
                    callback_data=f"repl_teacher:{teacher.id}"
                )
            ])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        await state.set_state(ReplacementStates.waiting_teacher)
        await state.update_data(teachers={teacher.id: teacher.id for teacher in teachers})
        
        await message.answer(
            i18n.get("deputy.replacement.select_teacher", "Выберите преподавателя, который будет отсутствовать:"),
            reply_markup=keyboard
        )


@router.message(lambda m: m.text and "📋" in m.text and ("Расписание" in m.text or "Кесте" in m.text))
async def schedule_handler(message: types.Message, i18n: Dict[str, Any]):
    """Просмотр расписания"""
    # Предлагаем выбрать тип просмотра
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=i18n.get("deputy.schedule.by_group", "По группам"),
                    callback_data="schedule_view:group"
                )
            ],
            [
                InlineKeyboardButton(
                    text=i18n.get("deputy.schedule.by_teacher", "По преподавателям"),
                    callback_data="schedule_view:teacher"
                )
            ],
            [
                InlineKeyboardButton(
                    text=i18n.get("deputy.schedule.by_date", "По дате"),
                    callback_data="schedule_view:date"
                )
            ]
        ]
    )
    
    await message.answer(
        "Выберите способ просмотра расписания:",
        reply_markup=keyboard
    )


@router.callback_query(lambda c: c.data and c.data.startswith("repl_teacher:"), ReplacementStates.waiting_teacher)
async def replacement_teacher_callback(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Обработка выбора преподавателя, который будет отсутствовать"""
    teacher_id = int(callback.data.split(":")[1])
    
    async with async_session_maker() as session:
        # Получаем уроки этого преподавателя
        lessons = await ReplacementService.get_lessons_for_replacement(session, teacher_id)
        
        if not lessons:
            await callback.message.edit_text(
                i18n.get("deputy.replacement.no_lessons", "Нет уроков для замены")
            )
            await state.clear()
            await callback.answer()
            return
        
        # Создаём клавиатуру с уроками
        keyboard_buttons = []
        for idx, lesson in enumerate(lessons[:20], 1):  # Ограничиваем 20 уроками
            date_str = lesson.date.strftime("%d.%m")
            time_str = lesson.start_time.strftime("%H:%M")
            button_text = f"{idx}. {date_str} {time_str} | {lesson.group.name} | {lesson.subject}"
            keyboard_buttons.append([
                InlineKeyboardButton(
                    text=button_text,
                    callback_data=f"repl_lesson:{lesson.id}"
                )
            ])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        await state.update_data(original_teacher_id=teacher_id)
        await state.set_state(ReplacementStates.waiting_lesson)
        
        await callback.message.edit_text(
            i18n.get("deputy.replacement.select_lesson", "Выберите урок для замены:"),
            reply_markup=keyboard
        )
        await callback.answer()


@router.callback_query(lambda c: c.data and c.data.startswith("repl_lesson:"), ReplacementStates.waiting_lesson)
async def replacement_lesson_callback(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Обработка выбора урока"""
    lesson_id = int(callback.data.split(":")[1])
    data = await state.get_data()
    original_teacher_id = data.get("original_teacher_id")
    
    async with async_session_maker() as session:
        # Получаем всех преподавателей, кроме того, который отсутствует
        teachers_result = await session.execute(
            select(Teacher)
            .where(Teacher.id != original_teacher_id)
            .order_by(Teacher.full_name)
        )
        teachers = list(teachers_result.scalars().all())
        
        if not teachers:
            await callback.message.edit_text("Нет доступных преподавателей для замены")
            await state.clear()
            await callback.answer()
            return
        
        # Создаём клавиатуру с заменяющими преподавателями
        keyboard_buttons = []
        for idx, teacher in enumerate(teachers, 1):
            keyboard_buttons.append([
                InlineKeyboardButton(
                    text=f"{idx}. {teacher.full_name}",
                    callback_data=f"repl_replacement_teacher:{teacher.id}"
                )
            ])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        await state.update_data(lesson_id=lesson_id)
        await state.set_state(ReplacementStates.waiting_replacement_teacher)
        
        await callback.message.edit_text(
            i18n.get("deputy.replacement.select_replacement_teacher", "Выберите преподавателя на замену:"),
            reply_markup=keyboard
        )
        await callback.answer()


@router.callback_query(lambda c: c.data and c.data.startswith("repl_replacement_teacher:"), ReplacementStates.waiting_replacement_teacher)
async def replacement_replacement_teacher_callback(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Обработка выбора заменяющего преподавателя"""
    replacement_teacher_id = int(callback.data.split(":")[1])
    
    await state.update_data(replacement_teacher_id=replacement_teacher_id)
    await state.set_state(ReplacementStates.waiting_reason)
    
    await callback.message.edit_text(
        i18n.get("deputy.replacement.reason", "Укажите причину замены (опционально):") + "\n"
        "Или отправьте 'нет' / 'нет' для пропуска"
    )
    await callback.answer()


@router.message(ReplacementStates.waiting_reason)
async def replacement_reason_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка причины замены и создание замены"""
    reason = None
    if message.text.lower() not in ["нет", "no", "жоқ"]:
        reason = message.text
    
    data = await state.get_data()
    lesson_id = data.get("lesson_id")
    replacement_teacher_id = data.get("replacement_teacher_id")
    
    async with async_session_maker() as session:
        try:
            replacement = await ReplacementService.create_replacement(
                session=session,
                lesson_id=lesson_id,
                replacement_teacher_id=replacement_teacher_id,
                created_by_id=message.from_user.id,
                reason=reason
            )
            
            await message.answer(
                i18n.get("deputy.replacement.created", "Замена успешно назначена"),
                reply_markup=back_keyboard(i18n)
            )
        except ValueError as e:
            await message.answer(
                f"Ошибка: {str(e)}",
                reply_markup=back_keyboard(i18n)
            )
    
    await state.clear()


class ScheduleViewStates(StatesGroup):
    """Состояния для просмотра расписания"""
    waiting_date = State()


@router.callback_query(lambda c: c.data and c.data.startswith("schedule_view:"))
async def schedule_view_callback(callback: types.CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Обработка выбора типа просмотра расписания"""
    view_type = callback.data.split(":")[1]
    
    async with async_session_maker() as session:
        if view_type == "group":
            # Показываем список групп
            groups_result = await session.execute(
                select(Group).order_by(Group.name)
            )
            groups = list(groups_result.scalars().all())
            
            if not groups:
                await callback.message.edit_text("Нет групп в системе")
                await callback.answer()
                return
            
            keyboard_buttons = []
            for group in groups:
                keyboard_buttons.append([
                    InlineKeyboardButton(
                        text=group.name,
                        callback_data=f"schedule_group:{group.id}"
                    )
                ])
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
            await callback.message.edit_text(
                i18n.get("deputy.schedule.select_group", "Выберите группу:"),
                reply_markup=keyboard
            )
            
        elif view_type == "teacher":
            # Показываем список преподавателей
            teachers_result = await session.execute(
                select(Teacher).order_by(Teacher.full_name)
            )
            teachers = list(teachers_result.scalars().all())
            
            if not teachers:
                await callback.message.edit_text("Нет преподавателей в системе")
                await callback.answer()
                return
            
            keyboard_buttons = []
            for teacher in teachers:
                keyboard_buttons.append([
                    InlineKeyboardButton(
                        text=teacher.full_name,
                        callback_data=f"schedule_teacher:{teacher.id}"
                    )
                ])
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
            await callback.message.edit_text(
                i18n.get("deputy.schedule.select_teacher", "Выберите преподавателя:"),
                reply_markup=keyboard
            )
            
        elif view_type == "date":
            # Запрашиваем дату
            await state.set_state(ScheduleViewStates.waiting_date)
            await callback.message.edit_text(
                i18n.get("deputy.schedule.enter_date", "Введите дату (ДД.ММ.ГГГГ):")
            )
    
    await callback.answer()


@router.callback_query(lambda c: c.data and c.data.startswith("schedule_group:"))
async def schedule_by_group_callback(callback: types.CallbackQuery, i18n: Dict[str, Any]):
    """Показать расписание группы"""
    group_id = int(callback.data.split(":")[1])
    
    async with async_session_maker() as session:
        group = await session.get(Group, group_id)
        
        if not group:
            await callback.message.edit_text("Группа не найдена")
            await callback.answer()
            return
        
        # Получаем все занятия группы, отсортированные по дате и времени
        lessons_result = await session.execute(
            select(Lesson)
            .where(Lesson.group_id == group_id)
            .options(selectinload(Lesson.teacher))
            .order_by(Lesson.date, Lesson.start_time)
            .limit(50)  # Ограничиваем для избежания длинных сообщений
        )
        lessons = list(lessons_result.scalars().all())
        
        if not lessons:
            await callback.message.edit_text(
                i18n.get("deputy.schedule.no_lessons", "Нет занятий")
            )
            await callback.answer()
            return
        
        text = f"📋 Расписание группы {group.name}:\n\n"
        current_date = None
        
        for lesson in lessons:
            if lesson.date != current_date:
                if current_date is not None:
                    text += "\n"
                text += f"📅 {lesson.date.strftime('%d.%m.%Y')}:\n"
                current_date = lesson.date
            
            time_str = f"{lesson.start_time.strftime('%H:%M')}-{lesson.end_time.strftime('%H:%M')}"
            room = lesson.room or "-"
            
            text += i18n.get("deputy.schedule.format", 
                "{date} | {time} | {subject} | {room}\nПреподаватель: {teacher}").format(
                date="",
                time=time_str,
                subject=lesson.subject,
                room=room,
                teacher=lesson.teacher.full_name
            ) + "\n"
        
        if len(text) > 4000:
            # Разбиваем на части
            parts = text.split("\n\n")
            current_part = ""
            for part in parts:
                if len(current_part + part) > 4000:
                    await callback.message.answer(current_part)
                    current_part = part + "\n\n"
                else:
                    current_part += part + "\n\n"
            if current_part.strip():
                await callback.message.answer(current_part)
        else:
            await callback.message.edit_text(text)
        
        await callback.answer()


@router.callback_query(lambda c: c.data and c.data.startswith("schedule_teacher:"))
async def schedule_by_teacher_callback(callback: types.CallbackQuery, i18n: Dict[str, Any]):
    """Показать расписание преподавателя"""
    teacher_id = int(callback.data.split(":")[1])
    
    async with async_session_maker() as session:
        teacher = await session.get(Teacher, teacher_id)
        
        if not teacher:
            await callback.message.edit_text("Преподаватель не найден")
            await callback.answer()
            return
        
        # Получаем все занятия преподавателя
        lessons_result = await session.execute(
            select(Lesson)
            .where(Lesson.teacher_id == teacher_id)
            .options(selectinload(Lesson.group))
            .order_by(Lesson.date, Lesson.start_time)
            .limit(50)
        )
        lessons = list(lessons_result.scalars().all())
        
        if not lessons:
            await callback.message.edit_text(
                i18n.get("deputy.schedule.no_lessons", "Нет занятий")
            )
            await callback.answer()
            return
        
        text = f"📋 Расписание преподавателя {teacher.full_name}:\n\n"
        current_date = None
        
        for lesson in lessons:
            if lesson.date != current_date:
                if current_date is not None:
                    text += "\n"
                text += f"📅 {lesson.date.strftime('%d.%m.%Y')}:\n"
                current_date = lesson.date
            
            time_str = f"{lesson.start_time.strftime('%H:%M')}-{lesson.end_time.strftime('%H:%M')}"
            room = lesson.room or "-"
            
            text += i18n.get("deputy.schedule.format", 
                "{date} | {time} | {subject} | {room}\nПреподаватель: {teacher}").format(
                date="",
                time=time_str,
                subject=lesson.subject,
                room=room,
                teacher=lesson.group.name  # Вместо преподавателя показываем группу
            ) + f"\nГруппа: {lesson.group.name}\n"
        
        if len(text) > 4000:
            parts = text.split("\n\n")
            current_part = ""
            for part in parts:
                if len(current_part + part) > 4000:
                    await callback.message.answer(current_part)
                    current_part = part + "\n\n"
                else:
                    current_part += part + "\n\n"
            if current_part.strip():
                await callback.message.answer(current_part)
        else:
            await callback.message.edit_text(text)
        
        await callback.answer()


@router.message(ScheduleViewStates.waiting_date)
async def schedule_by_date_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Показать расписание на дату"""
    try:
        from datetime import datetime
        target_date = datetime.strptime(message.text, "%d.%m.%Y").date()
        
        async with async_session_maker() as session:
            lessons = await LessonService.get_lessons_by_date(session, target_date)
            
            if not lessons:
                await message.answer(
                    i18n.get("deputy.schedule.no_lessons", "Нет занятий"),
                    reply_markup=back_keyboard(i18n)
                )
                await state.clear()
                return
            
            text = f"📋 Расписание на {target_date.strftime('%d.%m.%Y')}:\n\n"
            
            for lesson in lessons:
                time_str = f"{lesson.start_time.strftime('%H:%M')}-{lesson.end_time.strftime('%H:%M')}"
                room = lesson.room or "-"
                
                text += i18n.get("deputy.schedule.format", 
                    "{date} | {time} | {subject} | {room}\nПреподаватель: {teacher}").format(
                    date="",
                    time=time_str,
                    subject=lesson.subject,
                    room=room,
                    teacher=lesson.teacher.full_name
                ) + f"\nГруппа: {lesson.group.name}\n\n"
            
            if len(text) > 4000:
                # Разбиваем на части
                parts = text.split("\n\n")
                current_part = ""
                for part in parts:
                    if len(current_part + part) > 4000:
                        await message.answer(current_part)
                        current_part = part + "\n\n"
                    else:
                        current_part += part + "\n\n"
                if current_part.strip():
                    await message.answer(current_part)
            else:
                await message.answer(text, reply_markup=back_keyboard(i18n))
        
        await state.clear()
    except ValueError:
        await message.answer("Неверный формат даты. Используйте ДД.ММ.ГГГГ")


# Обработчик "Назад" перенесён в bot/handlers/common/navigation.py

