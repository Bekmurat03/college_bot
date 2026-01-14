"""
Modern Card Components for SaaS UI
"""
from typing import Optional, Dict, Any, List
from admin_panel.frontend.components.icons import icon


def card(
    title: str,
    content: str,
    subtitle: Optional[str] = None,
    icon_name: Optional[str] = None,
    footer: Optional[str] = None,
    glass: bool = False,
    animate: bool = True
) -> str:
    """
    Создаёт современную карточку
    
    Args:
        title: Заголовок карточки
        content: Содержимое карточки (HTML)
        subtitle: Подзаголовок (опционально)
        icon_name: Название иконки для заголовка
        footer: Футер карточки (HTML)
        glass: Использовать glassmorphism эффект
        animate: Применить анимацию появления
    
    Returns:
        HTML строка с карточкой
    """
    card_class = "card-glass" if glass else "card"
    animation_class = "animate-slide-up" if animate else ""
    
    icon_html = icon(icon_name, size=20) if icon_name else ""
    subtitle_html = f'<p class="card-subtitle">{subtitle}</p>' if subtitle else ""
    footer_html = f'<div class="card-footer">{footer}</div>' if footer else ""
    
    return f"""
    <div class="{card_class} {animation_class}">
        <div class="card-header">
            <div>
                <h3 class="card-title">{icon_html}{title}</h3>
                {subtitle_html}
            </div>
        </div>
        <div class="card-body">
            {content}
        </div>
        {footer_html}
    </div>
    """


def stat_card(
    label: str,
    value: str,
    icon_name: str,
    change: Optional[str] = None,
    change_positive: bool = True,
    animate: bool = True,
    delay: int = 0
) -> str:
    """
    Создаёт карточку со статистикой
    
    Args:
        label: Название метрики
        value: Значение метрики
        icon_name: Название иконки
        change: Изменение (например: "+12%")
        change_positive: Положительное ли изменение
        animate: Применить анимацию
        delay: Задержка анимации (для stagger эффекта)
    
    Returns:
        HTML строка с stat card
    """
    animation_class = f"animate-slide-up" if animate else ""
    animation_style = f"animation-delay: {delay}ms;" if delay > 0 else ""
    
    change_html = ""
    if change:
        change_class = "positive" if change_positive else "negative"
        change_icon = icon("trending-up" if change_positive else "trending-down", size=12)
        change_html = f'<div class="stat-change {change_class}">{change_icon}{change}</div>'
    
    return f"""
    <div class="stat-card {animation_class}" style="{animation_style}">
        <div class="stat-icon">
            {icon(icon_name, size=24, color="white")}
        </div>
        <h2 class="stat-value">{value}</h2>
        <p class="stat-label">{label}</p>
        {change_html}
    </div>
    """


def metric_card(
    label: str,
    value: str,
    icon_name: str,
    delta: Optional[str] = None,
    animate: bool = True
) -> str:
    """
    Создаёт компактную карточку метрики
    
    Args:
        label: Название метрики
        value: Значение
        icon_name: Иконка
        delta: Дельта/изменение
        animate: Анимация
    
    Returns:
        HTML строка
    """
    animation_class = "animate-scale-in" if animate else ""
    delta_html = f'<div class="metric-delta">{delta}</div>' if delta else ""
    
    return f"""
    <div class="metric-card {animation_class}">
        <div class="metric-header">
            <span class="metric-label">{label}</span>
            {icon(icon_name, size=16)}
        </div>
        <h3 class="metric-value">{value}</h3>
        {delta_html}
    </div>
    """


def list_card(
    title: str,
    items: List[Dict[str, Any]],
    icon_name: Optional[str] = None,
    animate: bool = True
) -> str:
    """
    Создаёт карточку со списком
    
    Args:
        title: Заголовок списка
        items: Список элементов [{"icon": "...", "title": "...", "subtitle": "..."}]
        icon_name: Иконка заголовка
        animate: Анимация
    
    Returns:
        HTML строка
    """
    animation_class = "animate-slide-up" if animate else ""
    title_icon = icon(icon_name, size=20) if icon_name else ""
    
    items_html = ""
    for item in items:
        item_icon = icon(item.get("icon", "circle"), size=20)
        item_title = item.get("title", "")
        item_subtitle = item.get("subtitle", "")
        
        subtitle_html = f'<p class="list-item-subtitle">{item_subtitle}</p>' if item_subtitle else ""
        
        items_html += f"""
        <div class="list-item">
            <div class="list-item-content">
                <div class="list-item-icon">{item_icon}</div>
                <div class="list-item-text">
                    <h4 class="list-item-title">{item_title}</h4>
                    {subtitle_html}
                </div>
            </div>
        </div>
        """
    
    return f"""
    <div class="list-card {animation_class}">
        <div class="card-header">
            <h3 class="card-title">{title_icon}{title}</h3>
        </div>
        {items_html}
    </div>
    """


def progress_card(
    title: str,
    progress: int,
    label: str,
    icon_name: str,
    animate: bool = True
) -> str:
    """
    Создаёт карточку с прогресс-баром
    
    Args:
        title: Заголовок
        progress: Прогресс (0-100)
        label: Текст под прогресс-баром
        icon_name: Иконка
        animate: Анимация
    
    Returns:
        HTML строка
    """
    animation_class = "animate-slide-up" if animate else ""
    
    return f"""
    <div class="card {animation_class}">
        <div class="card-header">
            <h3 class="card-title">{icon(icon_name, size=20)}{title}</h3>
        </div>
        <div class="card-body">
            <div class="progress-bar">
                <div class="progress-fill" style="width: {progress}%"></div>
            </div>
            <p class="stat-label mt-sm">{label}</p>
        </div>
    </div>
    """


def badge(
    text: str,
    variant: str = "primary",
    icon_name: Optional[str] = None
) -> str:
    """
    Создаёт badge
    
    Args:
        text: Текст badge
        variant: Вариант (primary, success, danger, warning, info)
        icon_name: Иконка (опционально)
    
    Returns:
        HTML строка
    """
    badge_icon = icon(icon_name, size=12) if icon_name else ""
    
    return f'<span class="badge badge-{variant}">{badge_icon}{text}</span>'


def grid(
    items: List[str],
    columns: int = 3,
    stagger: bool = True
) -> str:
    """
    Создаёт grid layout с карточками
    
    Args:
        items: Список HTML элементов
        columns: Количество колонок (2, 3, 4)
        stagger: Применить stagger анимацию
    
    Returns:
        HTML строка
    """
    stagger_class = "stagger-children" if stagger else ""
    
    items_html = "\n".join(items)
    
    return f"""
    <div class="grid-{columns} {stagger_class}">
        {items_html}
    </div>
    """


def info_card(
    title: str,
    description: str,
    icon_name: str,
    variant: str = "info",
    animate: bool = True
) -> str:
    """
    Создаёт информационную карточку (alert-style)
    
    Args:
        title: Заголовок
        description: Описание
        icon_name: Иконка
        variant: Вариант (info, success, warning, danger)
        animate: Анимация
    
    Returns:
        HTML строка
    """
    animation_class = "animate-slide-down" if animate else ""
    
    color_map = {
        "info": "#3B82F6",
        "success": "#10B981",
        "warning": "#F59E0B",
        "danger": "#EF4444"
    }
    
    color = color_map.get(variant, "#3B82F6")
    
    return f"""
    <div class="card {animation_class}" style="border-left: 4px solid {color};">
        <div class="card-body">
            <div style="display: flex; align-items: start; gap: 12px;">
                <div style="flex-shrink: 0;">
                    {icon(icon_name, size=24, color=color)}
                </div>
                <div>
                    <h4 style="margin: 0 0 8px 0; font-size: 16px; font-weight: 600;">{title}</h4>
                    <p style="margin: 0; color: var(--text-secondary); font-size: 14px;">{description}</p>
                </div>
            </div>
        </div>
    </div>
    """


def empty_state(
    title: str,
    description: str,
    icon_name: str,
    action_text: Optional[str] = None,
    action_icon: Optional[str] = None
) -> str:
    """
    Создаёт empty state карточку
    
    Args:
        title: Заголовок
        description: Описание
        icon_name: Иконка
        action_text: Текст кнопки действия
        action_icon: Иконка кнопки
    
    Returns:
        HTML строка
    """
    action_html = ""
    if action_text:
        action_icon_html = icon(action_icon, size=16) if action_icon else ""
        action_html = f"""
        <div class="mt-lg">
            <button class="btn btn-primary">
                {action_icon_html}{action_text}
            </button>
        </div>
        """
    
    return f"""
    <div class="card animate-scale-in" style="text-align: center; padding: 60px 40px;">
        <div style="opacity: 0.5; margin-bottom: 24px;">
            {icon(icon_name, size=64)}
        </div>
        <h3 style="margin: 0 0 12px 0; font-size: 20px; font-weight: 600;">{title}</h3>
        <p style="margin: 0; color: var(--text-secondary); font-size: 14px; max-width: 400px; margin: 0 auto;">
            {description}
        </p>
        {action_html}
    </div>
    """


def loading_card(
    title: str = "Загрузка...",
    icon_name: str = "loader"
) -> str:
    """
    Создаёт карточку загрузки
    
    Args:
        title: Текст загрузки
        icon_name: Иконка
    
    Returns:
        HTML строка
    """
    return f"""
    <div class="card animate-pulse" style="text-align: center; padding: 40px;">
        <div class="loading-spinner" style="margin: 0 auto 16px;"></div>
        <p style="margin: 0; color: var(--text-secondary);">{title}</p>
    </div>
    """


# Экспорт всех функций
__all__ = [
    'card',
    'stat_card',
    'metric_card',
    'list_card',
    'progress_card',
    'badge',
    'grid',
    'info_card',
    'empty_state',
    'loading_card'
]
