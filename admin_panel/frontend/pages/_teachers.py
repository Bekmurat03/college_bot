"""
Страница управления преподавателями
"""
import streamlit as st
from admin_panel.frontend.utils import (
    get_all_teachers,
    create_teacher,
    update_teacher,
    import_teachers_bytes,
    download_teachers_template,
    generate_teacher_connection_code,
    disconnect_teacher_from_telegram,
    get_teacher_connection_status,
)
from datetime import datetime
import io


def format_datetime(dt_str: str) -> str:
    """Форматировать дату и время"""
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        return dt.strftime("%d.%m.%Y %H:%M")
    except:
        return dt_str


def show_teachers_page():
    """Отобразить страницу преподавателей"""
    st.title("👨‍🏫 Управление преподавателями")

    # Табы
    tab1, tab2, tab3 = st.tabs(["Список преподавателей", "Импорт из Excel", "Создать преподавателя"])

    with tab1:
        st.header("Список преподавателей")
        
        # Загружаем преподавателей
        teachers_data = get_all_teachers()
        
        if isinstance(teachers_data, dict) and "error" in teachers_data:
            st.error(f"Ошибка загрузки: {teachers_data['error']}")
            return
        
        if not teachers_data:
            st.info("Преподаватели не найдены")
            return
        
        # Поиск
        search_query = st.text_input("🔍 Поиск по ФИО", key="teacher_search")
        
        # Фильтр по наличию Telegram ID
        filter_telegram = st.selectbox(
            "Фильтр по Telegram ID",
            ["Все", "С привязкой", "Без привязки"],
            key="filter_telegram"
        )
        
        # Таблица преподавателей
        st.subheader(f"Найдено преподавателей: {len(teachers_data)}")
        
        for teacher in teachers_data:
            # Применяем фильтры
            full_name = teacher.get("full_name", "").lower()
            if search_query and search_query.lower() not in full_name:
                continue
            
            has_telegram = teacher.get("user_id") is not None
            if filter_telegram == "С привязкой" and not has_telegram:
                continue
            if filter_telegram == "Без привязки" and has_telegram:
                continue
            
            with st.expander(f"👨‍🏫 {teacher.get('full_name')}"):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.write(f"**ID:** {teacher.get('id')}")
                    st.write(f"**ФИО:** {teacher.get('full_name')}")
                    
                    # Статус подключения
                    is_connected = teacher.get("is_connected", False)
                    telegram_id = teacher.get("user_id")
                    connection_code = teacher.get("connection_code")
                    
                    if is_connected and telegram_id:
                        st.success(f"✅ **Подключён к Telegram**")
                        st.write(f"**Telegram ID:** {telegram_id}")
                    else:
                        st.warning("⚠️ **Не подключён к Telegram**")
                        if connection_code:
                            st.info(f"🔑 **Код подключения:** `{connection_code}`")
                
                with col2:
                    st.write(f"**Предметы:**")
                    subjects = teacher.get("subjects", [])
                    if subjects:
                        for subject in subjects:
                            subject_name = subject.get("subject") if isinstance(subject, dict) else subject
                            st.write(f"- {subject_name}")
                    else:
                        st.write("Нет предметов")
                    
                    st.write(f"**Создан:** {format_datetime(teacher.get('created_at', ''))}")
                
                with col3:
                    # Действия
                    st.write("**Действия:**")
                    
                    # Редактировать
                    if st.button("✏️ Редактировать", key=f"edit_{teacher.get('id')}"):
                        st.session_state[f"editing_teacher_{teacher.get('id')}"] = True
                        st.rerun()
                    
                    # Управление подключением
                    if is_connected and telegram_id:
                        # Кнопка отключения
                        if st.button("🔌 Отключить от Telegram", key=f"disconnect_{teacher.get('id')}"):
                            result = disconnect_teacher_from_telegram(teacher.get('id'))
                            if isinstance(result, dict) and "error" in result:
                                st.error(f"Ошибка: {result['error']}")
                            else:
                                st.success("Преподаватель отключён от Telegram")
                                st.rerun()
                    else:
                        # Кнопка генерации кода
                        if st.button("🔑 Сгенерировать код", key=f"generate_code_{teacher.get('id')}"):
                            result = generate_teacher_connection_code(teacher.get('id'))
                            if isinstance(result, dict) and "error" in result:
                                st.error(f"Ошибка: {result['error']}")
                            else:
                                code = result.get('connection_code')
                                st.success(f"✅ Код сгенерирован!")
                                st.code(code, language=None)
                                st.info("📋 Скопируйте код и передайте преподавателю для подключения в Telegram боте")
                                st.rerun()
                
                # Форма редактирования
                if st.session_state.get(f"editing_teacher_{teacher.get('id')}", False):
                    st.divider()
                    st.subheader("Редактирование преподавателя")
                    
                    with st.form(f"form_edit_{teacher.get('id')}"):
                        new_full_name = st.text_input("ФИО", value=teacher.get("full_name"))
                        new_telegram_id = st.number_input(
                            "Telegram ID",
                            value=int(telegram_id) if telegram_id else None,
                            min_value=1,
                            step=1,
                            help="Оставьте пустым, чтобы убрать привязку"
                        )
                        
                        # Предметы
                        current_subjects = [s.get("subject") if isinstance(s, dict) else s for s in subjects]
                        subjects_text = st.text_input(
                            "Предметы (через запятую)",
                            value=", ".join(current_subjects),
                            help="Введите предметы через запятую"
                        )
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            if st.form_submit_button("💾 Сохранить"):
                                subjects_list = [s.strip() for s in subjects_text.split(",") if s.strip()] if subjects_text else []
                                
                                result = update_teacher(teacher.get("id"), {
                                    "full_name": new_full_name,
                                    "user_id": int(new_telegram_id) if new_telegram_id and new_telegram_id > 0 else None,
                                    "subjects": subjects_list
                                })
                                
                                if isinstance(result, dict) and "error" in result:
                                    st.error(f"Ошибка: {result['error']}")
                                else:
                                    st.success("Преподаватель обновлён!")
                                    st.session_state[f"editing_teacher_{teacher.get('id')}"] = False
                                    st.rerun()
                        with col2:
                            if st.form_submit_button("❌ Отмена"):
                                st.session_state[f"editing_teacher_{teacher.get('id')}"] = False
                                st.rerun()

    with tab2:
        st.header("Импорт преподавателей из Excel/CSV")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📥 Загрузить файл")
            uploaded_file = st.file_uploader(
                "Выберите файл Excel или CSV",
                type=["xlsx", "xls", "csv"],
                help="Формат: ФИО | Предметы (через запятую) | Telegram ID (опционально)"
            )
            
            if uploaded_file is not None:
                if st.button("📤 Импортировать", type="primary"):
                    with st.spinner("Обработка файла..."):
                        file_content = uploaded_file.read()
                        result = import_teachers_bytes(file_content, uploaded_file.name)
                        
                        if isinstance(result, dict) and "error" in result:
                            st.error(f"Ошибка импорта: {result['error']}")
                        else:
                            processed = result.get("processed", 0)
                            imported = result.get("imported", 0)
                            errors = result.get("errors", [])
                            
                            st.success(f"✅ Импорт завершён!")
                            st.info(f"Обработано строк: {processed}\nДобавлено/обновлено: {imported}")
                            
                            if errors:
                                st.warning(f"⚠️ Найдено ошибок: {len(errors)}")
                                with st.expander("Показать ошибки"):
                                    for error in errors[:20]:  # Показываем первые 20
                                        row = error.get("row", "?")
                                        error_msg = error.get("error", "Неизвестная ошибка")
                                        st.write(f"**Строка {row}:** {error_msg}")
                                    if len(errors) > 20:
                                        st.write(f"... и ещё {len(errors) - 20} ошибок")
        
        with col2:
            st.subheader("📄 Скачать шаблон")
            st.write("Скачайте шаблон Excel для импорта преподавателей")
            
            if st.button("⬇️ Скачать шаблон", type="secondary"):
                template_bytes = download_teachers_template()
                if template_bytes:
                    st.download_button(
                        label="💾 Сохранить шаблон",
                        data=template_bytes,
                        file_name="teachers_template.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )
                else:
                    st.error("Не удалось загрузить шаблон")
            
            st.markdown("---")
            st.markdown("**Формат файла:**")
            st.markdown("""
            - **ФИО** (обязательно) - полное имя преподавателя
            - **Предметы** (опционально) - через запятую, должны существовать в системе
            - **Telegram ID** (опционально) - ID пользователя в Telegram
            
            **Примечания:**
            - Если преподаватель с таким ФИО уже существует, он будет обновлён
            - Telegram ID должен быть уникальным
            - Пользователь с указанным Telegram ID должен существовать в системе
            """)

    with tab3:
        st.header("Создать нового преподавателя")
        
        with st.form("create_teacher_form"):
            full_name = st.text_input("ФИО *", placeholder="Иванов Иван Иванович")
            telegram_id = st.number_input(
                "Telegram ID",
                min_value=1,
                step=1,
                help="Опционально. Пользователь должен существовать в системе"
            )
            subjects_text = st.text_input(
                "Предметы (через запятую)",
                placeholder="Математика, Физика",
                help="Введите предметы через запятую. Они должны существовать в системе."
            )
            
            if st.form_submit_button("➕ Создать преподавателя"):
                if not full_name:
                    st.error("Заполните ФИО (обязательное поле)")
                else:
                    subjects_list = [s.strip() for s in subjects_text.split(",") if s.strip()] if subjects_text else []
                    
                    result = create_teacher({
                        "full_name": full_name,
                        "user_id": int(telegram_id) if telegram_id else None,
                        "subjects": subjects_list
                    })
                    
                    if isinstance(result, dict) and "error" in result:
                        st.error(f"Ошибка: {result['error']}")
                    else:
                        st.success("Преподаватель успешно создан!")
                        st.rerun()
