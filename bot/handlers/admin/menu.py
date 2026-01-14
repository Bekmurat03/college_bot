from aiogram import Router, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from bot.database.session import async_session_maker
from bot.services.user_service import UserService
from bot.services.lesson_service import LessonService
from bot.services.admin_group_service import AdminGroupService
from bot.services.admin_absence_service import AdminAbsenceService
from bot.services.admin_summary_service import AdminSummaryService
from bot.keyboards.common import get_menu_by_role, back_keyboard
from typing import Dict, Any
from sqlalchemy import select
from sqlalchemy.orm import selectinload

router = Router()


@router.message(lambda m: m.text and "⏰" in m.text and ("Сейчас идут" in m.text or "сабақтар өтіп" in m.text))
async def current_lessons_handler(message: types.Message, i18n: Dict[str, Any]):
    """Показать текущие занятия"""
    async with async_session_maker() as session:
        lessons = await LessonService.get_ongoing_lessons(session)
        
        if not lessons:
            await message.answer(
                i18n.get("deputy.today.no_lessons", "Нет активных занятий"),
                reply_markup=back_keyboard(i18n)
            )
            return
        
        text = ""
        for lesson in lessons:
            status_text = lesson.status.value
            text += i18n.get("admin.current.lesson", "Преподаватель: {teacher}\nГруппа: {group}\nПредмет: {subject}\nСтатус: {status}").format(
                teacher=lesson.teacher.full_name,
                group=lesson.group.name,
                subject=lesson.subject,
                status=status_text
            )
            text += "\n\n"
        
        await message.answer(text, reply_markup=back_keyboard(i18n))


@router.message(lambda m: m.text and "👥" in m.text and ("Группы" in m.text or "Топтар" in m.text))
async def groups_handler(message: types.Message, i18n: Dict[str, Any]):
    """Показать список групп"""
    async with async_session_maker() as session:
        groups = await AdminGroupService.get_all_groups(session)
        
        if not groups:
            await message.answer(
                "Нет групп в системе",
                reply_markup=back_keyboard(i18n)
            )
            return
        
        # Создаём клавиатуру с группами
        keyboard_buttons = []
        for group in groups:
            keyboard_buttons.append([
                InlineKeyboardButton(
                    text=group.name,
                    callback_data=f"admin_group:{group.id}"
                )
            ])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        await message.answer(
            i18n.get("admin.groups.list", "Список групп:"),
            reply_markup=keyboard
        )


@router.callback_query(lambda c: c.data and c.data.startswith("admin_group:"))
async def group_statistics_callback(callback: types.CallbackQuery, i18n: Dict[str, Any]):
    """Показать детальную статистику группы"""
    group_id = int(callback.data.split(":")[1])
    
    async with async_session_maker() as session:
        stats = await AdminGroupService.get_group_detailed_statistics(session, group_id)
        
        if not stats:
            await callback.message.edit_text("Группа не найдена")
            await callback.answer()
            return
        
        group = stats.get('group')
        text = i18n.get("admin.groups.statistics", "Статистика группы {name}:").format(
            name=group.name
        ) + "\n\n"
        
        text += i18n.get("admin.groups.total_students", "Всего студентов: {count}").format(
            count=stats.get('total_students', 0)
        ) + "\n"
        
        attendance_percentage = stats.get('attendance_percentage', 0)
        text += i18n.get("admin.groups.attendance_percentage", "Посещаемость: {percentage}%").format(
            percentage=f"{attendance_percentage:.1f}"
        ) + "\n\n"
        
        # Статистика посещаемости
        attendance_stats = stats.get('attendance_stats', {})
        if attendance_stats:
            text += i18n.get("admin.groups.attendance_stats", "Статистика посещаемости:") + "\n"
            text += i18n.get("admin.groups.present", "Присутствовали: {count}").format(
                count=attendance_stats.get('present', 0)
            ) + "\n"
            text += i18n.get("admin.groups.late", "Опоздали: {count}").format(
                count=attendance_stats.get('late', 0)
            ) + "\n"
            text += i18n.get("admin.groups.absent", "Отсутствовали: {count}").format(
                count=attendance_stats.get('absent', 0)
            ) + "\n\n"
        else:
            text += i18n.get("admin.groups.attendance_stats", "Статистика посещаемости:") + "\n"
            text += i18n.get("admin.groups.no_data", "Нет данных") + "\n\n"
        
        # Статистика отсутствий
        absence_stats = stats.get('absence_stats', {})
        if absence_stats:
            text += i18n.get("admin.groups.absence_stats", "Статистика отсутствий:") + "\n"
            text += i18n.get("admin.groups.sick", "Болели: {count}").format(
                count=absence_stats.get('sick', 0)
            ) + "\n"
            text += i18n.get("admin.groups.excused", "Отпросились: {count}").format(
                count=absence_stats.get('excused', 0)
            ) + "\n\n"
        
        # Проблемные ситуации
        problems = stats.get('problems', [])
        if problems:
            text += i18n.get("admin.groups.problems", "⚠️ Проблемные ситуации:") + "\n"
            for problem in problems:
                text += f"  • {problem}\n"
        else:
            text += i18n.get("admin.groups.no_problems", "✅ Проблем не выявлено") + "\n"
        
        await callback.message.edit_text(text)
        await callback.answer()


@router.message(lambda m: m.text and "🚫" in m.text and ("Отсутствия" in m.text or "жоқтығы" in m.text))
async def absences_handler(message: types.Message, i18n: Dict[str, Any]):
    """Показать меню отсутствий студентов"""
    async with async_session_maker() as session:
        # Получаем болеющих студентов
        sick_students = await AdminAbsenceService.get_sick_students(session)
        closed_sick = await AdminAbsenceService.get_closed_sick_leaves(session, limit=20)
        
        text = ""
        
        # Активные больничные
        text += i18n.get("admin.absences.sick_students", "Студенты, которые болеют:") + "\n\n"
        if sick_students:
            for idx, item in enumerate(sick_students[:10], 1):  # Ограничиваем 10
                student = item['student']
                group = item['group']
                absence = item['absence']
                start = absence.start_date.strftime("%d.%m.%Y")
                end = absence.end_date.strftime("%d.%m.%Y") if absence.end_date else "..."
                
                text += f"{idx}. {student.full_name} | {group.name}\n"
                text += f"   Период: {start} - {end}\n\n"
        else:
            text += i18n.get("admin.absences.no_sick", "Нет активных больничных") + "\n\n"
        
        # Закрытые больничные - создаём список с кнопками для просмотра справок
        text += i18n.get("admin.absences.closed_sick", "Закрытые больничные:") + "\n\n"
        
        keyboard_buttons = []
        if closed_sick:
            for idx, item in enumerate(closed_sick[:15], 1):  # Ограничиваем 15 для клавиатуры
                student = item['student']
                group = item['group']
                absence = item['absence']
                start = absence.start_date.strftime("%d.%m.%Y")
                end = absence.end_date.strftime("%d.%m.%Y") if absence.end_date else absence.closed_at.strftime("%d.%m.%Y") if absence.closed_at else "..."
                
                text += f"{idx}. {student.full_name} | {group.name}\n"
                text += f"   Период: {start} - {end}\n\n"
                
                # Добавляем кнопку для просмотра справки, если есть файл
                if absence.medical_cert_file_id:
                    keyboard_buttons.append([
                        InlineKeyboardButton(
                            text=f"{student.full_name} ({group.name})",
                            callback_data=f"admin_cert:{absence.id}"
                        )
                    ])
        else:
            text += i18n.get("admin.absences.no_closed", "Нет закрытых больничных") + "\n"
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons) if keyboard_buttons else None
        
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
                await message.answer(current_part, reply_markup=keyboard or back_keyboard(i18n))
        else:
            await message.answer(text, reply_markup=keyboard or back_keyboard(i18n))


@router.callback_query(lambda c: c.data and c.data.startswith("admin_cert:"))
async def view_certificate_callback(callback: types.CallbackQuery, i18n: Dict[str, Any]):
    """Показать файл справки"""
    absence_id = int(callback.data.split(":")[1])
    
    async with async_session_maker() as session:
        from bot.database.models import Absence
        
        result = await session.execute(
            select(Absence)
            .options(selectinload(Absence.student))
            .where(Absence.id == absence_id)
        )
        absence = result.scalar_one_or_none()
        
        if not absence or not absence.medical_cert_file_id:
            await callback.answer("Файл не найден", show_alert=True)
            return
        
        student_name = absence.student.full_name if absence.student else "Неизвестно"
        
        # Отправляем файл
        try:
            # Проверяем тип файла по file_id (фото обычно начинаются с AgAC)
            if absence.medical_cert_file_id.startswith("AgAC") or len(absence.medical_cert_file_id) > 100:
                # Это фото
                await callback.bot.send_photo(
                    chat_id=callback.from_user.id,
                    photo=absence.medical_cert_file_id,
                    caption=f"Справка: {student_name}"
                )
            else:
                # Это документ
                await callback.bot.send_document(
                    chat_id=callback.from_user.id,
                    document=absence.medical_cert_file_id,
                    caption=f"Справка: {student_name}"
                )
            await callback.answer()
        except Exception as e:
            await callback.answer(f"Ошибка загрузки файла", show_alert=True)


@router.message(lambda m: m.text and "📊" in m.text and ("Сводка" in m.text or "Қорытынды" in m.text))
async def summary_handler(message: types.Message, i18n: Dict[str, Any]):
    """Показать сводку по колледжу"""
    async with async_session_maker() as session:
        summary = await AdminSummaryService.get_college_summary(session)
        
        text = i18n.get("admin.summary.title", "📊 Сводка по колледжу") + "\n\n"
        
        text += i18n.get("admin.summary.total_groups", "Всего групп: {count}").format(
            count=summary.get('total_groups', 0)
        ) + "\n"
        
        text += i18n.get("admin.summary.total_students", "Всего студентов: {count}").format(
            count=summary.get('total_students', 0)
        ) + "\n\n"
        
        attendance_percentage = summary.get('overall_attendance_percentage', 0)
        text += i18n.get("admin.summary.overall_attendance", "Общая посещаемость: {percentage}%").format(
            percentage=f"{attendance_percentage:.1f}"
        ) + "\n"
        
        text += i18n.get("admin.summary.replacements", "Количество замен: {count}").format(
            count=summary.get('total_replacements', 0)
        ) + "\n\n"
        
        # Проблемные группы
        problem_groups = summary.get('problem_groups', [])
        if problem_groups:
            text += i18n.get("admin.summary.problem_groups", "Проблемные группы:") + "\n"
            for pg in problem_groups[:10]:  # Ограничиваем 10
                text += i18n.get("admin.summary.group_problem", "{name}: {problem}").format(
                    name=pg['name'],
                    problem=pg['problem']
                ) + "\n"
        else:
            text += i18n.get("admin.summary.no_problems", "Проблемных групп не выявлено")
        
        await message.answer(text, reply_markup=back_keyboard(i18n))


# Обработчик "Назад" перенесён в bot/handlers/common/navigation.py

