"""
Страница управления кодами подключения
"""
import streamlit as st
from admin_panel.frontend.utils import (
    create_connection_code,
    get_connection_codes,
    delete_connection_code,
    cleanup_expired_codes,
)
from datetime import datetime


def format_datetime(dt_str: str) -> str:
    """Форматировать дату и время"""
    try:
        if isinstance(dt_str, str):
            dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        else:
            dt = dt_str
        return dt.strftime("%d.%m.%Y %H:%M")
    except:
        return str(dt_str)


def show_connection_codes_page():
    """Отобразить страницу кодов подключения"""
    st.title("🔑 Управление кодами подключения")
    
    st.info("""
    **Коды подключения** используются для безопасного подключения пользователей к системе.
    
    Каждый код:
    - Одноразовый (удаляется после использования)
    - Имеет срок действия
    - Привязан к определённой роли
    - Может быть связан с конкретной сущностью (преподаватель, куратор и т.д.)
    """)
    
    # Табы
    tab1, tab2, tab3 = st.tabs(["Активные коды", "Создать код", "История"])
    
    with tab1:
        st.header("Активные коды подключения")
        
        # Фильтр по роли
        col1, col2, col3 = st.columns(3)
        with col1:
            filter_role = st.selectbox(
                "Фильтр по роли",
                ["Все", "Преподаватель", "Куратор", "Замдиректора", "Администратор"],
                key="filter_role"
            )
        
        with col2:
            if st.button("🔄 Обновить"):
                st.rerun()
        
        with col3:
            if st.button("🗑️ Очистить истёкшие"):
                result = cleanup_expired_codes()
                if isinstance(result, dict) and "error" not in result:
                    count = result.get("count", 0)
                    st.success(f"Удалено истёкших кодов: {count}")
                    st.rerun()
                else:
                    st.error(f"Ошибка: {result.get('error', 'Неизвестная ошибка')}")
        
        # Преобразуем фильтр
        role_map = {
            "Преподаватель": "teacher",
            "Куратор": "curator",
            "Замдиректора": "deputy",
            "Администратор": "admin"
        }
        role_filter = role_map.get(filter_role)
        
        # Загружаем коды
        codes_data = get_connection_codes(role=role_filter, include_used=False)
        
        if isinstance(codes_data, dict) and "error" in codes_data:
            st.error(f"Ошибка загрузки: {codes_data['error']}")
            return
        
        if not codes_data or len(codes_data) == 0:
            st.info("Нет активных кодов подключения")
            return
        
        # Таблица кодов
        st.subheader(f"Найдено кодов: {len(codes_data)}")
        
        for code in codes_data:
            # Определяем цвет статуса
            expires_at = datetime.fromisoformat(code.get("expires_at").replace("Z", "+00:00"))
            now = datetime.now(expires_at.tzinfo)
            days_left = (expires_at - now).days
            
            if days_left < 1:
                status_color = "🔴"
                status_text = "Истекает сегодня"
            elif days_left < 3:
                status_color = "🟡"
                status_text = f"Осталось {days_left} дн."
            else:
                status_color = "🟢"
                status_text = f"Осталось {days_left} дн."
            
            # Название роли
            role_names = {
                "teacher": "👨‍🏫 Преподаватель",
                "curator": "👥 Куратор",
                "deputy": "👔 Замдиректора",
                "admin": "🔧 Администратор",
                "system_admin": "⚙️ Системный админ"
            }
            role_name = role_names.get(code.get("role"), code.get("role"))
            
            with st.expander(f"{status_color} {role_name} - {code.get('code')}"):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.write(f"**Код:** `{code.get('code')}`")
                    st.write(f"**Роль:** {role_name}")
                    if code.get("related_entity_id"):
                        st.write(f"**Связанная сущность ID:** {code.get('related_entity_id')}")
                
                with col2:
                    st.write(f"**Создан:** {format_datetime(code.get('created_at'))}")
                    st.write(f"**Истекает:** {format_datetime(code.get('expires_at'))}")
                    st.write(f"**Статус:** {status_text}")
                
                with col3:
                    st.write("**Действия:**")
                    
                    # Кнопка копирования
                    if st.button("📋 Скопировать код", key=f"copy_{code.get('id')}"):
                        st.code(code.get('code'), language=None)
                        st.success("Код отображён выше для копирования")
                    
                    # Кнопка удаления
                    if st.button("🗑️ Удалить", key=f"delete_{code.get('id')}"):
                        st.session_state[f"deleting_code_{code.get('id')}"] = True
                        st.rerun()
                
                # Подтверждение удаления
                if st.session_state.get(f"deleting_code_{code.get('id')}", False):
                    st.divider()
                    st.warning(f"⚠️ Вы уверены, что хотите удалить код **{code.get('code')}**?")
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button("✅ Да, удалить", key=f"confirm_delete_{code.get('id')}", type="primary"):
                            result = delete_connection_code(code.get('id'))
                            if isinstance(result, dict) and "error" not in result:
                                st.success("Код удалён!")
                                st.session_state[f"deleting_code_{code.get('id')}"] = False
                                st.rerun()
                            else:
                                st.error(f"Ошибка: {result.get('error', 'Неизвестная ошибка')}")
                    with col2:
                        if st.button("❌ Отмена", key=f"cancel_delete_{code.get('id')}"):
                            st.session_state[f"deleting_code_{code.get('id')}"] = False
                            st.rerun()
    
    with tab2:
        st.header("Создать новый код подключения")
        
        with st.form("create_code_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                role = st.selectbox(
                    "Роль *",
                    ["Преподаватель", "Куратор", "Замдиректора", "Администратор"],
                    help="Роль, которая будет назначена при использовании кода"
                )
                
                related_entity_id = st.number_input(
                    "ID связанной сущности",
                    min_value=0,
                    value=0,
                    help="Опционально: ID преподавателя, куратора и т.д."
                )
            
            with col2:
                expiration_days = st.number_input(
                    "Срок действия (дней) *",
                    min_value=1,
                    max_value=365,
                    value=7,
                    help="Количество дней, в течение которых код будет действителен"
                )
            
            if st.form_submit_button("🔑 Создать код", type="primary"):
                # Преобразуем роль
                role_map = {
                    "Преподаватель": "teacher",
                    "Куратор": "curator",
                    "Замдиректора": "deputy",
                    "Администратор": "admin"
                }
                
                code_data = {
                    "role": role_map[role],
                    "expiration_days": expiration_days
                }
                
                if related_entity_id > 0:
                    code_data["related_entity_id"] = related_entity_id
                
                result = create_connection_code(code_data)
                
                if isinstance(result, dict) and "error" not in result:
                    st.success("✅ Код создан успешно!")
                    st.code(result.get("code"), language=None)
                    st.info(f"""
                    **Инструкция для пользователя:**
                    
                    1. Откройте Telegram бота
                    2. Нажмите /start
                    3. Выберите "Подключиться к системе"
                    4. Введите код: {result.get("code")}
                    
                    Код действителен до: {format_datetime(result.get("expires_at"))}
                    """)
                    st.rerun()
                else:
                    st.error(f"Ошибка: {result.get('error', 'Неизвестная ошибка')}")
    
    with tab3:
        st.header("История использования кодов")
        
        # Загружаем использованные коды
        codes_data = get_connection_codes(include_used=True)
        
        if isinstance(codes_data, dict) and "error" in codes_data:
            st.error(f"Ошибка загрузки: {codes_data['error']}")
            return
        
        # Фильтруем только использованные
        used_codes = [c for c in codes_data if c.get("is_used")]
        
        if not used_codes:
            st.info("Нет использованных кодов")
            return
        
        st.subheader(f"Использовано кодов: {len(used_codes)}")
        
        for code in used_codes:
            role_names = {
                "teacher": "👨‍🏫 Преподаватель",
                "curator": "👥 Куратор",
                "deputy": "👔 Замдиректора",
                "admin": "🔧 Администратор",
                "system_admin": "⚙️ Системный админ"
            }
            role_name = role_names.get(code.get("role"), code.get("role"))
            
            with st.expander(f"✅ {role_name} - {code.get('code')}"):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"**Код:** `{code.get('code')}`")
                    st.write(f"**Роль:** {role_name}")
                    if code.get("related_entity_id"):
                        st.write(f"**Связанная сущность ID:** {code.get('related_entity_id')}")
                
                with col2:
                    st.write(f"**Создан:** {format_datetime(code.get('created_at'))}")
                    st.write(f"**Использован:** {format_datetime(code.get('used_at'))}")
                    if code.get("used_by_id"):
                        st.write(f"**Использован пользователем:** {code.get('used_by_id')}")
