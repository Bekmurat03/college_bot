"""
Страница управления расписанием
"""
import streamlit as st
from admin_panel.frontend.utils import (
    get_schedule,
    import_schedule_bytes,
    clear_schedule,
    download_schedule_template,
    get_all_groups,
    get_all_teachers,
)
from datetime import datetime, date, timedelta


def format_datetime(dt_str: str) -> str:
    """Форматировать дату и время"""
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        return dt.strftime("%d.%m.%Y %H:%M")
    except:
        return str(dt_str)


def format_date(dt_str: str) -> str:
    """Форматировать дату"""
    try:
        if isinstance(dt_str, str):
            dt = datetime.fromisoformat(dt_str.split("T")[0])
            return dt.strftime("%d.%m.%Y")
        return str(dt_str)
    except:
        return str(dt_str)


def format_time(time_str: str) -> str:
    """Форматировать время"""
    try:
        if isinstance(time_str, str):
            # Убираем секунды если есть
            parts = time_str.split(":")
            return f"{parts[0]}:{parts[1]}"
        return str(time_str)
    except:
        return str(time_str)


def show_schedule_page():
    """Отобразить страницу расписания"""
    st.title("📅 Управление расписанием")

    # Табы
    tab1, tab2, tab3 = st.tabs(["Расписание", "Импорт из Excel", "Очистить расписание"])

    # ========== ВКЛАДКА 1: РАСПИСАНИЕ ==========
    with tab1:
        st.header("Расписание занятий")
        
        # Загружаем группы и преподавателей для фильтров
        groups_data = get_all_groups()
        groups_dict = {}
        if isinstance(groups_data, list) and groups_data:
            groups_dict = {g.get("id"): g.get("name") for g in groups_data if g.get("id") and g.get("name")}
        
        teachers_data = get_all_teachers()
        teachers_dict = {}
        if isinstance(teachers_data, list) and teachers_data:
            teachers_dict = {t.get("id"): t.get("full_name") for t in teachers_data if t.get("id") and t.get("full_name")}
        
        # Фильтры
        st.subheader("🔍 Фильтры")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            date_from = st.date_input(
                "Дата от",
                value=date.today(),
                key="filter_date_from"
            )
        
        with col2:
            date_to = st.date_input(
                "Дата до",
                value=date.today() + timedelta(days=7),
                key="filter_date_to"
            )
        
        with col3:
            group_options = ["Все"] + [f"{name} (ID: {gid})" for gid, name in groups_dict.items()]
            filter_group = st.selectbox(
                "Группа",
                group_options,
                key="filter_group"
            )
            selected_group_id = None
            if filter_group != "Все":
                try:
                    selected_group_id = int(filter_group.split("ID: ")[1].rstrip(")"))
                except:
                    pass
        
        with col4:
            teacher_options = ["Все"] + [f"{name} (ID: {tid})" for tid, name in teachers_dict.items()]
            filter_teacher = st.selectbox(
                "Преподаватель",
                teacher_options,
                key="filter_teacher"
            )
            selected_teacher_id = None
            if filter_teacher != "Все":
                try:
                    selected_teacher_id = int(filter_teacher.split("ID: ")[1].rstrip(")"))
                except:
                    pass
        
        # Кнопка применить фильтры
        if st.button("🔄 Применить фильтры", type="primary"):
            st.session_state["schedule_filters_applied"] = True
        
        # Автоматически применяем фильтры при первом открытии
        if "schedule_filters_applied" not in st.session_state:
            st.session_state["schedule_filters_applied"] = True
        
        # Загружаем расписание
        if st.session_state.get("schedule_filters_applied", False):
            schedule_data = get_schedule(
                date_from=date_from.isoformat() if date_from else None,
                date_to=date_to.isoformat() if date_to else None,
                group_id=selected_group_id,
                teacher_id=selected_teacher_id
            )
            
            if isinstance(schedule_data, dict) and "error" in schedule_data:
                st.error(f"Ошибка загрузки: {schedule_data['error']}")
                st.info("💡 Проверьте, что Backend API запущен на http://localhost:8000")
            elif not schedule_data or (isinstance(schedule_data, list) and len(schedule_data) == 0):
                st.warning("⚠️ Занятия не найдены")
                st.info("💡 Перейдите на вкладку **'Импорт из Excel'** для загрузки расписания")
            else:
                # Группируем по датам
                lessons_by_date = {}
                for lesson in schedule_data:
                    lesson_date = lesson.get("date")
                    if lesson_date not in lessons_by_date:
                        lessons_by_date[lesson_date] = []
                    lessons_by_date[lesson_date].append(lesson)
                
                sorted_dates = sorted(lessons_by_date.keys())
                st.subheader(f"Найдено занятий: {len(schedule_data)}")
                
                # Отображаем по датам
                for lesson_date in sorted_dates:
                    with st.expander(f"📅 {format_date(lesson_date)} ({len(lessons_by_date[lesson_date])} занятий)", expanded=True):
                        lessons = sorted(lessons_by_date[lesson_date], key=lambda x: x.get("start_time", ""))
                        
                        for lesson in lessons:
                            col1, col2, col3, col4 = st.columns([2, 2, 2, 1])
                            
                            with col1:
                                start_time = format_time(lesson.get("start_time", ""))
                                end_time = format_time(lesson.get("end_time", ""))
                                st.write(f"⏰ **{start_time} - {end_time}**")
                                st.write(f"📚 **{lesson.get('subject')}**")
                            
                            with col2:
                                group_name = lesson.get("group_name", f"ID: {lesson.get('group_id')}")
                                st.write(f"👥 **Группа:** {group_name}")
                                room = lesson.get("room")
                                if room:
                                    st.write(f"🚪 **Кабинет:** {room}")
                            
                            with col3:
                                teacher_name = lesson.get("teacher_name", f"ID: {lesson.get('teacher_id')}")
                                st.write(f"👨‍🏫 **Преподаватель:** {teacher_name}")
                            
                            with col4:
                                st.write(f"**ID:** {lesson.get('id')}")
                            
                            st.divider()
        else:
            st.info("👆 Выберите фильтры и нажмите 'Применить фильтры' для просмотра расписания")

    # ========== ВКЛАДКА 2: ИМПОРТ ==========
    with tab2:
        st.header("Импорт расписания из Excel/CSV")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📥 Загрузить файл")
            
            clear_existing = st.checkbox(
                "Удалить существующие занятия для импортируемых дат",
                value=False,
                help="Если включено, все занятия на даты из файла будут удалены перед импортом"
            )
            
            uploaded_file = st.file_uploader(
                "Выберите файл Excel или CSV",
                type=["xlsx", "xls", "csv"],
                help="Формат: Дата | Время начала | Время конца | Группа | Предмет | Преподаватель | Кабинет"
            )
            
            if uploaded_file is not None:
                if st.button("📤 Импортировать", type="primary"):
                    with st.spinner("Обработка файла..."):
                        file_content = uploaded_file.read()
                        result = import_schedule_bytes(file_content, uploaded_file.name, clear_existing)
                        
                        if isinstance(result, dict) and "error" in result:
                            st.error(f"Ошибка импорта: {result['error']}")
                        else:
                            processed = result.get("processed", 0)
                            imported = result.get("imported", 0)
                            errors = result.get("errors", [])
                            
                            st.success(f"✅ Импорт завершён!")
                            st.info(f"Обработано строк: {processed}\nДобавлено: {imported}")
                            
                            if errors:
                                st.warning(f"⚠️ Найдено ошибок: {len(errors)}")
                                with st.expander("Показать ошибки"):
                                    for error in errors[:30]:
                                        row = error.get("row", "?")
                                        error_msg = error.get("error", "Неизвестная ошибка")
                                        st.write(f"**Строка {row}:** {error_msg}")
                                    if len(errors) > 30:
                                        st.write(f"... и ещё {len(errors) - 30} ошибок")
                            
                            st.session_state["schedule_filters_applied"] = False
        
        with col2:
            st.subheader("📄 Скачать шаблон")
            st.write("Скачайте шаблон Excel для импорта расписания")
            
            template_bytes = download_schedule_template()
            if template_bytes:
                st.download_button(
                    label="💾 Сохранить шаблон",
                    data=template_bytes,
                    file_name="schedule_template.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    type="primary"
                )
            else:
                st.error("Не удалось загрузить шаблон")
            
            st.markdown("---")
            st.markdown("**Формат файла:**")
            st.markdown("""
            - **Дата** - YYYY-MM-DD или DD.MM.YYYY
            - **Время начала** - HH:MM (09:00)
            - **Время конца** - HH:MM (10:30)
            - **Группа** - название или код
            - **Предмет** - название предмета
            - **Преподаватель** - ФИО
            - **Кабинет** - номер (опционально)
            """)

    # ========== ВКЛАДКА 3: ОЧИСТКА ==========
    with tab3:
        st.header("🗑️ Очистить расписание")
        
        st.warning("⚠️ **Внимание!** Эта операция удалит занятия из базы данных. Действие необратимо.")
        
        col1, col2 = st.columns(2)
        
        with col1:
            clear_date_from = st.date_input(
                "Дата от",
                value=None,
                key="clear_date_from"
            )
        
        with col2:
            clear_date_to = st.date_input(
                "Дата до",
                value=None,
                key="clear_date_to"
            )
        
        st.markdown("---")
        
        if not clear_date_from and not clear_date_to:
            st.error("❌ Укажите хотя бы одну дату для безопасности")
        else:
            if clear_date_from and clear_date_to:
                st.info(f"📅 Будут удалены занятия с **{clear_date_from.strftime('%d.%m.%Y')}** по **{clear_date_to.strftime('%d.%m.%Y')}**")
            elif clear_date_from:
                st.info(f"📅 Будут удалены занятия с **{clear_date_from.strftime('%d.%m.%Y')}** и позже")
            elif clear_date_to:
                st.info(f"📅 Будут удалены занятия до **{clear_date_to.strftime('%d.%m.%Y')}**")
            
            confirm = st.checkbox("Я понимаю, что это действие необратимо")
            
            if confirm:
                if st.button("🗑️ Удалить расписание", type="primary"):
                    with st.spinner("Удаление..."):
                        result = clear_schedule(
                            date_from=clear_date_from.isoformat() if clear_date_from else None,
                            date_to=clear_date_to.isoformat() if clear_date_to else None
                        )
                        
                        if isinstance(result, dict) and "error" in result:
                            st.error(f"Ошибка: {result['error']}")
                        else:
                            message = result.get("message", "Расписание очищено")
                            st.success(f"✅ {message}")
                            st.session_state["schedule_filters_applied"] = False
                            st.rerun()
