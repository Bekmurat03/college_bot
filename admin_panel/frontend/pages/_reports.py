"""
Страница отчётов и аналитики
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import date, timedelta
from admin_panel.frontend.utils.api import (
    get_today_report,
    get_groups_report,
    get_teachers_report,
    get_replacements_report
)
from admin_panel.frontend.components.icons import icon


def show():
    """Отображение страницы отчётов"""
    st.markdown(f"<h1>{icon('bar-chart', size=32)} Отчёты и аналитика</h1>", unsafe_allow_html=True)
    
    # Кнопка экспорта нагрузки (в верхней части страницы)
    st.markdown("---")
    st.markdown(f"<h3>{icon('download', size=24)} Экспорт отчётов</h3>", unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown(f"<h4>{icon('user', size=20)} Нагрузка преподавателей</h4>", unsafe_allow_html=True)
        
        col1_1, col1_2 = st.columns(2)
        with col1_1:
            workload_start_date = st.date_input(
                "Период с",
                value=date.today() - timedelta(days=30),
                key="workload_start"
            )
        with col1_2:
            workload_end_date = st.date_input(
                "Период по",
                value=date.today(),
                key="workload_end"
            )
        
        if st.button("📥 Скачать нагрузку (Excel)", type="primary", key="btn_workload"):
            from admin_panel.frontend.utils.api import download_workload_export
            
            with st.spinner("Формирование отчёта..."):
                excel_data = download_workload_export(
                    workload_start_date.isoformat(),
                    workload_end_date.isoformat()
                )
                
                if excel_data:
                    filename = f"workload_{workload_start_date.strftime('%Y_%m_%d')}_{workload_end_date.strftime('%Y_%m_%d')}.xlsx"
                    
                    st.download_button(
                        label="💾 Сохранить файл",
                        data=excel_data,
                        file_name=filename,
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        key="download_workload"
                    )
                    st.success("Отчёт сформирован успешно!")
                else:
                    st.error("Не удалось сформировать отчёт")
    
    with col2:
        st.markdown(f"<h4>{icon('graduation-cap', size=20)} Посещаемость студентов</h4>", unsafe_allow_html=True)
        
        col2_1, col2_2 = st.columns(2)
        with col2_1:
            attendance_start_date = st.date_input(
                "Период с",
                value=date.today() - timedelta(days=30),
                key="attendance_start"
            )
        with col2_2:
            attendance_end_date = st.date_input(
                "Период по",
                value=date.today(),
                key="attendance_end"
            )
        
        if st.button("📥 Скачать посещаемость (Excel)", type="primary", key="btn_attendance"):
            from admin_panel.frontend.utils.api import download_attendance_export
            
            with st.spinner("Формирование отчёта..."):
                excel_data = download_attendance_export(
                    attendance_start_date.isoformat(),
                    attendance_end_date.isoformat()
                )
                
                if excel_data:
                    filename = f"attendance_{attendance_start_date.strftime('%Y_%m_%d')}_{attendance_end_date.strftime('%Y_%m_%d')}.xlsx"
                    
                    st.download_button(
                        label="💾 Сохранить файл",
                        data=excel_data,
                        file_name=filename,
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        key="download_attendance"
                    )
                    st.success("Отчёт сформирован успешно!")
                else:
                    st.error("Не удалось сформировать отчёт")
    
    st.markdown("---")
    
    # Табы
    tab1, tab2, tab3, tab4 = st.tabs([
        "📅 Сегодня",
        "👥 По группам",
        "👨‍🏫 По преподавателям",
        "🔁 Замены"
    ])
    
    with tab1:
        show_today_report()
    
    with tab2:
        show_groups_report()
    
    with tab3:
        show_teachers_report()
    
    with tab4:
        show_replacements_report()


def show_today_report():
    """Отчёт за сегодня"""
    st.markdown(f"<h2>{icon('calendar-days', size=28)} Отчёт за сегодня</h2>", unsafe_allow_html=True)
    
    report = get_today_report()
    
    if not report or 'total_lessons' not in report:
        st.error("Не удалось загрузить отчёт")
        return
    
    # Импортируем компоненты карточек
    from admin_panel.frontend.components.cards import stat_card, grid
    
    # Создаём stat cards с анимацией
    cards = [
        stat_card(
            label="Всего уроков",
            value=str(report["total_lessons"]),
            icon_name="book-open",
            change=f"Завершено: {report['completed_lessons']}",
            change_positive=True,
            delay=0
        ),
        stat_card(
            label="Присутствуют",
            value=str(report["present_students"]),
            icon_name="check-circle",
            change=f"из {report['total_students']}",
            change_positive=True,
            delay=100
        ),
        stat_card(
            label="Отсутствуют",
            value=str(report["absent_students"]),
            icon_name="x-circle",
            change=f"Опоздали: {report['late_students']}",
            change_positive=False,
            delay=200
        ),
        stat_card(
            label="Посещаемость",
            value=f"{report['attendance_rate']}%",
            icon_name="bar-chart",
            change=f"Замен: {report['replacements_count']}",
            change_positive=report['attendance_rate'] >= 80,
            delay=300
        ),
    ]
    
    # Рендерим grid с карточками
    st.markdown(grid(cards, columns=4), unsafe_allow_html=True)
    
    # Добавляем отступ
    st.markdown('<div style="height: 32px;"></div>', unsafe_allow_html=True)
    
    # График посещаемости
    st.markdown(f"<h3>{icon('pie-chart', size=24)} Статистика посещаемости</h3>", unsafe_allow_html=True)
    
    attendance_data = pd.DataFrame({
        'Статус': ['Присутствуют', 'Отсутствуют', 'Опоздали'],
        'Количество': [
            report['present_students'],
            report['absent_students'],
            report['late_students']
        ]
    })
    
    fig = px.pie(
        attendance_data,
        values='Количество',
        names='Статус',
        color='Статус',
        color_discrete_map={
            'Присутствуют': '#28a745',
            'Отсутствуют': '#dc3545',
            'Опоздали': '#ffc107'
        }
    )
    
    st.plotly_chart(fig, use_container_width=True)


def show_groups_report():
    """Отчёт по группам"""
    st.markdown(f"<h2>{icon('users', size=28)} Отчёт по группам</h2>", unsafe_allow_html=True)
    
    # Выбор периода
    col1, col2 = st.columns(2)
    
    with col1:
        start_date = st.date_input(
            "Дата начала",
            value=date.today() - timedelta(days=7)
        )
    
    with col2:
        end_date = st.date_input(
            "Дата окончания",
            value=date.today()
        )
    
    if st.button("🔄 Обновить отчёт", key="refresh_groups"):
        st.rerun()
    
    report = get_groups_report(start_date.isoformat(), end_date.isoformat())
    
    if not report:
        st.warning("Нет данных за выбранный период")
        return
    
    # Таблица групп
    st.markdown(f"<h3>{icon('file-text', size=24)} Список групп</h3>", unsafe_allow_html=True)
    
    df = pd.DataFrame(report)
    
    # Форматируем данные для отображения
    display_df = df[[
        'group_name',
        'students_count',
        'total_lessons',
        'attendance_rate',
        'absent_rate'
    ]].copy()
    
    display_df.columns = [
        'Группа',
        'Студентов',
        'Уроков',
        'Посещаемость %',
        'Пропуски %'
    ]
    
    # Цветовая индикация
    def color_attendance(val):
        if val >= 80:
            return 'background-color: #d4edda'
        elif val >= 60:
            return 'background-color: #fff3cd'
        else:
            return 'background-color: #f8d7da'
    
    styled_df = display_df.style.applymap(
        color_attendance,
        subset=['Посещаемость %']
    )
    
    st.dataframe(styled_df, use_container_width=True)
    
    # График посещаемости по группам
    st.markdown(f"<h3>{icon('bar-chart', size=24)} Посещаемость по группам</h3>", unsafe_allow_html=True)
    
    fig = px.bar(
        df,
        x='group_name',
        y='attendance_rate',
        color='attendance_rate',
        color_continuous_scale=['red', 'yellow', 'green'],
        labels={'group_name': 'Группа', 'attendance_rate': 'Посещаемость %'}
    )
    
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, use_container_width=True)
    
    # Проблемные студенты
    st.markdown(f"<h3>{icon('alert-circle', size=24)} Проблемные студенты</h3>", unsafe_allow_html=True)
    
    problem_students = []
    for group in report:
        if group['problem_students']:
            for student in group['problem_students']:
                problem_students.append({
                    'Группа': group['group_name'],
                    'Студент': student['full_name'],
                    'Пропусков': student['absent_count'],
                    'Процент пропусков': f"{student['absent_percent']}%"
                })
    
    if problem_students:
        problem_df = pd.DataFrame(problem_students)
        st.dataframe(problem_df, use_container_width=True)
    else:
        st.success("Проблемных студентов не обнаружено")
    
    # Экспорт в Excel
    if st.button("📥 Экспорт в Excel", key="export_groups"):
        excel_data = df.to_csv(index=False).encode('utf-8-sig')
        st.download_button(
            label="💾 Скачать CSV",
            data=excel_data,
            file_name=f"groups_report_{start_date}_{end_date}.csv",
            mime="text/csv"
        )


def show_teachers_report():
    """Отчёт по преподавателям"""
    st.markdown(f"<h2>{icon('user', size=28)} Отчёт по преподавателям</h2>", unsafe_allow_html=True)
    
    # Выбор периода
    col1, col2 = st.columns(2)
    
    with col1:
        start_date = st.date_input(
            "Дата начала",
            value=date.today() - timedelta(days=7),
            key="teachers_start"
        )
    
    with col2:
        end_date = st.date_input(
            "Дата окончания",
            value=date.today(),
            key="teachers_end"
        )
    
    if st.button("🔄 Обновить отчёт", key="refresh_teachers"):
        st.rerun()
    
    report = get_teachers_report(start_date.isoformat(), end_date.isoformat())
    
    if not report:
        st.warning("Нет данных за выбранный период")
        return
    
    # Таблица преподавателей
    st.markdown(f"<h3>{icon('file-text', size=24)} Список преподавателей</h3>", unsafe_allow_html=True)
    
    df = pd.DataFrame(report)
    
    display_df = df[[
        'teacher_name',
        'total_lessons',
        'completed_lessons',
        'replaced_lessons',
        'replacement_lessons',
        'average_attendance',
        'workload'
    ]].copy()
    
    display_df.columns = [
        'Преподаватель',
        'Всего уроков',
        'Проведено',
        'Его заменяли',
        'Он заменял',
        'Посещаемость %',
        'Нагрузка (урок/нед)'
    ]
    
    st.dataframe(display_df, use_container_width=True)
    
    # График нагрузки
    st.markdown(f"<h3>{icon('bar-chart', size=24)} Нагрузка преподавателей</h3>", unsafe_allow_html=True)
    
    fig = px.bar(
        df.head(15),  # Топ 15
        x='teacher_name',
        y='workload',
        color='workload',
        color_continuous_scale='Blues',
        labels={'teacher_name': 'Преподаватель', 'workload': 'Уроков в неделю'}
    )
    
    fig.update_layout(showlegend=False, xaxis_tickangle=-45)
    st.plotly_chart(fig, use_container_width=True)
    
    # График замен
    st.markdown(f"<h3>{icon('repeat', size=24)} Статистика замен</h3>", unsafe_allow_html=True)
    
    replacements_data = []
    for teacher in report:
        if teacher['replaced_lessons'] > 0 or teacher['replacement_lessons'] > 0:
            replacements_data.append({
                'Преподаватель': teacher['teacher_name'],
                'Его заменяли': teacher['replaced_lessons'],
                'Он заменял': teacher['replacement_lessons']
            })
    
    if replacements_data:
        repl_df = pd.DataFrame(replacements_data)
        
        fig = go.Figure()
        fig.add_trace(go.Bar(
            name='Его заменяли',
            x=repl_df['Преподаватель'],
            y=repl_df['Его заменяли'],
            marker_color='#dc3545'
        ))
        fig.add_trace(go.Bar(
            name='Он заменял',
            x=repl_df['Преподаватель'],
            y=repl_df['Он заменял'],
            marker_color='#28a745'
        ))
        
        fig.update_layout(
            barmode='group',
            xaxis_tickangle=-45,
            xaxis_title='Преподаватель',
            yaxis_title='Количество замен'
        )
        
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Замен за период не было")
    
    # Экспорт в Excel
    if st.button("📥 Экспорт в Excel", key="export_teachers"):
        excel_data = df.to_csv(index=False).encode('utf-8-sig')
        st.download_button(
            label="💾 Скачать CSV",
            data=excel_data,
            file_name=f"teachers_report_{start_date}_{end_date}.csv",
            mime="text/csv"
        )


def show_replacements_report():
    """Отчёт по заменам"""
    st.markdown(f"<h2>{icon('repeat', size=28)} Отчёт по заменам</h2>", unsafe_allow_html=True)
    
    # Выбор периода
    col1, col2 = st.columns(2)
    
    with col1:
        start_date = st.date_input(
            "Дата начала",
            value=date.today() - timedelta(days=30),
            key="replacements_start"
        )
    
    with col2:
        end_date = st.date_input(
            "Дата окончания",
            value=date.today(),
            key="replacements_end"
        )
    
    if st.button("🔄 Обновить отчёт", key="refresh_replacements"):
        st.rerun()
    
    report = get_replacements_report(start_date.isoformat(), end_date.isoformat())
    
    if not report:
        st.error("Не удалось загрузить отчёт")
        return
    
    # Метрики
    st.metric(
        label=f"{icon('repeat', size=18, inline=False)} Всего замен за период",
        value=report["total_replacements"]
    )
    
    # График замен по датам
    if report["replacements_by_date"]:
        st.markdown(f"<h3>{icon('chart-line', size=24)} Замены по датам</h3>", unsafe_allow_html=True)
        
        dates_df = pd.DataFrame([
            {'Дата': date, 'Количество': count}
            for date, count in report["replacements_by_date"].items()
        ])
        
        fig = px.line(
            dates_df,
            x='Дата',
            y='Количество',
            markers=True,
            labels={'Дата': 'Дата', 'Количество': 'Количество замен'}
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    # Топ заменяемых преподавателей
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown(f"<h3>{icon('x-circle', size=24)} Чаще всего заменяют</h3>", unsafe_allow_html=True)
        
        if report["most_replaced_teachers"]:
            replaced_df = pd.DataFrame(report["most_replaced_teachers"])
            replaced_df.columns = ['ID', 'Преподаватель', 'Количество']
            st.dataframe(
                replaced_df[['Преподаватель', 'Количество']],
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("Нет данных")
    
    with col2:
        st.markdown(f"<h3>{icon('check-circle', size=24)} Чаще всего заменяют других</h3>", unsafe_allow_html=True)
        
        if report["most_replacing_teachers"]:
            replacing_df = pd.DataFrame(report["most_replacing_teachers"])
            replacing_df.columns = ['ID', 'Преподаватель', 'Количество']
            st.dataframe(
                replacing_df[['Преподаватель', 'Количество']],
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("Нет данных")
    
    # Список всех замен
    st.markdown(f"<h3>{icon('file-text', size=24)} Список замен</h3>", unsafe_allow_html=True)
    
    if report["replacements_list"]:
        replacements_df = pd.DataFrame(report["replacements_list"])
        
        display_df = replacements_df[[
            'date',
            'time',
            'subject',
            'group',
            'original_teacher',
            'replacement_teacher',
            'reason'
        ]].copy()
        
        display_df.columns = [
            'Дата',
            'Время',
            'Предмет',
            'Группа',
            'Отсутствует',
            'Заменяет',
            'Причина'
        ]
        
        st.dataframe(display_df, use_container_width=True)
        
        # Экспорт в Excel
        if st.button("📥 Экспорт в Excel", key="export_replacements"):
            excel_data = display_df.to_csv(index=False).encode('utf-8-sig')
            st.download_button(
                label="💾 Скачать CSV",
                data=excel_data,
                file_name=f"replacements_report_{start_date}_{end_date}.csv",
                mime="text/csv"
            )
    else:
        st.info("Замен за период не было")
