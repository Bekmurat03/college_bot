"""
Обработчики для отчётов и аналитики (Администрация и Заместитель)
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from datetime import date, timedelta
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload

from bot.database.session import get_session
from bot.database.models import (
    Lesson, Attendance, Replacement, Student, Group, Teacher, 
    AttendanceStatus, Role
)
from bot.keyboards.admin.reports_kb import get_reports_menu_kb, get_period_kb
from bot.middlewares.role_check import role_required

router = Router()


@router.message(F.text.in_(["📊 Сводка", "📊 Жиынтық"]))
@role_required([Role.ADMIN, Role.DEPUTY])
async def reports_menu(message: Message, lang: str):
    """Главное меню отчётов"""
    if lang == 'kk':
        text = """
📊 <b>Жиынтық және есептер</b>

Колледждің толық ақпаратын көру
"""
    else:
        text = """
📊 <b>Сводка и отчёты</b>

Полная информация о работе колледжа
"""
    
    await message.answer(
        text,
        reply_markup=get_reports_menu_kb(lang),
        parse_mode='HTML'
    )


@router.callback_query(F.data == "report_today")
@role_required([Role.ADMIN, Role.DEPUTY])
async def show_today_report(callback: CallbackQuery, lang: str):
    """Отчёт за сегодня"""
    await callback.answer()
    
    session_gen = get_session()
    session = await anext(session_gen)
    
    try:
        today = date.today()
        
        # Получаем все уроки на сегодня
        result = await session.execute(
            select(Lesson)
            .where(Lesson.date == today)
            .options(
                selectinload(Lesson.group).selectinload(Group.students),
                selectinload(Lesson.attendance_records)
            )
        )
        lessons = result.scalars().all()
        
        total_lessons = len(lessons)
        
        # Подсчёт посещаемости
        total_students = 0
        present_students = 0
        absent_students = 0
        late_students = 0
        
        for lesson in lessons:
            group_size = len(lesson.group.students) if lesson.group.students else 0
            total_students += group_size
            
            for record in lesson.attendance_records:
                if record.status == AttendanceStatus.PRESENT:
                    present_students += 1
                elif record.status == AttendanceStatus.ABSENT:
                    absent_students += 1
                elif record.status == AttendanceStatus.LATE:
                    late_students += 1
        
        # Количество замен
        result = await session.execute(
            select(func.count(Replacement.id))
            .join(Lesson)
            .where(Lesson.date == today)
        )
        replacements_count = result.scalar() or 0
        
        # Процент посещаемости
        attendance_rate = round((present_students / total_students * 100), 2) if total_students > 0 else 0
        
        if lang == 'kk':
            text = f"""
📊 <b>Бүгінгі есеп</b>
📅 {today.strftime('%d.%m.%Y')}

📚 <b>Сабақтар:</b> {total_lessons}

👥 <b>Студенттер:</b>
✅ Қатысты: {present_students}
❌ Жоқ: {absent_students}
⏰ Кешікті: {late_students}
📊 Қатысу: {attendance_rate}%

🔁 <b>Ауыстырулар:</b> {replacements_count}
"""
        else:
            text = f"""
📊 <b>Отчёт за сегодня</b>
📅 {today.strftime('%d.%m.%Y')}

📚 <b>Уроков:</b> {total_lessons}

👥 <b>Студенты:</b>
✅ Присутствуют: {present_students}
❌ Отсутствуют: {absent_students}
⏰ Опоздали: {late_students}
📊 Посещаемость: {attendance_rate}%

🔁 <b>Замен:</b> {replacements_count}
"""
    finally:
        await session.close()
        try:
            await anext(session_gen)
        except StopAsyncIteration:
            pass
    
    await callback.message.edit_text(
        text,
        reply_markup=get_reports_menu_kb(lang),
        parse_mode='HTML'
    )


@router.callback_query(F.data == "report_groups")
@role_required([Role.ADMIN, Role.DEPUTY])
async def show_groups_report(callback: CallbackQuery, lang: str):
    """Отчёт по группам"""
    await callback.answer()
    
    if lang == 'kk':
        text = "📅 <b>Кезеңді таңдаңыз:</b>"
    else:
        text = "📅 <b>Выберите период:</b>"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_period_kb(lang, "groups"),
        parse_mode='HTML'
    )


@router.callback_query(F.data.startswith("report_groups_"))
async def show_groups_report_period(callback: CallbackQuery, lang: str):
    """Отчёт по группам за период"""
    await callback.answer("⏳ Формирую отчёт...")
    
    period = callback.data.split("_")[2]
    
    # Определяем период
    end_date = date.today()
    if period == "week":
        start_date = end_date - timedelta(days=7)
    elif period == "month":
        start_date = end_date - timedelta(days=30)
    else:  # all
        start_date = end_date - timedelta(days=365)
    
    session_gen = get_session()
    session = await anext(session_gen)
    
    try:
        # Получаем все группы
        result = await session.execute(
            select(Group).options(selectinload(Group.students))
        )
        groups = result.scalars().all()
        
        if lang == 'kk':
            text = f"📊 <b>Топтар бойынша есеп</b>\n"
            text += f"📅 {start_date.strftime('%d.%m.%Y')} - {end_date.strftime('%d.%m.%Y')}\n\n"
        else:
            text = f"📊 <b>Отчёт по группам</b>\n"
            text += f"📅 {start_date.strftime('%d.%m.%Y')} - {end_date.strftime('%d.%m.%Y')}\n\n"
        
        for group in groups[:10]:  # Показываем первые 10 групп
            # Получаем уроки группы за период
            result = await session.execute(
                select(Lesson)
                .where(
                    and_(
                        Lesson.group_id == group.id,
                        Lesson.date >= start_date,
                        Lesson.date <= end_date
                    )
                )
                .options(selectinload(Lesson.attendance_records))
            )
            lessons = result.scalars().all()
            
            if not lessons:
                continue
            
            # Подсчёт посещаемости
            total_records = 0
            present_count = 0
            
            for lesson in lessons:
                for record in lesson.attendance_records:
                    total_records += 1
                    if record.status == AttendanceStatus.PRESENT:
                        present_count += 1
            
            attendance_rate = round((present_count / total_records * 100), 2) if total_records > 0 else 0
            
            # Эмодзи в зависимости от посещаемости
            if attendance_rate >= 80:
                emoji = "✅"
            elif attendance_rate >= 60:
                emoji = "⚠️"
            else:
                emoji = "❌"
            
            text += f"{emoji} <b>{group.name}</b>: {attendance_rate}%\n"
        
        if lang == 'kk':
            text += "\n💡 80%+ - жақсы, 60-80% - орташа, <60% - нашар"
        else:
            text += "\n💡 80%+ - хорошо, 60-80% - средне, <60% - плохо"
    finally:
        await session.close()
        try:
            await anext(session_gen)
        except StopAsyncIteration:
            pass
    
    await callback.message.edit_text(
        text,
        reply_markup=get_reports_menu_kb(lang),
        parse_mode='HTML'
    )


@router.callback_query(F.data == "report_teachers")
@role_required([Role.ADMIN, Role.DEPUTY])
async def show_teachers_report(callback: CallbackQuery, lang: str):
    """Отчёт по преподавателям"""
    await callback.answer()
    
    if lang == 'kk':
        text = "📅 <b>Кезеңді таңдаңыз:</b>"
    else:
        text = "📅 <b>Выберите период:</b>"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_period_kb(lang, "teachers"),
        parse_mode='HTML'
    )


@router.callback_query(F.data.startswith("report_teachers_"))
async def show_teachers_report_period(callback: CallbackQuery, lang: str):
    """Отчёт по преподавателям за период"""
    await callback.answer("⏳ Формирую отчёт...")
    
    period = callback.data.split("_")[2]
    
    # Определяем период
    end_date = date.today()
    if period == "week":
        start_date = end_date - timedelta(days=7)
    elif period == "month":
        start_date = end_date - timedelta(days=30)
    else:  # all
        start_date = end_date - timedelta(days=365)
    
    session_gen = get_session()
    session = await anext(session_gen)
    
    try:
        # Получаем всех преподавателей
        result = await session.execute(select(Teacher))
        teachers = result.scalars().all()
        
        if lang == 'kk':
            text = f"📊 <b>Мұғалімдер бойынша есеп</b>\n"
            text += f"📅 {start_date.strftime('%d.%m.%Y')} - {end_date.strftime('%d.%m.%Y')}\n\n"
        else:
            text = f"📊 <b>Отчёт по преподавателям</b>\n"
            text += f"📅 {start_date.strftime('%d.%m.%Y')} - {end_date.strftime('%d.%m.%Y')}\n\n"
        
        teacher_stats = []
        
        for teacher in teachers:
            # Уроки преподавателя за период
            result = await session.execute(
                select(Lesson)
                .where(
                    and_(
                        Lesson.teacher_id == teacher.id,
                        Lesson.date >= start_date,
                        Lesson.date <= end_date
                    )
                )
            )
            lessons = result.scalars().all()
            
            if not lessons:
                continue
            
            # Замены (когда его заменяли)
            result = await session.execute(
                select(func.count(Replacement.id))
                .join(Lesson)
                .where(
                    and_(
                        Replacement.original_teacher_id == teacher.id,
                        Lesson.date >= start_date,
                        Lesson.date <= end_date
                    )
                )
            )
            replaced_count = result.scalar() or 0
            
            # Нагрузка (уроков в неделю)
            days_diff = (end_date - start_date).days + 1
            weeks = days_diff / 7
            workload = round(len(lessons) / weeks, 1) if weeks > 0 else 0
            
            teacher_stats.append({
                "name": teacher.full_name,
                "lessons": len(lessons),
                "replaced": replaced_count,
                "workload": workload
            })
        
        # Сортируем по нагрузке
        teacher_stats.sort(key=lambda x: x["workload"], reverse=True)
        
        for stat in teacher_stats[:10]:  # Показываем первых 10
            if lang == 'kk':
                text += f"👨‍🏫 <b>{stat['name']}</b>\n"
                text += f"   📚 Сабақтар: {stat['lessons']} ({stat['workload']} апта/сабақ)\n"
                if stat['replaced'] > 0:
                    text += f"   🔁 Ауыстырулар: {stat['replaced']}\n"
                text += "\n"
            else:
                text += f"👨‍🏫 <b>{stat['name']}</b>\n"
                text += f"   📚 Уроков: {stat['lessons']} ({stat['workload']} урок/нед)\n"
                if stat['replaced'] > 0:
                    text += f"   🔁 Замен: {stat['replaced']}\n"
                text += "\n"
    finally:
        await session.close()
        try:
            await anext(session_gen)
        except StopAsyncIteration:
            pass
    
    await callback.message.edit_text(
        text,
        reply_markup=get_reports_menu_kb(lang),
        parse_mode='HTML'
    )


@router.callback_query(F.data == "report_replacements")
@role_required([Role.ADMIN, Role.DEPUTY])
async def show_replacements_report(callback: CallbackQuery, lang: str):
    """Отчёт по заменам"""
    await callback.answer("⏳ Формирую отчёт...")
    
    session_gen = get_session()
    session = await anext(session_gen)
    
    try:
        # Замены за последние 30 дней
        start_date = date.today() - timedelta(days=30)
        end_date = date.today()
        
        result = await session.execute(
            select(Replacement)
            .join(Lesson)
            .where(
                and_(
                    Lesson.date >= start_date,
                    Lesson.date <= end_date
                )
            )
            .options(
                selectinload(Replacement.original_teacher),
                selectinload(Replacement.replacement_teacher)
            )
        )
        replacements = result.scalars().all()
        
        total_replacements = len(replacements)
        
        # Кого чаще всего заменяют
        replaced_teachers = {}
        for repl in replacements:
            teacher_id = repl.original_teacher_id
            if teacher_id not in replaced_teachers:
                replaced_teachers[teacher_id] = {
                    "name": repl.original_teacher.full_name,
                    "count": 0
                }
            replaced_teachers[teacher_id]["count"] += 1
        
        most_replaced = sorted(
            replaced_teachers.values(),
            key=lambda x: x["count"],
            reverse=True
        )[:5]
        
        if lang == 'kk':
            text = f"📊 <b>Ауыстырулар бойынша есеп</b>\n"
            text += f"📅 Соңғы 30 күн\n\n"
            text += f"🔁 <b>Барлығы ауыстырулар:</b> {total_replacements}\n\n"
            
            if most_replaced:
                text += "❌ <b>Жиі ауыстырылатындар:</b>\n"
                for i, teacher in enumerate(most_replaced, 1):
                    text += f"{i}. {teacher['name']}: {teacher['count']} рет\n"
        else:
            text = f"📊 <b>Отчёт по заменам</b>\n"
            text += f"📅 Последние 30 дней\n\n"
            text += f"🔁 <b>Всего замен:</b> {total_replacements}\n\n"
            
            if most_replaced:
                text += "❌ <b>Чаще всего заменяют:</b>\n"
                for i, teacher in enumerate(most_replaced, 1):
                    text += f"{i}. {teacher['name']}: {teacher['count']} раз\n"
    finally:
        await session.close()
        try:
            await anext(session_gen)
        except StopAsyncIteration:
            pass
    
    await callback.message.edit_text(
        text,
        reply_markup=get_reports_menu_kb(lang),
        parse_mode='HTML'
    )
