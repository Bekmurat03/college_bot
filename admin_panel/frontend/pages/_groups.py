"""
Страница управления группами
"""
import streamlit as st
from admin_panel.frontend.utils import (
    get_all_groups,
    create_group,
    update_group,
    delete_group,
)
from datetime import datetime


def format_datetime(dt_str: str) -> str:
    """Форматировать дату и время"""
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        return dt.strftime("%d.%m.%Y %H:%M")
    except:
        return dt_str


def show_groups_page():
    """Отобразить страницу групп"""
    st.title("📚 Управление группами")

    # Табы
    tab1, tab2 = st.tabs(["Список групп", "Создать группу"])

    with tab1:
        st.header("Список групп")
        
        # Загружаем группы
        groups_data = get_all_groups()
        
        if isinstance(groups_data, dict) and "error" in groups_data:
            st.error(f"Ошибка загрузки: {groups_data['error']}")
            return
        
        if not groups_data:
            st.info("Группы не найдены")
            return
        
        # Фильтры
        col1, col2, col3 = st.columns(3)
        with col1:
            filter_specialty = st.selectbox(
                "Фильтр по специальности",
                ["Все"] + list(set([g.get("specialty") for g in groups_data if g.get("specialty")])),
                key="filter_specialty"
            )
        with col2:
            filter_year = st.selectbox(
                "Фильтр по году",
                ["Все"] + sorted(list(set([g.get("year") for g in groups_data if g.get("year")])), reverse=True),
                key="filter_year"
            )
        with col3:
            filter_form = st.selectbox(
                "Форма обучения",
                ["Все", "Бюджет", "Платное"],
                key="filter_form"
            )
        
        # Таблица групп
        st.subheader(f"Найдено групп: {len(groups_data)}")
        
        for group in groups_data:
            # Применяем фильтры
            if filter_specialty != "Все" and group.get("specialty") != filter_specialty:
                continue
            if filter_year != "Все" and group.get("year") != filter_year:
                continue
            if filter_form == "Бюджет" and group.get("study_form") != "Бюджет":
                continue
            if filter_form == "Платное" and group.get("study_form") != "Платное":
                continue
            
            with st.expander(f"📚 {group.get('name')} (Код: {group.get('code')})"):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.write(f"**ID:** {group.get('id')}")
                    st.write(f"**Код:** {group.get('code')}")
                    st.write(f"**Название:** {group.get('name')}")
                
                with col2:
                    st.write(f"**Специальность:** {group.get('specialty')}")
                    st.write(f"**Год набора:** {group.get('year')}")
                    st.write(f"**Форма обучения:** {group.get('study_form')}")
                
                with col3:
                    st.write(f"**Создана:** {format_datetime(group.get('created_at', ''))}")
                    
                    # Действия
                    st.write("**Действия:**")
                    
                    # Редактировать
                    if st.button("✏️ Редактировать", key=f"edit_{group.get('id')}"):
                        st.session_state[f"editing_group_{group.get('id')}"] = True
                        st.rerun()
                    
                    # Удалить
                    if st.button("🗑️ Удалить", key=f"delete_{group.get('id')}"):
                        result = delete_group(group.get("id"))
                        if isinstance(result, dict) and "error" in result:
                            st.error(f"Ошибка: {result['error']}")
                        else:
                            st.success("Группа удалена!")
                            st.rerun()
                
                # Форма редактирования
                if st.session_state.get(f"editing_group_{group.get('id')}", False):
                    st.divider()
                    st.subheader("Редактирование группы")
                    
                    with st.form(f"form_edit_{group.get('id')}"):
                        new_code = st.text_input("Код группы", value=group.get("code"))
                        new_name = st.text_input("Название группы", value=group.get("name"))
                        new_specialty = st.text_input("Специальность", value=group.get("specialty"))
                        new_year = st.number_input("Год набора", value=group.get("year"), min_value=2000, max_value=2100)
                        new_form = st.selectbox("Форма обучения", ["Бюджет", "Платное"], 
                                               index=0 if group.get("study_form") == "Бюджет" else 1)
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            if st.form_submit_button("💾 Сохранить"):
                                result = update_group(group.get("id"), {
                                    "code": new_code,
                                    "name": new_name,
                                    "specialty": new_specialty,
                                    "year": new_year,
                                    "study_form": new_form
                                })
                                if isinstance(result, dict) and "error" in result:
                                    st.error(f"Ошибка: {result['error']}")
                                else:
                                    st.success("Группа обновлена!")
                                    st.session_state[f"editing_group_{group.get('id')}"] = False
                                    st.rerun()
                        with col2:
                            if st.form_submit_button("❌ Отмена"):
                                st.session_state[f"editing_group_{group.get('id')}"] = False
                                st.rerun()

    with tab2:
        st.header("Создать новую группу")
        
        with st.form("create_group_form"):
            code = st.text_input("Код группы *", placeholder="1302001", help="Уникальный код группы")
            name = st.text_input("Название группы *", placeholder="ИСП-21-1")
            specialty = st.text_input("Специальность *", placeholder="Информационные системы")
            year = st.number_input("Год набора *", min_value=2000, max_value=2100, value=2024)
            study_form = st.selectbox("Форма обучения *", ["Бюджет", "Платное"])
            
            if st.form_submit_button("➕ Создать группу"):
                if not code or not name or not specialty:
                    st.error("Заполните все обязательные поля (отмечены *)")
                else:
                    result = create_group({
                        "code": code,
                        "name": name,
                        "specialty": specialty,
                        "year": year,
                        "study_form": study_form
                    })
                    if isinstance(result, dict) and "error" in result:
                        st.error(f"Ошибка: {result['error']}")
                    else:
                        st.success("Группа успешно создана!")
                        st.rerun()
