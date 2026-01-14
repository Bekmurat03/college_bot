"""
Страница управления студентами
"""
import streamlit as st
from admin_panel.frontend.utils import (
    get_all_students,
    create_student,
    update_student,
    delete_student,
    import_students_bytes,
    download_students_template,
    get_all_groups,
)
from admin_panel.frontend.locales import get_i18n, t
from datetime import datetime, date


def format_datetime(dt_str: str) -> str:
    """Форматировать дату и время"""
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        return dt.strftime("%d.%m.%Y %H:%M")
    except:
        return str(dt_str)


def format_date(dt_str: str) -> str:
    """Форматировать дату"""
    try:
        if isinstance(dt_str, str):
            dt = datetime.fromisoformat(dt_str.split("T")[0])
            return dt.strftime("%d.%m.%Y")
        return str(dt_str)
    except:
        return str(dt_str)


def show_students_page():
    """Отобразить страницу студентов"""
    # Получаем язык из session state
    lang = st.session_state.get("language", "ru")
    i18n = get_i18n(lang)
    
    st.title(f"👨‍🎓 {i18n.get('students.title', 'Управление студентами')}")

    # Табы
    tab1, tab2, tab3 = st.tabs([
        i18n.get("students.list", "Список студентов"),
        i18n.get("students.import", "Импорт из Excel"),
        "➕ Добавить студента"
    ])

    with tab1:
        st.header(i18n.get("students.list", "Список студентов"))
        
        # Загружаем группы для фильтра
        groups_data = get_all_groups()
        groups_dict = {}
        if isinstance(groups_data, list) and not (isinstance(groups_data, dict) and "error" in groups_data) and groups_data:
            groups_dict = {g.get("id"): g.get("name") for g in groups_data if g.get("id") and g.get("name")}
        
        # Фильтр по группе
        col1, col2 = st.columns(2)
        with col1:
            filter_options = [i18n.get("students.filter_all", "Все")]
            if groups_dict:
                filter_options.extend([f"{name} (ID: {gid})" for gid, name in groups_dict.items()])
            
            filter_group_id = st.selectbox(
                i18n.get("students.filter_group", "Фильтр по группе"),
                filter_options,
                key="filter_group"
            )
        
        # Определяем group_id для фильтра
        selected_group_id = None
        if filter_group_id != i18n.get("students.filter_all", "Все"):
            # Извлекаем ID из строки "Название (ID: 123)"
            try:
                selected_group_id = int(filter_group_id.split("ID: ")[1].rstrip(")"))
            except:
                pass
        
        # Загружаем студентов
        students_data = get_all_students(selected_group_id)
        
        if isinstance(students_data, dict) and "error" in students_data:
            st.error(f"{i18n.get('common.loading_error', 'Ошибка загрузки')}: {students_data['error']}")
            st.info("💡 Проверьте, что Backend API запущен на http://localhost:8000")
            return
        
        if not students_data or (isinstance(students_data, list) and len(students_data) == 0):
            st.warning(f"⚠️ Студенты {i18n.get('common.not_found', 'не найдены')}")
            
            col1, col2 = st.columns([2, 1])
            with col1:
                st.info("💡 **Для добавления студентов:**")
                st.markdown("""
                1. Перейдите на вкладку **"Импорт из Excel"** (вверху)
                2. Скачайте шаблон Excel
                3. Заполните данные студентов (ФИО, ИИН, Группа и т.д.)
                4. Загрузите заполненный файл
                """)
            
            with col2:
                st.markdown("### Быстрые действия")
                st.markdown("---")
                st.markdown("**Важно:**")
                st.markdown("""
                - Сначала создайте **группы** в разделе "Группы"
                - Затем импортируйте студентов с указанием группы
                """)
            
            # Отладочная информация
            with st.expander("🔧 Отладочная информация"):
                st.write(f"**API URL:** http://localhost:8000/api/students")
                st.write(f"**Фильтр по группе:** {selected_group_id if selected_group_id else 'Нет'}")
                st.write(f"**Тип данных:** {type(students_data)}")
                st.write(f"**Количество групп:** {len(groups_dict)}")
                if groups_dict:
                    st.write(f"**Группы:** {list(groups_dict.values())}")
            
            return
        
        # Поиск
        search_query = st.text_input(
            f"🔍 {i18n.get('students.search', 'Поиск по ФИО или ИИН')}",
            key="student_search"
        )
        
        # Таблица студентов
        st.subheader(f"{i18n.get('students.found', 'Найдено студентов')}: {len(students_data)}")
        
        for student in students_data:
            # Применяем поиск
            full_name = student.get("full_name", "").lower()
            iin = student.get("iin", "") or ""
            if search_query and search_query.lower() not in full_name and search_query not in iin:
                continue
            
            with st.expander(f"👨‍🎓 {student.get('full_name')}"):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.write(f"**{i18n.get('students.id', 'ID')}:** {student.get('id')}")
                    st.write(f"**{i18n.get('students.full_name', 'ФИО')}:** {student.get('full_name')}")
                    iin_value = student.get("iin")
                    if iin_value:
                        st.write(f"**{i18n.get('students.iin', 'ИИН')}:** {iin_value}")
                    else:
                        st.write(f"**{i18n.get('students.iin', 'ИИН')}:** ❌ {i18n.get('students.iin_not_set', 'Не указан')}")
                
                with col2:
                    gender = student.get("gender")
                    if gender:
                        st.write(f"**{i18n.get('students.gender', 'Пол')}:** {gender}")
                    else:
                        st.write(f"**{i18n.get('students.gender', 'Пол')}:** ❌ {i18n.get('students.gender_not_set', 'Не указан')}")
                    
                    birth_date = student.get("date_of_birth")
                    if birth_date:
                        st.write(f"**{i18n.get('students.birth_date', 'Дата рождения')}:** {format_date(birth_date)}")
                    else:
                        st.write(f"**{i18n.get('students.birth_date', 'Дата рождения')}:** ❌ {i18n.get('students.birth_date_not_set', 'Не указана')}")
                    
                    # Группа - проверяем разные варианты структуры данных
                    group_name = None
                    if "group" in student:
                        group_info = student.get("group")
                        if isinstance(group_info, dict):
                            group_name = group_info.get("name")
                        elif isinstance(group_info, str):
                            group_name = group_info
                    
                    if not group_name and "group_name" in student:
                        group_name = student.get("group_name")
                    
                    if group_name:
                        st.write(f"**{i18n.get('students.group', 'Группа')}:** {group_name}")
                    else:
                        st.write(f"**{i18n.get('students.group', 'Группа')} ID:** {student.get('group_id')}")
                    
                    st.write(f"**{i18n.get('students.created', 'Создан')}:** {format_datetime(student.get('created_at', ''))}")
                
                with col3:
                    # Действия
                    st.write(f"**{i18n.get('students.actions', 'Действия')}:**")
                    
                    # Редактировать
                    if st.button(f"✏️ {i18n.get('students.edit', 'Редактировать')}", key=f"edit_{student.get('id')}"):
                        st.session_state[f"editing_student_{student.get('id')}"] = True
                        st.rerun()
                    
                    # Переместить в другую группу
                    if st.button(f"🔄 Переместить", key=f"move_{student.get('id')}"):
                        st.session_state[f"moving_student_{student.get('id')}"] = True
                        st.rerun()
                    
                    # Удалить
                    if st.button(f"🗑️ Удалить", key=f"delete_{student.get('id')}"):
                        st.session_state[f"deleting_student_{student.get('id')}"] = True
                        st.rerun()
                
                # Форма перемещения в другую группу
                if st.session_state.get(f"moving_student_{student.get('id')}", False):
                    st.divider()
                    st.subheader("🔄 Переместить студента в другую группу")
                    
                    with st.form(f"form_move_{student.get('id')}"):
                        current_group_name = group_name if group_name else f"ID: {student.get('group_id')}"
                        st.write(f"**Текущая группа:** {current_group_name}")
                        
                        group_options = {f"{name} (ID: {gid})": gid for gid, name in groups_dict.items()}
                        if group_options:
                            selected_group = st.selectbox(
                                "Новая группа",
                                [i18n.get("students.select_group", "Выберите группу")] + list(group_options.keys()),
                                key=f"move_group_{student.get('id')}"
                            )
                            new_group_id = group_options.get(selected_group) if selected_group != i18n.get("students.select_group", "Выберите группу") else None
                        else:
                            st.error("Нет доступных групп")
                            new_group_id = None
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            if st.form_submit_button("💾 Переместить") and new_group_id:
                                result = update_student(student.get("id"), {
                                    "group_id": new_group_id
                                })
                                if isinstance(result, dict) and "error" in result:
                                    st.error(f"{i18n.get('common.error', 'Ошибка')}: {result['error']}")
                                else:
                                    st.success("Студент перемещён в другую группу!")
                                    st.session_state[f"moving_student_{student.get('id')}"] = False
                                    st.rerun()
                        with col2:
                            if st.form_submit_button("❌ Отмена"):
                                st.session_state[f"moving_student_{student.get('id')}"] = False
                                st.rerun()
                
                # Подтверждение удаления
                if st.session_state.get(f"deleting_student_{student.get('id')}", False):
                    st.divider()
                    st.warning(f"⚠️ Вы уверены, что хотите удалить студента **{student.get('full_name')}**?")
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button("✅ Да, удалить", key=f"confirm_delete_{student.get('id')}", type="primary"):
                            result = delete_student(student.get("id"))
                            if isinstance(result, dict) and "error" in result:
                                st.error(f"{i18n.get('common.error', 'Ошибка')}: {result['error']}")
                            else:
                                st.success("Студент удалён!")
                                st.session_state[f"deleting_student_{student.get('id')}"] = False
                                st.rerun()
                    with col2:
                        if st.button("❌ Отмена", key=f"cancel_delete_{student.get('id')}"):
                            st.session_state[f"deleting_student_{student.get('id')}"] = False
                            st.rerun()
                
                # Форма редактирования
                if st.session_state.get(f"editing_student_{student.get('id')}", False):
                    st.divider()
                    st.subheader(i18n.get("students.editing", "Редактирование студента"))
                    
                    with st.form(f"form_edit_{student.get('id')}"):
                        new_full_name = st.text_input(
                            i18n.get("students.full_name", "ФИО"),
                            value=student.get("full_name")
                        )
                        new_iin = st.text_input(
                            f"{i18n.get('students.iin', 'ИИН')} (12 {i18n.get('students.iin_help', 'цифр, уникальный')})",
                            value=student.get("iin") or "",
                            help=i18n.get("students.iin_help", "12 цифр, уникальный")
                        )
                        new_gender = st.selectbox(
                            i18n.get("students.gender_select", "Пол"),
                            ["", "М", "Ж"],
                            index=1 if student.get("gender") == "М" else (2 if student.get("gender") == "Ж" else 0)
                        )
                        
                        # Дата рождения
                        birth_date_value = student.get("date_of_birth")
                        if birth_date_value:
                            try:
                                if isinstance(birth_date_value, str):
                                    birth_date_obj = datetime.fromisoformat(birth_date_value.split("T")[0]).date()
                                else:
                                    birth_date_obj = birth_date_value
                            except:
                                birth_date_obj = None
                        else:
                            birth_date_obj = None
                        
                        new_birth_date = st.date_input(
                            i18n.get("students.birth_date", "Дата рождения"),
                            value=birth_date_obj,
                            help=i18n.get("students.birth_date_help", "Дата рождения студента")
                        )
                        
                        # Группа
                        current_group_id = student.get("group_id")
                        group_options = {f"{name} (ID: {gid})": gid for gid, name in groups_dict.items()}
                        if group_options:
                            selected_group = st.selectbox(
                                i18n.get("students.group", "Группа"),
                                [i18n.get("students.select_group", "Выберите группу")] + list(group_options.keys()),
                                index=0 if current_group_id not in groups_dict else 
                                list(group_options.values()).index(current_group_id) + 1
                            )
                            new_group_id = group_options.get(selected_group) if selected_group != i18n.get("students.select_group", "Выберите группу") else None
                        else:
                            new_group_id = current_group_id
                            st.write(f"**{i18n.get('students.group', 'Группа')} ID:** {current_group_id}")
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            if st.form_submit_button(f"💾 {i18n.get('students.save', 'Сохранить')}"):
                                # Валидация
                                if not new_full_name:
                                    st.error(i18n.get("students.full_name_required", "ФИО обязательно"))
                                elif new_iin and (len(new_iin) != 12 or not new_iin.isdigit()):
                                    st.error(i18n.get("students.iin_invalid", "ИИН должен содержать 12 цифр"))
                                else:
                                    result = update_student(student.get("id"), {
                                        "full_name": new_full_name,
                                        "iin": new_iin if new_iin else None,
                                        "gender": new_gender if new_gender else None,
                                        "date_of_birth": new_birth_date.isoformat() if new_birth_date else None,
                                        "group_id": new_group_id if new_group_id else current_group_id
                                    })
                                    
                                    if isinstance(result, dict) and "error" in result:
                                        st.error(f"{i18n.get('common.error', 'Ошибка')}: {result['error']}")
                                    else:
                                        st.success(i18n.get("students.updated", "Студент обновлён!"))
                                        st.session_state[f"editing_student_{student.get('id')}"] = False
                                        st.rerun()
                        with col2:
                            if st.form_submit_button(f"❌ {i18n.get('students.cancel', 'Отмена')}"):
                                st.session_state[f"editing_student_{student.get('id')}"] = False
                                st.rerun()

    with tab2:
        st.header(i18n.get("students.import", "Импорт студентов из Excel/CSV"))
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader(f"📥 {i18n.get('import.upload', 'Загрузить файл')}")
            uploaded_file = st.file_uploader(
                i18n.get("import.select_file", "Выберите файл Excel или CSV"),
                type=["xlsx", "xls", "csv"],
                help=i18n.get("import.file_help", "Формат: ФИО | ИИН | Группа | Пол | Дата рождения")
            )
            
            if uploaded_file is not None:
                if st.button(f"📤 {i18n.get('import.button', 'Импортировать')}", type="primary"):
                    with st.spinner(i18n.get("import.processing", "Обработка файла...")):
                        file_content = uploaded_file.read()
                        result = import_students_bytes(file_content, uploaded_file.name)
                        
                        if isinstance(result, dict) and "error" in result:
                            st.error(f"{i18n.get('common.error', 'Ошибка')} импорта: {result['error']}")
                        else:
                            processed = result.get("processed", 0)
                            imported = result.get("imported", 0)
                            errors = result.get("errors", [])
                            
                            st.success(f"✅ {i18n.get('import.success', 'Импорт завершён!')}")
                            st.info(f"{i18n.get('import.processed', 'Обработано строк')}: {processed}\n{i18n.get('import.imported', 'Добавлено/обновлено')}: {imported}")
                            
                            if errors:
                                st.warning(f"⚠️ {i18n.get('import.errors', 'Найдено ошибок')}: {len(errors)}")
                                with st.expander(i18n.get("import.show_errors", "Показать ошибки")):
                                    for error in errors[:20]:  # Показываем первые 20
                                        row = error.get("row", "?")
                                        error_msg = error.get("error", "Неизвестная ошибка")
                                        st.write(f"**{i18n.get('import.row', 'Строка')} {row}:** {error_msg}")
                                    if len(errors) > 20:
                                        st.write(t("import.more_errors", lang, count=len(errors) - 20))
        
        with col2:
            st.subheader(f"📄 {i18n.get('import.download_template', 'Скачать шаблон')}")
            st.write(i18n.get("import.template_description", "Скачайте шаблон Excel для импорта студентов"))
            
            # Кнопка скачивания шаблона
            template_bytes = download_students_template()
            if template_bytes:
                st.download_button(
                    label=f"💾 {i18n.get('import.save_template', 'Сохранить шаблон')}",
                    data=template_bytes,
                    file_name="students_template.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    type="primary"
                )
            else:
                st.error(i18n.get("import.template_error", "Не удалось загрузить шаблон"))
                st.info("💡 Проверьте, что Backend API запущен на http://localhost:8000")
            
            st.markdown("---")
            st.markdown(f"**{i18n.get('import.format_title', 'Формат файла')}:**")
            st.markdown(f"""
            - **{i18n.get('import.format_full_name', 'ФИО (обязательно) - полное имя студента')}**
            - **{i18n.get('import.format_iin', 'ИИН (опционально) - 12 цифр, уникальный')}**
            - **{i18n.get('import.format_group', 'Группа (обязательно) - название или код группы')}**
            - **{i18n.get('import.format_gender', 'Пол (опционально) - М или Ж')}**
            - **{i18n.get('import.format_birth_date', 'Дата рождения (опционально) - YYYY-MM-DD, DD.MM.YYYY или DD/MM/YYYY')}**
            
            **{i18n.get('import.notes_title', 'Примечания')}:**
            - {i18n.get('import.note_iin', 'Если студент с таким ИИН уже существует, он будет обновлён')}
            - {i18n.get('import.note_group', 'Группа должна существовать в системе')}
            - {i18n.get('import.note_iin_unique', 'ИИН должен быть уникальным (12 цифр)')}
            """)

    with tab3:
        st.header("➕ Добавить студента")
        
        # Загружаем группы
        groups_data = get_all_groups()
        groups_dict = {}
        if isinstance(groups_data, list) and not (isinstance(groups_data, dict) and "error" in groups_data) and groups_data:
            groups_dict = {g.get("id"): g.get("name") for g in groups_data if g.get("id") and g.get("name")}
        
        if not groups_dict:
            st.warning("⚠️ Сначала создайте группы в разделе 'Группы'")
            return
        
        with st.form("create_student_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                full_name = st.text_input(
                    f"{i18n.get('students.full_name', 'ФИО')} *",
                    placeholder="Иванов Иван Иванович",
                    help="Обязательное поле"
                )
                iin = st.text_input(
                    f"{i18n.get('students.iin', 'ИИН')}",
                    placeholder="123456789012",
                    help="12 цифр, уникальный (опционально)"
                )
                gender = st.selectbox(
                    i18n.get("students.gender_select", "Пол"),
                    ["", "М", "Ж"],
                    help="Опционально"
                )
            
            with col2:
                birth_date = st.date_input(
                    i18n.get("students.birth_date", "Дата рождения"),
                    value=None,
                    help="Опционально"
                )
                
                # Группа
                group_options = {f"{name} (ID: {gid})": gid for gid, name in groups_dict.items()}
                selected_group = st.selectbox(
                    f"{i18n.get('students.group', 'Группа')} *",
                    [i18n.get("students.select_group", "Выберите группу")] + list(group_options.keys()),
                    help="Обязательное поле"
                )
                selected_group_id = group_options.get(selected_group) if selected_group != i18n.get("students.select_group", "Выберите группу") else None
            
            if st.form_submit_button("➕ Создать студента", type="primary"):
                # Валидация
                if not full_name or not full_name.strip():
                    st.error(i18n.get("students.full_name_required", "ФИО обязательно"))
                elif not selected_group_id:
                    st.error("Выберите группу")
                elif iin and (len(iin) != 12 or not iin.isdigit()):
                    st.error(i18n.get("students.iin_invalid", "ИИН должен содержать 12 цифр"))
                else:
                    from admin_panel.frontend.utils import create_student
                    result = create_student({
                        "full_name": full_name.strip(),
                        "iin": iin if iin else None,
                        "gender": gender if gender else None,
                        "date_of_birth": birth_date.isoformat() if birth_date else None,
                        "group_id": selected_group_id
                    })
                    
                    if isinstance(result, dict) and "error" in result:
                        st.error(f"{i18n.get('common.error', 'Ошибка')}: {result['error']}")
                    else:
                        st.success("✅ Студент успешно создан!")
                        st.rerun()
