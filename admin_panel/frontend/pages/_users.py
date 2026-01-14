"""
Страница управления пользователями
"""
import streamlit as st
from admin_panel.frontend.utils import (
    get_all_users,
    get_pending_users,
    assign_role,
    remove_role,
    toggle_user_active,
)
from datetime import datetime


def format_datetime(dt_str: str) -> str:
    """Форматировать дату и время"""
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        return dt.strftime("%d.%m.%Y %H:%M")
    except:
        return dt_str


def show_users_page():
    """Отобразить страницу пользователей"""
    st.title("👥 Управление пользователями")

    # Табы
    tab1, tab2 = st.tabs(["Все пользователи", "Pending заявки"])

    with tab1:
        st.header("Список пользователей")
        
        # Загружаем пользователей
        users_data = get_all_users()
        
        if isinstance(users_data, dict) and "error" in users_data:
            st.error(f"Ошибка загрузки: {users_data['error']}")
            return
        
        if not users_data:
            st.info("Пользователи не найдены")
            return
        
        # Фильтры
        # Собираем все уникальные роли
        all_roles = set()
        for user in users_data:
            for role_obj in user.get("roles", []):
                role_value = role_obj.get("role")
                if role_value:
                    all_roles.add(role_value)
        
        col1, col2 = st.columns(2)
        with col1:
            filter_role = st.selectbox(
                "Фильтр по роли",
                ["Все"] + sorted(list(all_roles)),
                key="filter_role"
            )
        with col2:
            filter_active = st.selectbox(
                "Статус",
                ["Все", "Активные", "Заблокированные"],
                key="filter_active"
            )
        
        # Таблица пользователей
        st.subheader("Пользователи")
        
        for user in users_data:
            # Применяем фильтры
            if filter_role != "Все":
                user_roles = [r.get("role") for r in user.get("roles", [])]
                if filter_role not in user_roles:
                    continue
            
            if filter_active == "Активные" and not user.get("is_active", True):
                continue
            if filter_active == "Заблокированные" and user.get("is_active", True):
                continue
            
            with st.expander(
                f"👤 {user.get('full_name', 'Без имени')} (@{user.get('username', 'нет username')})"
            ):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.write(f"**Telegram ID:** {user.get('telegram_id')}")
                    st.write(f"**Язык:** {user.get('language', 'kk')}")
                    st.write(f"**Активная роль:** {user.get('active_role') or 'Нет'}")
                    st.write(f"**Статус:** {'✅ Активен' if user.get('is_active') else '❌ Заблокирован'}")
                
                with col2:
                    st.write(f"**Роли:**")
                    roles = user.get("roles", [])
                    if roles:
                        for role_obj in roles:
                            role_name = role_obj.get("role", "")
                            st.write(f"- {role_name}")
                    else:
                        st.write("Нет ролей")
                    
                    st.write(f"**Создан:** {format_datetime(user.get('created_at', ''))}")
                
                with col3:
                    # Действия
                    st.write("**Действия:**")
                    
                    # Назначить роль
                    new_role = st.selectbox(
                        "Назначить роль",
                        ["", "teacher", "curator", "deputy", "admin", "system_admin"],
                        key=f"assign_role_{user.get('telegram_id')}"
                    )
                    if new_role and st.button("Назначить", key=f"btn_assign_{user.get('telegram_id')}"):
                        result = assign_role(user.get("telegram_id"), new_role)
                        if isinstance(result, dict) and "error" in result:
                            st.error(f"Ошибка: {result['error']}")
                        else:
                            st.success("Роль назначена!")
                            st.rerun()
                    
                    # Удалить роль
                    if roles:
                        role_to_remove = st.selectbox(
                            "Удалить роль",
                            [""] + [r.get("role") for r in roles],
                            key=f"remove_role_{user.get('telegram_id')}"
                        )
                        if role_to_remove and st.button("Удалить", key=f"btn_remove_{user.get('telegram_id')}"):
                            result = remove_role(user.get("telegram_id"), role_to_remove)
                            if isinstance(result, dict) and "error" in result:
                                st.error(f"Ошибка: {result['error']}")
                            else:
                                st.success("Роль удалена!")
                                st.rerun()
                    
                    # Блокировка/разблокировка
                    action_text = "Разблокировать" if not user.get("is_active") else "Заблокировать"
                    if st.button(action_text, key=f"btn_toggle_{user.get('telegram_id')}"):
                        result = toggle_user_active(user.get("telegram_id"))
                        if isinstance(result, dict) and "error" in result:
                            st.error(f"Ошибка: {result['error']}")
                        else:
                            st.success(f"Пользователь {'разблокирован' if not user.get('is_active') else 'заблокирован'}!")
                            st.rerun()

    with tab2:
        st.header("Pending заявки (без ролей)")
        
        # Загружаем pending пользователей
        pending_data = get_pending_users()
        
        if isinstance(pending_data, dict) and "error" in pending_data:
            st.error(f"Ошибка загрузки: {pending_data['error']}")
            return
        
        if not pending_data:
            st.success("Нет pending заявок")
            return
        
        st.info(f"Найдено {len(pending_data)} заявок")
        
        for user in pending_data:
            with st.expander(
                f"👤 {user.get('full_name', 'Без имени')} (@{user.get('username', 'нет username')})"
            ):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"**Telegram ID:** {user.get('telegram_id')}")
                    st.write(f"**Язык:** {user.get('language', 'kk')}")
                    st.write(f"**Создан:** {format_datetime(user.get('created_at', ''))}")
                
                with col2:
                    st.write("**Назначить роль:**")
                    new_role = st.selectbox(
                        "Роль",
                        ["", "teacher", "curator", "deputy", "admin", "system_admin"],
                        key=f"pending_assign_{user.get('telegram_id')}"
                    )
                    if new_role and st.button("Подтвердить заявку", key=f"btn_pending_{user.get('telegram_id')}"):
                        result = assign_role(user.get("telegram_id"), new_role)
                        if isinstance(result, dict) and "error" in result:
                            st.error(f"Ошибка: {result['error']}")
                        else:
                            st.success("Заявка подтверждена! Роль назначена.")
                            st.rerun()
