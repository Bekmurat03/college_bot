from aiogram import Router, types, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery
from bot.database.session import async_session_maker
from bot.services.user_service import UserService
from bot.services.lesson_service import LessonService
from bot.services.attendance_service import AttendanceService
from bot.services.group_service import GroupService
from bot.database.models import LessonStatus, AttendanceStatus, Lesson
from bot.keyboards.common import (
    get_menu_by_role, back_keyboard, lesson_actions_keyboard
)
from datetime import datetime, date
from typing import Dict, Any

router = Router()


class AttendanceStates(StatesGroup):
    """Состояния для отметки посещаемости"""
    waiting_count = State()
    marking_attendance = State()


@router.message(lambda m: m.text and "📚" in m.text and ("Мои занятия" in m.text or "сабақтарым" in m.text))
async def my_lessons_handler(message: types.Message, i18n: Dict[str, Any]):
    """Показать занятия преподавателя на сегодня и завтра"""
    async with async_session_maker() as session:
        user = await UserService.get_user_with_roles(session, message.from_user.id)
        if not user:
            await message.answer(i18n.get("common.error", "Ошибка"))
            return
        
        teacher = await UserService.get_teacher_by_user_id(session, user.telegram_id)
        if not teacher:
            await message.answer(i18n.get("common.error", "Ошибка") + ": " + "Преподаватель не найден")
            return
        
        lessons = await LessonService.get_teacher_lessons_today_tomorrow(
            session, teacher.id
        )
        
        if not lessons:
            await message.answer(
                i18n.get("lesson.no_lessons", "Нет занятий"),
                reply_markup=back_keyboard(i18n)
            )
            return
        
        today = date.today()
        text_lines = []
        current_date = None
        
        for lesson in lessons:
            if lesson.date != current_date:
                if current_date is not None:
                    text_lines.append("")
                date_str = "Сегодня" if lesson.date == today else "Завтра"
                text_lines.append(f"📅 {date_str} ({lesson.date.strftime('%d.%m.%Y')}):")
                current_date = lesson.date
            
            time_str = f"{lesson.start_time.strftime('%H:%M')}-{lesson.end_time.strftime('%H:%M')}"
            lesson_text = i18n.get("lesson.format", "{time} | {group} | {subject} | {room}").format(
                time=time_str,
                group=lesson.group.name,
                subject=lesson.subject,
                room=lesson.room or "-"
            )
            text_lines.append(lesson_text)
        
        await message.answer(
            "\n".join(text_lines),
            reply_markup=back_keyboard(i18n)
        )


@router.message(lambda m: m.text and "⏰" in m.text and ("Сейчас идёт" in m.text or "сабақ өтіп" in m.text))
async def current_lesson_handler(message: types.Message, i18n: Dict[str, Any]):
    """Показать текущий урок или действия с ним"""
    async with async_session_maker() as session:
        user = await UserService.get_user_with_roles(session, message.from_user.id)
        if not user:
            await message.answer(i18n.get("common.error", "Ошибка"))
            return
        
        teacher = await UserService.get_teacher_by_user_id(session, user.telegram_id)
        if not teacher:
            await message.answer(i18n.get("common.error", "Ошибка") + ": " + "Преподаватель не найден")
            return
        
        lesson = await LessonService.get_current_lesson(session, teacher.id)
        
        if not lesson:
            await message.answer(
                i18n.get("lesson.not_available", "Нет активного урока"),
                reply_markup=back_keyboard(i18n)
            )
            return
        
        # Формируем информацию об уроке
        time_str = f"{lesson.start_time.strftime('%H:%M')}-{lesson.end_time.strftime('%H:%M')}"
        lesson_info = f"""
📚 {lesson.subject}
👥 {lesson.group.name}
🕐 {time_str}
📍 {lesson.room or "-"}
Статус: {lesson.status.value}
"""
        
        if lesson.status == LessonStatus.SCHEDULED:
            await message.answer(
                lesson_info,
                reply_markup=lesson_actions_keyboard(i18n)
            )
        elif lesson.status == LessonStatus.STARTED:
            await message.answer(
                lesson_info + "\n" + i18n.get("lesson.started", "Урок начат"),
                reply_markup=lesson_actions_keyboard(i18n)
            )
        else:
            await message.answer(
                lesson_info,
                reply_markup=back_keyboard(i18n)
            )


@router.message(lambda m: m.text and "▶️" in m.text and ("Начал" in m.text or "бастады" in m.text))
async def start_lesson_handler(message: types.Message, i18n: Dict[str, Any]):
    """Начать урок"""
    async with async_session_maker() as session:
        user = await UserService.get_user_with_roles(session, message.from_user.id)
        if not user:
            await message.answer(i18n.get("common.error", "Ошибка"))
            return
        
        teacher = await UserService.get_teacher_by_user_id(session, user.telegram_id)
        if not teacher:
            await message.answer(i18n.get("common.error", "Ошибка"))
            return
        
        lesson = await LessonService.get_current_lesson(session, teacher.id)
        
        if not lesson:
            await message.answer(
                i18n.get("lesson.not_available", "Нет активного урока"),
                reply_markup=back_keyboard(i18n)
            )
            return
        
        await LessonService.start_lesson(session, lesson.id)
        
        await message.answer(
            i18n.get("lesson.started", "Урок начат"),
            reply_markup=lesson_actions_keyboard(i18n)
        )


@router.message(lambda m: m.text and "⏹" in m.text and ("Завершить" in m.text or "аяқтау" in m.text))
async def finish_lesson_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Завершить урок и перейти к отметке посещаемости"""
    async with async_session_maker() as session:
        user = await UserService.get_user_with_roles(session, message.from_user.id)
        if not user:
            await message.answer(i18n.get("common.error", "Ошибка"))
            return
        
        teacher = await UserService.get_teacher_by_user_id(session, user.telegram_id)
        if not teacher:
            await message.answer(i18n.get("common.error", "Ошибка"))
            return
        
        lesson = await LessonService.get_current_lesson(session, teacher.id)
        
        if not lesson or lesson.status != LessonStatus.STARTED:
            await message.answer(
                i18n.get("lesson.not_available", "Нет активного урока"),
                reply_markup=back_keyboard(i18n)
            )
            return
        
        await LessonService.complete_lesson(session, lesson.id)
        
        # Переходим к отметке посещаемости
        await state.set_state(AttendanceStates.waiting_count)
        await state.update_data(lesson_id=lesson.id)
        
        await message.answer(
            i18n.get("lesson.completed", "Урок завершён") + "\n\n" +
            i18n.get("attendance.how_many", "Сколько студентов присутствовало?"),
            reply_markup=back_keyboard(i18n)
        )


@router.message(AttendanceStates.waiting_count)
async def attendance_count_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка ввода количества присутствующих"""
    try:
        count = int(message.text)
        data = await state.get_data()
        lesson_id = data.get("lesson_id")
        
        if not lesson_id:
            await message.answer(i18n.get("common.error", "Ошибка"))
            await state.clear()
            return
        
        async with async_session_maker() as session:
            # Получаем информацию о группе и студентах
            lesson = await session.get(Lesson, lesson_id)
            if not lesson:
                await message.answer(i18n.get("common.error", "Ошибка"))
                await state.clear()
                return
            
            # Получаем список студентов с учётом отсутствий
            attendances_info = await AttendanceService.get_group_attendances_for_lesson(
                session, lesson_id
            )
            
            # Сохраняем данные в состояние
            await state.update_data(
                lesson_id=lesson_id,
                attendances_info=attendances_info,
                expected_count=count
            )
            await state.set_state(AttendanceStates.marking_attendance)
            
            # Показываем список студентов для отметки
            text = "Отметьте посещаемость:\n\n"
            for idx, info in enumerate(attendances_info, 1):
                student = info["student"]
                status_emoji = {
                    AttendanceStatus.PRESENT: "✅",
                    AttendanceStatus.LATE: "⚠️",
                    AttendanceStatus.ABSENT: "❌",
                    AttendanceStatus.SICK: "🏥",
                    AttendanceStatus.EXCUSED: "📝",
                }.get(info["status"], "❓")
                
                status_text = {
                    AttendanceStatus.PRESENT: i18n.get("attendance.present", "Присутствует"),
                    AttendanceStatus.LATE: i18n.get("attendance.late", "Опоздал"),
                    AttendanceStatus.ABSENT: i18n.get("attendance.absent", "Отсутствует"),
                    AttendanceStatus.SICK: i18n.get("attendance.sick", "Болеет"),
                    AttendanceStatus.EXCUSED: i18n.get("attendance.excused", "Отпросился"),
                }.get(info["status"], "Не отмечено")
                
                text += f"{idx}. {status_emoji} {student.full_name} - {status_text}\n"
            
            text += "\nИспользуйте команды:\n"
            text += "/present <номер> - отметить присутствующим\n"
            text += "/late <номер> - отметить опоздавшим\n"
            text += "/absent <номер> - отметить отсутствующим\n"
            text += "/finish - завершить отметку"
            
            await message.answer(text, reply_markup=back_keyboard(i18n))
    
    except ValueError:
        await message.answer("Пожалуйста, введите число")


@router.message(lambda m: m.text and m.text.startswith("/present "))
async def mark_present_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Отметить студента как присутствующего"""
    await _mark_attendance_status(
        message, state, AttendanceStatus.PRESENT, i18n
    )


@router.message(lambda m: m.text and m.text.startswith("/late "))
async def mark_late_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Отметить студента как опоздавшего"""
    await _mark_attendance_status(
        message, state, AttendanceStatus.LATE, i18n, is_late=True
    )


@router.message(lambda m: m.text and m.text.startswith("/absent "))
async def mark_absent_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Отметить студента как отсутствующего"""
    await _mark_attendance_status(
        message, state, AttendanceStatus.ABSENT, i18n
    )


async def _mark_attendance_status(
    message: types.Message,
    state: FSMContext,
    status: AttendanceStatus,
    i18n: Dict[str, Any],
    is_late: bool = False
):
    """Вспомогательная функция для отметки статуса посещаемости"""
    try:
        student_num = int(message.text.split()[1])
        data = await state.get_data()
        attendances_info = data.get("attendances_info")
        lesson_id = data.get("lesson_id")
        
        if not attendances_info or student_num < 1 or student_num > len(attendances_info):
            await message.answer("Неверный номер студента")
            return
        
        student_info = attendances_info[student_num - 1]
        student_id = student_info["student"].id
        
        async with async_session_maker() as session:
            await AttendanceService.mark_attendance(
                session, lesson_id, student_id, status, is_late
            )
            
            # Обновляем информацию в состоянии
            student_info["status"] = status
            student_info["is_late"] = is_late
            
            await message.answer(f"✅ {student_info['student'].full_name} отмечен")
    except (ValueError, IndexError):
        await message.answer("Используйте формат: /present <номер>")


@router.message(lambda m: m.text == "/finish")
async def finish_attendance_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Завершить отметку посещаемости"""
    data = await state.get_data()
    await state.clear()
    
    async with async_session_maker() as session:
        user = await UserService.get_user_with_roles(session, message.from_user.id)
        from bot.keyboards.common import get_menu_by_role
        menu = get_menu_by_role(user.active_role, i18n) if user and user.active_role else None
        await message.answer(
            i18n.get("attendance.marked", "Посещаемость отмечена"),
            reply_markup=menu
        )


@router.message(lambda m: m.text and "🔁" in m.text and ("Замены" in m.text or "Ауыстырулар" in m.text))
async def replacements_handler(message: types.Message, i18n: Dict[str, Any]):
    """Показать замены преподавателя"""
    async with async_session_maker() as session:
        user = await UserService.get_user_with_roles(session, message.from_user.id)
        if not user:
            await message.answer(i18n.get("common.error", "Ошибка"))
            return
        
        teacher = await UserService.get_teacher_by_user_id(session, user.telegram_id)
        if not teacher:
            await message.answer(i18n.get("common.error", "Ошибка"))
            return
        
        replacements = await LessonService.get_teacher_replacements(session, teacher.id)
        
        if not replacements:
            await message.answer(
                i18n.get("replacement.no_replacements", "Нет замен"),
                reply_markup=back_keyboard(i18n)
            )
            return
        
        text = []
        for repl in replacements:
            lesson = repl.lesson
            if repl.replacement_teacher_id == teacher.id:
                # Преподаватель заменяет другого
                text.append(
                    i18n.get("replacement.you_replace", "Вы заменяете:") + "\n" +
                    i18n.get("replacement.format", "{date} | {time} | {group} | {subject}").format(
                        date=lesson.date.strftime("%d.%m.%Y"),
                        time=f"{lesson.start_time.strftime('%H:%M')}-{lesson.end_time.strftime('%H:%M')}",
                        group=lesson.group.name,
                        subject=lesson.subject
                    )
                )
            elif repl.original_teacher_id == teacher.id:
                # Преподавателя заменяют
                text.append(
                    i18n.get("replacement.replaces_you", "Вас заменяют:") + "\n" +
                    i18n.get("replacement.format", "{date} | {time} | {group} | {subject}").format(
                        date=lesson.date.strftime("%d.%m.%Y"),
                        time=f"{lesson.start_time.strftime('%H:%M')}-{lesson.end_time.strftime('%H:%M')}",
                        group=lesson.group.name,
                        subject=lesson.subject
                    ) + f"\nЗаменяющий: {repl.replacement_teacher.full_name}"
                )
        
        await message.answer("\n\n".join(text), reply_markup=back_keyboard(i18n))


# Обработчик "Назад" перенесён в bot/handlers/common/navigation.py

