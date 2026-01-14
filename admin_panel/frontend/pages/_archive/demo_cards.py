"""
Демо-страница с современными карточками
Показывает все возможности новой UI системы
"""
import streamlit as st
from admin_panel.frontend.components.icons import icon
from admin_panel.frontend.components.cards import (
    stat_card,
    metric_card,
    card,
    list_card,
    progress_card,
    badge,
    grid,
    info_card,
    empty_state,
    loading_card
)


def show_demo_page():
    """Демонстрация современного UI"""
    
    # Заголовок страницы
    st.markdown(f"<h1>{icon('bar-chart', size=32)} Демо: Современный UI</h1>", unsafe_allow_html=True)
    st.markdown('<p style="color: var(--text-secondary); font-size: 16px; margin-bottom: 32px;">Примеры карточек, анимаций и современного дизайна</p>', unsafe_allow_html=True)
    
    # ========== STAT CARDS ==========
    st.markdown(f"<h2>{icon('chart-line', size=28)} Stat Cards</h2>", unsafe_allow_html=True)
    st.markdown('<p style="color: var(--text-secondary); margin-bottom: 24px;">Карточки со статистикой с анимацией появления</p>', unsafe_allow_html=True)
    
    # Создаём stat cards
    stat_cards = [
        stat_card(
            label="Всего студентов",
            value="1,234",
            icon_name="graduation-cap",
            change="+12%",
            change_positive=True,
            delay=0
        ),
        stat_card(
            label="Активных преподавателей",
            value="87",
            icon_name="user",
            change="+5",
            change_positive=True,
            delay=100
        ),
        stat_card(
            label="Уроков сегодня",
            value="156",
            icon_name="calendar",
            change="-3%",
            change_positive=False,
            delay=200
        ),
        stat_card(
            label="Посещаемость",
            value="94.5%",
            icon_name="check-circle",
            change="+2.3%",
            change_positive=True,
            delay=300
        ),
    ]
    
    st.markdown(grid(stat_cards, columns=4), unsafe_allow_html=True)
    
    st.markdown('<div style="height: 48px;"></div>', unsafe_allow_html=True)
    
    # ========== METRIC CARDS ==========
    st.markdown(f"<h2>{icon('bar-chart', size=28)} Metric Cards</h2>", unsafe_allow_html=True)
    st.markdown('<p style="color: var(--text-secondary); margin-bottom: 24px;">Компактные карточки метрик</p>', unsafe_allow_html=True)
    
    metric_cards = [
        metric_card(
            label="Новые студенты",
            value="45",
            icon_name="user-check",
            delta="За эту неделю"
        ),
        metric_card(
            label="Замены",
            value="12",
            icon_name="repeat",
            delta="Сегодня"
        ),
        metric_card(
            label="Отчёты",
            value="8",
            icon_name="file-text",
            delta="Готовы к экспорту"
        ),
    ]
    
    st.markdown(grid(metric_cards, columns=3), unsafe_allow_html=True)
    
    st.markdown('<div style="height: 48px;"></div>', unsafe_allow_html=True)
    
    # ========== REGULAR CARDS ==========
    st.markdown(f"<h2>{icon('folder', size=28)} Regular Cards</h2>", unsafe_allow_html=True)
    st.markdown('<p style="color: var(--text-secondary); margin-bottom: 24px;">Обычные карточки с контентом</p>', unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        card_content = """
        <p style="margin: 0; color: var(--text-secondary);">
            Это пример обычной карточки с текстовым контентом. 
            Карточка имеет тень, скругленные углы и hover эффект.
        </p>
        """
        st.markdown(
            card(
                title="Обычная карточка",
                content=card_content,
                subtitle="С подзаголовком",
                icon_name="info",
                footer=f'{badge("Новое", "primary", "check")} {badge("Важно", "warning", "alert-circle")}'
            ),
            unsafe_allow_html=True
        )
    
    with col2:
        glass_content = """
        <p style="margin: 0; color: var(--text-secondary);">
            Это карточка с glassmorphism эффектом. 
            Полупрозрачный фон с размытием создаёт современный вид.
        </p>
        """
        st.markdown(
            card(
                title="Glassmorphism Card",
                content=glass_content,
                subtitle="С эффектом стекла",
                icon_name="check-circle",
                glass=True,
                footer=f'{badge("Premium", "success", "check-circle")}'
            ),
            unsafe_allow_html=True
        )
    
    st.markdown('<div style="height: 48px;"></div>', unsafe_allow_html=True)
    
    # ========== LIST CARDS ==========
    st.markdown(f"<h2>{icon('file-text', size=28)} List Cards</h2>", unsafe_allow_html=True)
    st.markdown('<p style="color: var(--text-secondary); margin-bottom: 24px;">Карточки со списками</p>', unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        recent_activities = [
            {
                "icon": "user-check",
                "title": "Новый студент зарегистрирован",
                "subtitle": "5 минут назад"
            },
            {
                "icon": "calendar",
                "title": "Урок начался",
                "subtitle": "10 минут назад"
            },
            {
                "icon": "repeat",
                "title": "Создана замена",
                "subtitle": "1 час назад"
            },
            {
                "icon": "download",
                "title": "Отчёт экспортирован",
                "subtitle": "2 часа назад"
            },
        ]
        
        st.markdown(
            list_card(
                title="Последние действия",
                items=recent_activities,
                icon_name="clock"
            ),
            unsafe_allow_html=True
        )
    
    with col2:
        top_groups = [
            {
                "icon": "users",
                "title": "Группа 1302001",
                "subtitle": "Посещаемость: 96%"
            },
            {
                "icon": "users",
                "title": "Группа 1302002",
                "subtitle": "Посещаемость: 94%"
            },
            {
                "icon": "users",
                "title": "Группа 1302003",
                "subtitle": "Посещаемость: 92%"
            },
        ]
        
        st.markdown(
            list_card(
                title="Топ группы",
                items=top_groups,
                icon_name="bar-chart"
            ),
            unsafe_allow_html=True
        )
    
    st.markdown('<div style="height: 48px;"></div>', unsafe_allow_html=True)
    
    # ========== PROGRESS CARDS ==========
    st.markdown(f"<h2>{icon('chart-line', size=28)} Progress Cards</h2>", unsafe_allow_html=True)
    st.markdown('<p style="color: var(--text-secondary); margin-bottom: 24px;">Карточки с прогресс-барами</p>', unsafe_allow_html=True)
    
    progress_cards = [
        progress_card(
            title="Заполнение расписания",
            progress=75,
            label="75% завершено",
            icon_name="calendar"
        ),
        progress_card(
            title="Импорт студентов",
            progress=100,
            label="Завершено",
            icon_name="graduation-cap"
        ),
        progress_card(
            title="Обработка отчётов",
            progress=45,
            label="45% завершено",
            icon_name="file-text"
        ),
    ]
    
    st.markdown(grid(progress_cards, columns=3), unsafe_allow_html=True)
    
    st.markdown('<div style="height: 48px;"></div>', unsafe_allow_html=True)
    
    # ========== INFO CARDS ==========
    st.markdown(f"<h2>{icon('info', size=28)} Info Cards</h2>", unsafe_allow_html=True)
    st.markdown('<p style="color: var(--text-secondary); margin-bottom: 24px;">Информационные карточки</p>', unsafe_allow_html=True)
    
    st.markdown(
        info_card(
            title="Информация",
            description="Это информационная карточка. Используйте её для важных сообщений.",
            icon_name="info",
            variant="info"
        ),
        unsafe_allow_html=True
    )
    
    st.markdown('<div style="height: 16px;"></div>', unsafe_allow_html=True)
    
    st.markdown(
        info_card(
            title="Успех!",
            description="Операция выполнена успешно. Все данные сохранены.",
            icon_name="check-circle",
            variant="success"
        ),
        unsafe_allow_html=True
    )
    
    st.markdown('<div style="height: 16px;"></div>', unsafe_allow_html=True)
    
    st.markdown(
        info_card(
            title="Внимание",
            description="Требуется ваше внимание. Проверьте настройки системы.",
            icon_name="alert-circle",
            variant="warning"
        ),
        unsafe_allow_html=True
    )
    
    st.markdown('<div style="height: 16px;"></div>', unsafe_allow_html=True)
    
    st.markdown(
        info_card(
            title="Ошибка",
            description="Произошла ошибка при выполнении операции. Попробуйте ещё раз.",
            icon_name="x-circle",
            variant="danger"
        ),
        unsafe_allow_html=True
    )
    
    st.markdown('<div style="height: 48px;"></div>', unsafe_allow_html=True)
    
    # ========== EMPTY STATE ==========
    st.markdown(f"<h2>{icon('folder', size=28)} Empty State</h2>", unsafe_allow_html=True)
    st.markdown('<p style="color: var(--text-secondary); margin-bottom: 24px;">Состояние пустого списка</p>', unsafe_allow_html=True)
    
    st.markdown(
        empty_state(
            title="Нет данных",
            description="Здесь пока ничего нет. Начните с добавления первого элемента.",
            icon_name="folder",
            action_text="Добавить элемент",
            action_icon="plus"
        ),
        unsafe_allow_html=True
    )
    
    st.markdown('<div style="height: 48px;"></div>', unsafe_allow_html=True)
    
    # ========== BADGES ==========
    st.markdown(f"<h2>{icon('check', size=28)} Badges</h2>", unsafe_allow_html=True)
    st.markdown('<p style="color: var(--text-secondary); margin-bottom: 24px;">Различные варианты badges</p>', unsafe_allow_html=True)
    
    badges_html = f"""
    <div style="display: flex; gap: 12px; flex-wrap: wrap;">
        {badge("Primary", "primary", "check")}
        {badge("Success", "success", "check-circle")}
        {badge("Danger", "danger", "x-circle")}
        {badge("Warning", "warning", "alert-circle")}
        {badge("Info", "info", "info")}
    </div>
    """
    
    st.markdown(badges_html, unsafe_allow_html=True)
    
    st.markdown('<div style="height: 48px;"></div>', unsafe_allow_html=True)
    
    # ========== LOADING ==========
    st.markdown(f"<h2>{icon('clock', size=28)} Loading States</h2>", unsafe_allow_html=True)
    st.markdown('<p style="color: var(--text-secondary); margin-bottom: 24px;">Состояния загрузки</p>', unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown(loading_card("Загрузка данных..."), unsafe_allow_html=True)
    
    with col2:
        st.markdown(loading_card("Обработка..."), unsafe_allow_html=True)
    
    with col3:
        st.markdown(loading_card("Сохранение..."), unsafe_allow_html=True)


# Для тестирования
if __name__ == "__main__":
    show_demo_page()
