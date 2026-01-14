"""
UI Utilities для загрузки стилей и настройки интерфейса
"""
import streamlit as st
from pathlib import Path


def load_css():
    """
    Загружает CSS стили в Streamlit приложение
    """
    # Путь к CSS файлам
    assets_path = Path(__file__).parent.parent / "assets"
    
    # Загружаем основные стили
    styles_file = assets_path / "styles.css"
    if styles_file.exists():
        with open(styles_file, 'r', encoding='utf-8') as f:
            st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)
    
    # Загружаем анимации
    animations_file = assets_path / "animations.css"
    if animations_file.exists():
        with open(animations_file, 'r', encoding='utf-8') as f:
            st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)


def inject_custom_css():
    """
    Инжектирует дополнительные кастомные стили для Streamlit
    """
    custom_css = """
    <style>
        /* Скрываем стандартные элементы Streamlit */
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        
        /* Убираем padding у контейнера */
        .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
        }
        
        /* ВАЖНО: Переопределяем цвета для Streamlit dark theme */
        .stApp {
            background-color: #0E1117 !important;
        }
        
        /* Переопределяем цвета текста */
        .stMarkdown, .stMarkdown p, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3, 
        .stMarkdown h4, .stMarkdown h5, .stMarkdown h6 {
            color: #FAFAFA !important;
        }
        
        /* Карточки для тёмной темы */
        .card, .stat-card, .metric-card, .list-card {
            background: #1E1E1E !important;
            border-color: #2D2D2D !important;
            color: #FAFAFA !important;
        }
        
        .card-glass {
            background: rgba(30, 30, 30, 0.7) !important;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.1) !important;
        }
        
        /* Заголовки карточек */
        .card-title, .stat-label, .metric-label, .list-item-title {
            color: #FAFAFA !important;
        }
        
        .card-subtitle, .stat-label, .metric-delta, .list-item-subtitle {
            color: #A0A0A0 !important;
        }
        
        /* Stat card значения */
        .stat-value, .metric-value {
            color: #FFFFFF !important;
        }
        
        /* Borders */
        .card-header, .card-footer, .list-item {
            border-color: #2D2D2D !important;
        }
        
        /* List items hover */
        .list-item:hover {
            background: #252525 !important;
        }
        
        /* Progress bar */
        .progress-bar {
            background: #2D2D2D !important;
        }
        
        /* Badges */
        .badge {
            color: inherit !important;
        }
        
        /* Стилизуем кнопки Streamlit */
        .stButton > button {
            background: var(--primary-color, #4F46E5) !important;
            color: white !important;
            border: none;
            border-radius: 8px;
            padding: 10px 20px;
            font-weight: 600;
            transition: all 0.2s ease;
        }
        
        .stButton > button:hover {
            background: var(--primary-hover, #4338CA) !important;
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(79, 70, 229, 0.3);
        }
        
        /* Стилизуем input поля */
        .stTextInput > div > div > input,
        .stNumberInput > div > div > input,
        .stDateInput > div > div > input,
        .stSelectbox > div > div {
            background-color: #1E1E1E !important;
            color: #FAFAFA !important;
            border-radius: 8px;
            border: 1px solid #2D2D2D !important;
            padding: 10px 12px;
            transition: all 0.2s ease;
        }
        
        .stTextInput > div > div > input:focus,
        .stNumberInput > div > div > input:focus,
        .stDateInput > div > div > input:focus {
            border-color: var(--primary-color, #4F46E5) !important;
            box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.1);
        }
        
        /* Labels */
        .stTextInput > label, .stNumberInput > label, .stDateInput > label,
        .stSelectbox > label {
            color: #FAFAFA !important;
        }
        
        /* Стилизуем tabs */
        .stTabs [data-baseweb="tab-list"] {
            gap: 8px;
            background: #1E1E1E !important;
            padding: 4px;
            border-radius: 12px;
        }
        
        .stTabs [data-baseweb="tab"] {
            border-radius: 8px;
            padding: 8px 16px;
            font-weight: 600;
            transition: all 0.2s ease;
            color: #A0A0A0 !important;
        }
        
        .stTabs [aria-selected="true"] {
            background: #2D2D2D !important;
            color: #FAFAFA !important;
            box-shadow: 0 2px 4px rgba(0, 0, 0, 0.3);
        }
        
        /* Стилизуем metrics */
        [data-testid="stMetricValue"] {
            font-size: 28px;
            font-weight: 700;
            color: #FAFAFA !important;
        }
        
        [data-testid="stMetricLabel"] {
            color: #A0A0A0 !important;
        }
        
        /* Стилизуем dataframe */
        .stDataFrame {
            border-radius: 12px;
            overflow: hidden;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
        }
        
        /* Стилизуем expander */
        .streamlit-expanderHeader {
            border-radius: 8px;
            background: #1E1E1E !important;
            color: #FAFAFA !important;
            font-weight: 600;
            transition: all 0.2s ease;
        }
        
        .streamlit-expanderHeader:hover {
            background: #252525 !important;
        }
        
        /* Стилизуем sidebar */
        [data-testid="stSidebar"] {
            background: #1E1E1E !important;
            border-right: 1px solid #2D2D2D !important;
        }
        
        [data-testid="stSidebar"] .stMarkdown {
            color: #FAFAFA !important;
        }
        
        /* Анимация для элементов */
        .element-container {
            animation: fadeIn 0.3s ease-out;
        }
        
        @keyframes fadeIn {
            from {
                opacity: 0;
                transform: translateY(10px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }
        
        /* Стилизуем spinner */
        .stSpinner > div {
            border-color: var(--primary-color, #4F46E5) transparent transparent transparent !important;
        }
        
        /* Стилизуем success/error/warning/info boxes */
        .stSuccess, .stError, .stWarning, .stInfo {
            border-radius: 12px;
            padding: 16px;
            animation: slideDown 0.3s ease-out;
            color: #FAFAFA !important;
        }
        
        .stSuccess {
            background-color: rgba(16, 185, 129, 0.1) !important;
            border-left: 4px solid #10B981 !important;
        }
        
        .stError {
            background-color: rgba(239, 68, 68, 0.1) !important;
            border-left: 4px solid #EF4444 !important;
        }
        
        .stWarning {
            background-color: rgba(245, 158, 11, 0.1) !important;
            border-left: 4px solid #F59E0B !important;
        }
        
        .stInfo {
            background-color: rgba(59, 130, 246, 0.1) !important;
            border-left: 4px solid #3B82F6 !important;
        }
        
        @keyframes slideDown {
            from {
                opacity: 0;
                transform: translateY(-10px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }
        
        /* Scrollbar для тёмной темы */
        ::-webkit-scrollbar {
            width: 8px;
            height: 8px;
        }
        
        ::-webkit-scrollbar-track {
            background: #1E1E1E;
        }
        
        ::-webkit-scrollbar-thumb {
            background: #2D2D2D;
            border-radius: 4px;
        }
        
        ::-webkit-scrollbar-thumb:hover {
            background: #3D3D3D;
        }
        
        /* Selectbox dropdown */
        [data-baseweb="popover"] {
            background-color: #1E1E1E !important;
        }
        
        [data-baseweb="select"] > div {
            background-color: #1E1E1E !important;
            color: #FAFAFA !important;
        }
        
        /* Иконки SVG */
        svg {
            color: currentColor;
        }
    </style>
    """
    st.markdown(custom_css, unsafe_allow_html=True)


def setup_page_config(
    page_title: str = "Admin Panel",
    page_icon: str = "🎓",
    layout: str = "wide"
):
    """
    Настраивает конфигурацию страницы Streamlit
    
    Args:
        page_title: Заголовок страницы
        page_icon: Иконка страницы
        layout: Макет (wide или centered)
    """
    st.set_page_config(
        page_title=page_title,
        page_icon=page_icon,
        layout=layout,
        initial_sidebar_state="expanded",
    )
    
    # Загружаем стили
    load_css()
    inject_custom_css()


def render_html(html: str):
    """
    Рендерит HTML с поддержкой unsafe_allow_html
    
    Args:
        html: HTML строка для рендера
    """
    st.markdown(html, unsafe_allow_html=True)


def create_spacer(height: int = 20):
    """
    Создаёт вертикальный отступ
    
    Args:
        height: Высота отступа в пикселях
    """
    st.markdown(f'<div style="height: {height}px;"></div>', unsafe_allow_html=True)


def create_divider(margin: int = 20):
    """
    Создаёт горизонтальную линию-разделитель
    
    Args:
        margin: Отступы сверху и снизу в пикселях
    """
    st.markdown(
        f'<div style="margin: {margin}px 0; border-top: 1px solid var(--border-color);"></div>',
        unsafe_allow_html=True
    )
