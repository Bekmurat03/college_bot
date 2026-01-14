from aiogram import Router, types, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery
from bot.database.session import async_session_maker
from bot.services.user_service import UserService
from bot.services.group_service import GroupService
from bot.services.absence_service import AbsenceService
from bot.database.models import AbsenceReason
from bot.keyboards.common import (
    get_menu_by_role, back_keyboard, absence_reason_keyboard,
    confirm_keyboard
)
from datetime import date, datetime
from typing import Dict, Any

router = Router()


class AbsenceStates(StatesGroup):
    """Состояния для добавления отсутствия"""
    waiting_student = State()
    waiting_reason = State()
    waiting_start_date = State()
    waiting_end_date = State()
    waiting_comment = State()


class SickLeaveStates(StatesGroup):
    """Состояния для закрытия больничного"""
    waiting_student = State()
    waiting_file = State()
    waiting_confirm = State()


@router.message(lambda m: m.text and "👥" in m.text and ("Моя группа" in m.text or "тобым" in m.text))
async def my_group_handler(message: types.Message, i18n: Dict[str, Any]):
    """Показать список студентов группы"""
    async with async_session_maker() as session:
        user = await UserService.get_user_with_roles(session, message.from_user.id)
        if not user:
            await message.answer(i18n.get("common.error", "Ошибка"))
            return
        
        curator = await UserService.get_curator_by_user_id(session, user.telegram_id)
        if not curator:
            await message.answer(i18n.get("common.error", "Ошибка") + ": " + "Куратор не найден")
            return
        
        students_info = await GroupService.get_group_students_with_status(
            session, curator.group_id
        )
        
        if not students_info:
            await message.answer(
                i18n.get("group.no_students", "Нет студентов"),
                reply_markup=back_keyboard(i18n)
            )
            return
        
        text = i18n.get("group.students", "Студенты группы") + ":\n\n"
        
        status_emoji = {
            "present": "✅",
            "sick": "🏥",
            "excused": "📝",
            "absent": "❌",
        }
        
        status_text = {
            "present": i18n.get("attendance.present", "Присутствует"),
            "sick": i18n.get("attendance.sick", "Болеет"),
            "excused": i18n.get("attendance.excused", "Отпросился"),
            "absent": i18n.get("attendance.absent", "Отсутствует"),
        }
        
        for idx, info in enumerate(students_info, 1):
            student = info["student"]
            status = info["status"]
            emoji = status_emoji.get(status, "❓")
            text_status = status_text.get(status, status)
            
            text += f"{idx}. {emoji} {student.full_name} - {text_status}\n"
        
        await message.answer(text, reply_markup=back_keyboard(i18n))


@router.message(lambda m: m.text and "🚫" in m.text and ("Отсутствия" in m.text or "жоқтығы" in m.text))
async def absences_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Начать процесс добавления отсутствия"""
    async with async_session_maker() as session:
        user = await UserService.get_user_with_roles(session, message.from_user.id)
        if not user:
            await message.answer(i18n.get("common.error", "Ошибка"))
            return
        
        curator = await UserService.get_curator_by_user_id(session, user.telegram_id)
        if not curator:
            await message.answer(i18n.get("common.error", "Ошибка"))
            return
        
        group = await GroupService.get_group_by_id(session, curator.group_id)
        if not group or not group.students:
            await message.answer(i18n.get("group.no_students", "Нет студентов"))
            return
        
        # Показываем список студентов для выбора
        text = i18n.get("absence.select_student", "Выберите студента:") + "\n\n"
        for idx, student in enumerate(group.students, 1):
            text += f"{idx}. {student.full_name}\n"
        
        await state.set_state(AbsenceStates.waiting_student)
        await state.update_data(group_id=curator.group_id, students=[s.id for s in group.students])
        
        await message.answer(text, reply_markup=back_keyboard(i18n))


@router.message(AbsenceStates.waiting_student)
async def absence_student_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка выбора студента"""
    try:
        student_num = int(message.text)
        data = await state.get_data()
        students = data.get("students")
        
        if not students or student_num < 1 or student_num > len(students):
            await message.answer("Неверный номер студента")
            return
        
        student_id = students[student_num - 1]
        await state.update_data(student_id=student_id)
        await state.set_state(AbsenceStates.waiting_reason)
        
        await message.answer(
            i18n.get("absence.reason", "Причина отсутствия:"),
            reply_markup=absence_reason_keyboard(i18n)
        )
    except ValueError:
        await message.answer("Пожалуйста, введите номер студента")


@router.callback_query(lambda c: c.data and c.data.startswith("absence_reason:"), AbsenceStates.waiting_reason)
async def absence_reason_callback(callback: CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Обработка выбора причины отсутствия"""
    reason_value = callback.data.split(":")[1]
    reason_map = {
        "sick": AbsenceReason.SICK,
        "excused": AbsenceReason.EXCUSED,
        "absent": AbsenceReason.ABSENT,
    }
    reason = reason_map.get(reason_value)
    
    if not reason:
        await callback.answer("Неверная причина")
        return
    
    await state.update_data(reason=reason)
    await state.set_state(AbsenceStates.waiting_start_date)
    
    await callback.message.edit_text(
        i18n.get("absence.start_date", "Дата начала:") + "\nФормат: ДД.ММ.ГГГГ"
    )
    await callback.answer()


@router.message(AbsenceStates.waiting_start_date)
async def absence_start_date_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка даты начала отсутствия"""
    try:
        start_date = datetime.strptime(message.text, "%d.%m.%Y").date()
        await state.update_data(start_date=start_date)
        await state.set_state(AbsenceStates.waiting_end_date)
        
        await message.answer(
            i18n.get("absence.end_date", "Дата окончания (опционально):") + "\n"
            "Формат: ДД.ММ.ГГГГ или 'нет' для однодневного отсутствия"
        )
    except ValueError:
        await message.answer("Неверный формат даты. Используйте ДД.ММ.ГГГГ")


@router.message(AbsenceStates.waiting_end_date)
async def absence_end_date_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка даты окончания отсутствия"""
    if message.text.lower() in ["нет", "no", "жоқ"]:
        await state.update_data(end_date=None)
    else:
        try:
            end_date = datetime.strptime(message.text, "%d.%m.%Y").date()
            data = await state.get_data()
            start_date = data.get("start_date")
            if end_date < start_date:
                await message.answer("Дата окончания должна быть позже даты начала")
                return
            await state.update_data(end_date=end_date)
        except ValueError:
            await message.answer("Неверный формат даты. Используйте ДД.ММ.ГГГГ или 'нет'")
            return
    
    await state.set_state(AbsenceStates.waiting_comment)
    await message.answer(
        i18n.get("absence.comment", "Комментарий:") + "\n(или 'нет' чтобы пропустить)"
    )


@router.message(AbsenceStates.waiting_comment)
async def absence_comment_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка комментария и создание отсутствия"""
    comment = None if message.text.lower() in ["нет", "no", "жоқ"] else message.text
    
    data = await state.get_data()
    await state.clear()
    
    async with async_session_maker() as session:
        absence = await AbsenceService.create_absence(
            session=session,
            student_id=data["student_id"],
            reason=data["reason"],
            start_date=data["start_date"],
            end_date=data.get("end_date"),
            comment=comment
        )
        
        async with async_session_maker() as session:
            user = await UserService.get_user_with_roles(session, message.from_user.id)
            menu = get_menu_by_role(user.active_role, i18n) if user and user.active_role else None
            await message.answer(
                i18n.get("absence.added", "Отсутствие добавлено"),
                reply_markup=menu
            )


@router.message(lambda m: m.text and "📎" in m.text and ("Закрыть больничный" in m.text or "Ауру парағын жабу" in m.text))
async def close_sick_leave_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Начать процесс закрытия больничного"""
    async with async_session_maker() as session:
        user = await UserService.get_user_with_roles(session, message.from_user.id)
        if not user:
            await message.answer(i18n.get("common.error", "Ошибка"))
            return
        
        curator = await UserService.get_curator_by_user_id(session, user.telegram_id)
        if not curator:
            await message.answer(i18n.get("common.error", "Ошибка"))
            return
        
        students_with_sick = await GroupService.get_students_with_open_sick_leave(
            session, curator.group_id
        )
        
        if not students_with_sick:
            await message.answer(
                i18n.get("sick.no_open", "Нет открытых больничных"),
                reply_markup=back_keyboard(i18n)
            )
            return
        
        text = i18n.get("sick.select_student", "Выберите студента с открытым больничным:") + "\n\n"
        student_data = []
        for idx, info in enumerate(students_with_sick, 1):
            student = info["student"]
            absence = info["absence"]
            text += f"{idx}. {student.full_name}\n"
            student_data.append({"student_id": student.id, "absence_id": absence.id})
        
        await state.set_state(SickLeaveStates.waiting_student)
        await state.update_data(students=student_data)
        
        await message.answer(text, reply_markup=back_keyboard(i18n))


@router.message(SickLeaveStates.waiting_student)
async def sick_leave_student_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка выбора студента для закрытия больничного"""
    try:
        student_num = int(message.text)
        data = await state.get_data()
        students = data.get("students")
        
        if not students or student_num < 1 or student_num > len(students):
            await message.answer("Неверный номер студента")
            return
        
        student_info = students[student_num - 1]
        await state.update_data(
            absence_id=student_info["absence_id"],
            student_id=student_info["student_id"]
        )
        await state.set_state(SickLeaveStates.waiting_file)
        
        await message.answer(
            i18n.get("sick.upload_certificate", "Загрузите фото/скан справки:"),
            reply_markup=back_keyboard(i18n)
        )
    except ValueError:
        await message.answer("Пожалуйста, введите номер студента")


@router.message(SickLeaveStates.waiting_file, F.photo | F.document)
async def sick_leave_file_handler(message: types.Message, i18n: Dict[str, Any], state: FSMContext):
    """Обработка загрузки файла справки"""
    file_id = None
    
    if message.photo:
        # Берём фото наибольшего размера
        file_id = message.photo[-1].file_id
    elif message.document:
        file_id = message.document.file_id
    
    if not file_id:
        await message.answer(i18n.get("sick.file_required", "Необходимо загрузить файл справки"))
        return
    
    await state.update_data(file_id=file_id)
    await state.set_state(SickLeaveStates.waiting_confirm)
    
    await message.answer(
        i18n.get("sick.confirm", "Подтвердить закрытие больничного?"),
        reply_markup=confirm_keyboard(i18n, "close_sick")
    )


@router.message(SickLeaveStates.waiting_file)
async def sick_leave_file_invalid_handler(message: types.Message, i18n: Dict[str, Any]):
    """Обработка некорректного типа сообщения"""
    await message.answer(i18n.get("sick.file_required", "Необходимо загрузить файл справки"))


@router.callback_query(lambda c: c.data == "confirm:close_sick", SickLeaveStates.waiting_confirm)
async def sick_leave_confirm_callback(callback: CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Подтверждение закрытия больничного"""
    data = await state.get_data()
    absence_id = data.get("absence_id")
    file_id = data.get("file_id")
    
    if not absence_id or not file_id:
        await callback.answer(i18n.get("common.error", "Ошибка"))
        return
    
    async with async_session_maker() as session:
        absence = await AbsenceService.close_sick_leave(session, absence_id, file_id)
        
        if absence:
            await callback.message.edit_text(
                i18n.get("sick.closed", "Больничный закрыт")
            )
        else:
            await callback.message.edit_text(
                i18n.get("common.error", "Ошибка")
            )
    
    await state.clear()
    await callback.answer()


@router.callback_query(lambda c: c.data == "cancel:close_sick")
async def sick_leave_cancel_callback(callback: CallbackQuery, i18n: Dict[str, Any], state: FSMContext):
    """Отмена закрытия больничного"""
    await state.clear()
    await callback.message.delete()
    await callback.answer()


@router.message(lambda m: m.text and "📊" in m.text and ("Статистика" in m.text or "статистикасы" in m.text))
async def stats_handler(message: types.Message, i18n: Dict[str, Any]):
    """Показать статистику группы"""
    async with async_session_maker() as session:
        user = await UserService.get_user_with_roles(session, message.from_user.id)
        if not user:
            await message.answer(i18n.get("common.error", "Ошибка"))
            return
        
        curator = await UserService.get_curator_by_user_id(session, user.telegram_id)
        if not curator:
            await message.answer(i18n.get("common.error", "Ошибка"))
            return
        
        stats = await GroupService.get_group_statistics(session, curator.group_id)
        
        text = i18n.get("stats.group_status", "Общее состояние группы") + ":\n\n"
        text += f"Всего студентов: {stats['total_students']}\n\n"
        
        text += i18n.get("stats.absences", "Количество пропусков") + ":\n"
        absences = stats.get("absences_by_reason", {})
        text += f"Болели: {absences.get('sick', 0)}\n"
        text += f"Отпросились: {absences.get('excused', 0)}\n"
        text += f"Неявки: {absences.get('absent', 0)}\n\n"
        
        text += i18n.get("stats.reasons", "Причины отсутствий") + ":\n"
        attendance = stats.get("attendance_by_status", {})
        text += f"Присутствовали: {attendance.get('present', 0)}\n"
        text += f"Опоздали: {attendance.get('late', 0)}\n"
        text += f"Отсутствовали: {attendance.get('absent', 0)}\n"
        
        await message.answer(text, reply_markup=back_keyboard(i18n))


# Обработчик "Назад" перенесён в bot/handlers/common/navigation.py

