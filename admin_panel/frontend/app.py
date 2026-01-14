"""
Главное приложение Streamlit для Web Admin Panel
"""
import streamlit as st
from admin_panel.frontend.pages import users, groups, teachers, students, schedule, archive, reports
from admin_panel.frontend.locales import get_i18n, t
from admin_panel.frontend.components.icons import icon
from admin_panel.frontend.utils.ui import load_css, inject_custom_css

# Инициализация языка в session state
if "language" not in st.session_state:
    st.session_state.language = "ru"

# Настройка страницы
st.set_page_config(
    page_title="Admin Panel - Колледж",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Загружаем стили
load_css()
inject_custom_css()

# Боковое меню
st.sidebar.markdown(f"<h2>{icon('graduation-cap', size=24)} Admin Panel</h2>", unsafe_allow_html=True)
st.sidebar.markdown("---")

# Выбор языка
lang_options = ["Русский", "Қазақша"]
lang_index = 0 if st.session_state.language == "ru" else 1

# Используем обычный selectbox без HTML
lang = st.sidebar.selectbox(
    "🌍 Язык / Тіл",
    lang_options,
    index=lang_index,
    key="lang_selector"
)
st.session_state.language = "ru" if lang == "Русский" else "kk"

# Получаем локализацию
i18n = get_i18n(st.session_state.language)

# Навигация - используем обычный текст с emoji
page_options = [
    "👥 Пользователи",
    "📚 Группы", 
    "👨‍🏫 Преподаватели",
    "👨‍🎓 Студенты",
    "📅 Расписание",
    "📊 Отчёты",
    "📦 Архив",
]

page = st.sidebar.selectbox(
    i18n.get("app.select_section", "Выберите раздел"),
    page_options
)

# Отображение страниц
if page == "👥 Пользователи":
    users.show_users_page()
elif page == "📚 Группы":
    groups.show_groups_page()
elif page == "👨‍🏫 Преподаватели":
    teachers.show_teachers_page()
elif page == "👨‍🎓 Студенты":
    students.show_students_page()
elif page == "📅 Расписание":
    schedule.show_schedule_page()
elif page == "📊 Отчёты":
    reports.show()
elif page == "📦 Архив":
    archive.show_archive_page()

# Футер
st.sidebar.markdown("---")
st.sidebar.markdown(f"**{i18n.get('app.version', 'Версия')}:** 1.0.0")
st.sidebar.markdown(f"**{i18n.get('app.status', 'Статус')}:** {i18n.get('app.in_development', 'В разработке')}")
