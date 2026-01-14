"""
Локализация для Streamlit Admin Panel
"""
LOCALES = {
    "ru": {
        # Общее
        "app.title": "Admin Panel - Колледж",
        "app.version": "Версия",
        "app.status": "Статус",
        "app.in_development": "В разработке",
        "app.select_section": "Выберите раздел",
        
        # Навигация
        "nav.users": "👥 Пользователи",
        "nav.groups": "📚 Группы",
        "nav.teachers": "👨‍🏫 Преподаватели",
        "nav.students": "👨‍🎓 Студенты",
        "nav.schedule": "📅 Расписание",
        "nav.archive": "📦 Архив",
        
        # Студенты
        "students.title": "Управление студентами",
        "students.list": "Список студентов",
        "students.import": "Импорт из Excel",
        "students.search": "Поиск по ФИО или ИИН",
        "students.filter_group": "Фильтр по группе",
        "students.filter_all": "Все",
        "students.found": "Найдено студентов",
        "students.id": "ID",
        "students.full_name": "ФИО",
        "students.iin": "ИИН",
        "students.iin_not_set": "Не указан",
        "students.gender": "Пол",
        "students.gender_not_set": "Не указан",
        "students.birth_date": "Дата рождения",
        "students.birth_date_not_set": "Не указана",
        "students.group": "Группа",
        "students.created": "Создан",
        "students.actions": "Действия",
        "students.edit": "Редактировать",
        "students.editing": "Редактирование студента",
        "students.save": "Сохранить",
        "students.cancel": "Отмена",
        "students.updated": "Студент обновлён!",
        "students.iin_help": "12 цифр, уникальный",
        "students.gender_select": "Пол",
        "students.birth_date_help": "Дата рождения студента",
        "students.select_group": "Выберите группу",
        "students.full_name_required": "ФИО обязательно",
        "students.iin_invalid": "ИИН должен содержать 12 цифр",
        
        # Импорт
        "import.upload": "Загрузить файл",
        "import.select_file": "Выберите файл Excel или CSV",
        "import.file_help": "Формат: ФИО | ИИН | Группа | Пол | Дата рождения",
        "import.button": "Импортировать",
        "import.processing": "Обработка файла...",
        "import.success": "Импорт завершён!",
        "import.processed": "Обработано строк",
        "import.imported": "Добавлено/обновлено",
        "import.errors": "Найдено ошибок",
        "import.show_errors": "Показать ошибки",
        "import.row": "Строка",
        "import.more_errors": "и ещё {count} ошибок",
        "import.download_template": "Скачать шаблон",
        "import.template_description": "Скачайте шаблон Excel для импорта студентов",
        "import.download_button": "Скачать шаблон",
        "import.save_template": "Сохранить шаблон",
        "import.template_error": "Не удалось загрузить шаблон",
        "import.format_title": "Формат файла",
        "import.format_full_name": "ФИО (обязательно) - полное имя студента",
        "import.format_iin": "ИИН (опционально) - 12 цифр, уникальный",
        "import.format_group": "Группа (обязательно) - название или код группы",
        "import.format_gender": "Пол (опционально) - М или Ж",
        "import.format_birth_date": "Дата рождения (опционально) - YYYY-MM-DD, DD.MM.YYYY или DD/MM/YYYY",
        "import.notes_title": "Примечания",
        "import.note_iin": "Если студент с таким ИИН уже существует, он будет обновлён",
        "import.note_group": "Группа должна существовать в системе",
        "import.note_iin_unique": "ИИН должен быть уникальным (12 цифр)",
        
        # Общие сообщения
        "common.loading_error": "Ошибка загрузки",
        "common.not_found": "не найдены",
        "common.error": "Ошибка",
    },
    "kk": {
        # Общее
        "app.title": "Admin Panel - Колледж",
        "app.version": "Нұсқа",
        "app.status": "Мәртебе",
        "app.in_development": "Әзірленуде",
        "app.select_section": "Бөлімді таңдаңыз",
        
        # Навигация
        "nav.users": "👥 Пайдаланушылар",
        "nav.groups": "📚 Топтар",
        "nav.teachers": "👨‍🏫 Оқытушылар",
        "nav.students": "👨‍🎓 Студенттер",
        "nav.schedule": "📅 Кесте",
        "nav.archive": "📦 Мұрағат",
        
        # Студенты
        "students.title": "Студенттерді басқару",
        "students.list": "Студенттер тізімі",
        "students.import": "Excel-ден импорт",
        "students.search": "Аты-жөні немесе ЖСН бойынша іздеу",
        "students.filter_group": "Топ бойынша сүзгі",
        "students.filter_all": "Барлығы",
        "students.found": "Студенттер табылды",
        "students.id": "ID",
        "students.full_name": "Аты-жөні",
        "students.iin": "ЖСН",
        "students.iin_not_set": "Көрсетілмеген",
        "students.gender": "Жынысы",
        "students.gender_not_set": "Көрсетілмеген",
        "students.birth_date": "Туған күні",
        "students.birth_date_not_set": "Көрсетілмеген",
        "students.group": "Топ",
        "students.created": "Құрылған",
        "students.actions": "Әрекеттер",
        "students.edit": "Өңдеу",
        "students.editing": "Студентті өңдеу",
        "students.save": "Сақтау",
        "students.cancel": "Болдырмау",
        "students.updated": "Студент жаңартылды!",
        "students.iin_help": "12 сан, бірегей",
        "students.gender_select": "Жынысы",
        "students.birth_date_help": "Студенттің туған күні",
        "students.select_group": "Топты таңдаңыз",
        "students.full_name_required": "Аты-жөні міндетті",
        "students.iin_invalid": "ЖСН 12 саннан тұруы керек",
        
        # Импорт
        "import.upload": "Файл жүктеу",
        "import.select_file": "Excel немесе CSV файлын таңдаңыз",
        "import.file_help": "Формат: Аты-жөні | ЖСН | Топ | Жынысы | Туған күні",
        "import.button": "Импорттау",
        "import.processing": "Файл өңделуде...",
        "import.success": "Импорт аяқталды!",
        "import.processed": "Өңделген жолдар",
        "import.imported": "Қосылған/жаңартылған",
        "import.errors": "Қателер табылды",
        "import.show_errors": "Қателерді көрсету",
        "import.row": "Жол",
        "import.more_errors": "және тағы {count} қате",
        "import.download_template": "Үлгіні жүктеу",
        "import.template_description": "Студенттерді импорттау үшін Excel үлгісін жүктеңіз",
        "import.download_button": "Үлгіні жүктеу",
        "import.save_template": "Үлгіні сақтау",
        "import.template_error": "Үлгіні жүктеу мүмкін болмады",
        "import.format_title": "Файл форматы",
        "import.format_full_name": "Аты-жөні (міндетті) - студенттің толық аты",
        "import.format_iin": "ЖСН (міндетсіз) - 12 сан, бірегей",
        "import.format_group": "Топ (міндетті) - топтың атауы немесе коды",
        "import.format_gender": "Жынысы (міндетсіз) - Е немесе Ә",
        "import.format_birth_date": "Туған күні (міндетсіз) - YYYY-MM-DD, DD.MM.YYYY немесе DD/MM/YYYY",
        "import.notes_title": "Ескертпелер",
        "import.note_iin": "Егер осындай ЖСН-ы бар студент бар болса, ол жаңартылады",
        "import.note_group": "Топ жүйеде болуы керек",
        "import.note_iin_unique": "ЖСН бірегей болуы керек (12 сан)",
        
        # Общие сообщения
        "common.loading_error": "Жүктеу қатесі",
        "common.not_found": "табылмады",
        "common.error": "Қате",
    }
}


def get_i18n(lang: str = "ru") -> dict:
    """Получить словарь локализации для языка"""
    return LOCALES.get(lang, LOCALES["ru"])


def t(key: str, lang: str = "ru", **kwargs) -> str:
    """Перевести ключ с подстановкой параметров"""
    i18n = get_i18n(lang)
    text = i18n.get(key, key)
    
    # Подстановка параметров
    if kwargs:
        try:
            text = text.format(**kwargs)
        except:
            pass
    
    return text
