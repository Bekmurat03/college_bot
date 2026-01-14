"""
Страница архива семестров
"""
import streamlit as st
from datetime import date, timedelta
from admin_panel.frontend.utils.api import (
    close_semester,
    get_semesters_list,
    get_semester_report
)
from admin_panel.frontend.components.icons import icon


def show_archive_page():
    """Отобразить страницу архива"""
    st.markdown(f"<h1>{icon('archive', size=32)} Архив семестров</h1>", unsafe_allow_html=True)
    
    # Табы
    tab1, tab2 = st.tabs([
        "📋 Список семестров",
        "🔒 Закрыть семестр"
    ])
    
    with tab1:
        show_semesters_list()
    
    with tab2:
        show_close_semester_form()


def show_semesters_list():
    """Показать список семестров"""
    st.markdown(f"<h2>{icon('file-text', size=28)} Архив семестров</h2>", unsafe_allow_html=True)
    
    semesters = get_semesters_list()
    
    if not semesters:
        st.info("Архив пуст. Закройте первый семестр для создания архива.")
        return
    
    st.markdown(f"**Всего семестров:** {len(semesters)}")
    st.markdown("---")
    
    for semester in semesters:
        status_icon = icon('check-circle', size=16) if semester['is_active'] else icon('archive', size=16)
        with st.expander(
            f"{semester['name']} ({semester['start_date']} - {semester['end_date']})",
            expanded=False
        ):
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown(f"<h3>{icon('bar-chart', size=24)} Статистика</h3>", unsafe_allow_html=True)
                st.metric("📚 Уроков", semester['lessons_count'])
                st.metric("✅ Записей посещаемости", semester['attendances_count'])
                st.metric("🔁 Замен", semester['replacements_count'])
            
            with col2:
                st.markdown(f"<h3>{icon('info', size=24)} Информация</h3>", unsafe_allow_html=True)
                st.write(f"**Начало:** {semester['start_date']}")
                st.write(f"**Окончание:** {semester['end_date']}")
                if semester['closed_at']:
                    st.write(f"**Закрыт:** {semester['closed_at']}")
                status_text = "Активный" if semester['is_active'] else "Архивный"
                st.write(f"**Статус:** {status_text}")
            
            # Кнопка для просмотра детального отчёта
            if st.button("📄 Детальный отчёт", key=f"report_{semester['id']}"):
                show_semester_detail_report(semester['id'])


def show_semester_detail_report(semester_id: int):
    """Показать детальный отчёт по семестру"""
    report = get_semester_report(semester_id)
    
    if not report:
        st.error("Не удалось загрузить отчёт")
        return
    
    st.markdown("---")
    st.markdown(f"<h2>{icon('file-text', size=28)} Детальный отчёт: {report['semester']['name']}</h2>", unsafe_allow_html=True)
    
    # Общая статистика
    st.markdown(f"<h3>{icon('bar-chart', size=24)} Общая статистика</h3>", unsafe_allow_html=True)
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("📚 Всего уроков", report['statistics']['total_lessons'])
    
    with col2:
        st.metric("✅ Присутствовали", report['statistics']['present_count'])
    
    with col3:
        st.metric("❌ Отсутствовали", report['statistics']['absent_count'])
    
    with col4:
        st.metric("📊 Посещаемость", f"{report['statistics']['attendance_rate']}%")
    
    # Предметы
    if report['subjects']:
        st.markdown(f"<h3>{icon('book-open', size=24)} Уроки по предметам</h3>", unsafe_allow_html=True)
        
        import pandas as pd
        subjects_df = pd.DataFrame([
            {"Предмет": subject, "Количество уроков": count}
            for subject, count in report['subjects'].items()
        ])
        subjects_df = subjects_df.sort_values("Количество уроков", ascending=False)
        
        st.dataframe(subjects_df, use_container_width=True, hide_index=True)


def show_close_semester_form():
    """Форма закрытия семестра"""
    st.markdown(f"<h2>{icon('x-circle', size=28)} Закрыть текущий семестр</h2>", unsafe_allow_html=True)
    
    st.warning("""
    **ВНИМАНИЕ!** Закрытие семестра - необратимая операция.
    
    При закрытии семестра:
    - Все уроки, посещаемость и замены будут перенесены в архив
    - Рабочие таблицы будут очищены
    - Система будет готова к новому семестру
    
    **Убедитесь, что:**
    - Все данные за семестр внесены
    - Созданы необходимые отчёты
    - Сделана резервная копия базы данных
    """)
    
    st.markdown("---")
    
    # Форма
    with st.form("close_semester_form"):
        st.markdown(f"<h3>{icon('edit', size=24)} Параметры семестра</h3>", unsafe_allow_html=True)
        
        semester_name = st.text_input(
            "Название семестра",
            placeholder="Например: Осень 2025, Весна 2026",
            help="Введите название закрываемого семестра"
        )
        
        col1, col2 = st.columns(2)
        
        with col1:
            # По умолчанию - 6 месяцев назад
            default_start = date.today() - timedelta(days=180)
            start_date = st.date_input(
                "Дата начала семестра",
                value=default_start
            )
        
        with col2:
            end_date = st.date_input(
                "Дата окончания семестра",
                value=date.today()
            )
        
        # Подтверждение
        st.markdown("---")
        confirm = st.checkbox(
            "Я понимаю, что это необратимая операция и подтверждаю закрытие семестра",
            value=False
        )
        
        submitted = st.form_submit_button(
            "🔒 Закрыть семестр",
            type="primary",
            disabled=not confirm
        )
        
        if submitted:
            if not semester_name:
                st.error("Введите название семестра")
            elif start_date >= end_date:
                st.error("Дата начала должна быть раньше даты окончания")
            else:
                with st.spinner("Закрытие семестра... Это может занять несколько минут."):
                    result = close_semester(
                        semester_name,
                        start_date.isoformat(),
                        end_date.isoformat()
                    )
                    
                    if result and result.get("success"):
                        st.success("Семестр успешно закрыт!")
                        
                        st.markdown(f"<h3>{icon('bar-chart', size=24)} Статистика архивации:</h3>", unsafe_allow_html=True)
                        st.write(f"**Семестр:** {result['semester_name']}")
                        st.write(f"**Уроков заархивировано:** {result['lessons_archived']}")
                        st.write(f"**Записей посещаемости:** {result['attendances_archived']}")
                        st.write(f"**Замен:** {result['replacements_archived']}")
                        
                        st.info("Обновите страницу для просмотра архива")
                        
                        # Кнопка для обновления
                        if st.button("🔄 Обновить страницу"):
                            st.rerun()
                    else:
                        error_msg = result.get("error", "Неизвестная ошибка") if result else "Не удалось связаться с сервером"
                        st.error(f"Ошибка при закрытии семестра: {error_msg}")

