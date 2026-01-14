"""
Упрощённая страница расписания для диагностики
"""
import streamlit as st

def show_schedule_page():
    """Отобразить страницу расписания"""
    st.title("📅 Управление расписанием")
    
    st.info("✅ Страница загружена успешно!")
    
    # Проверяем импорты
    st.subheader("🔍 Проверка импортов")
    
    try:
        from admin_panel.frontend.utils import get_all_groups
        st.success("✅ get_all_groups импортирован")
    except Exception as e:
        st.error(f"❌ Ошибка импорта get_all_groups: {e}")
    
    try:
        from admin_panel.frontend.utils import get_all_teachers
        st.success("✅ get_all_teachers импортирован")
    except Exception as e:
        st.error(f"❌ Ошибка импорта get_all_teachers: {e}")
    
    try:
        from admin_panel.frontend.utils import get_schedule
        st.success("✅ get_schedule импортирован")
    except Exception as e:
        st.error(f"❌ Ошибка импорта get_schedule: {e}")
    
    # Проверяем API
    st.subheader("🌐 Проверка API")
    
    try:
        from admin_panel.frontend.utils import get_all_groups
        result = get_all_groups()
        if isinstance(result, dict) and "error" in result:
            st.warning(f"⚠️ API вернул ошибку: {result['error']}")
        elif isinstance(result, list):
            st.success(f"✅ API работает! Найдено групп: {len(result)}")
        else:
            st.info(f"ℹ️ API вернул: {type(result)}")
    except Exception as e:
        st.error(f"❌ Ошибка вызова API: {e}")
        import traceback
        st.code(traceback.format_exc())
    
    # Табы
    st.subheader("📑 Вкладки")
    tab1, tab2, tab3 = st.tabs(["Расписание", "Импорт", "Очистка"])
    
    with tab1:
        st.write("Вкладка 1 работает!")
        st.button("Тестовая кнопка 1")
    
    with tab2:
        st.write("Вкладка 2 работает!")
        st.button("Тестовая кнопка 2")
    
    with tab3:
        st.write("Вкладка 3 работает!")
        st.button("Тестовая кнопка 3")
