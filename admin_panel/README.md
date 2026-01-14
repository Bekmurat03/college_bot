# Web Admin Panel для колледжа

Web-панель администратора для управления системой колледжа.

## Структура проекта

```
admin_panel/
├── backend/          # FastAPI REST API
│   ├── main.py       # Главный файл FastAPI
│   ├── database.py   # Подключение к БД
│   ├── models.py     # Импорт моделей из основного проекта
│   ├── schemas.py    # Pydantic схемы
│   └── services/     # Бизнес-логика
│       ├── users_service.py
│       └── groups_service.py
│
└── frontend/         # Streamlit UI
    ├── app.py        # Главное приложение
    ├── config.py     # Конфигурация
    ├── utils.py      # Утилиты для работы с API
    └── pages/        # Страницы интерфейса
        ├── users.py
        ├── groups.py
        ├── teachers.py
        ├── students.py
        ├── schedule.py
        └── archive.py
```

## Технологии

- **Backend**: FastAPI, SQLAlchemy (async), PostgreSQL
- **Frontend**: Streamlit
- **База данных**: Та же PostgreSQL, что используется Telegram-ботом

## Установка

1. Убедитесь, что установлены все зависимости из `requirements.txt`:
```bash
pip install -r requirements.txt
```

2. Убедитесь, что файл `.env` настроен (используется тот же, что и для бота):
```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=college_bot
DB_USER=postgres
DB_PASSWORD=ваш_пароль
```

## Запуск

### Быстрый запуск (рекомендуется)

Запустить оба сервиса одновременно:
```bash
python admin_panel/run.py
```

Скрипт предложит выбрать режим:
- **1** - Запустить оба сервиса (Backend + Frontend) - рекомендуется
- **2** - Только Backend (FastAPI)
- **3** - Только Frontend (Streamlit)

### Запуск по отдельности

#### Backend (FastAPI)

В одном терминале:
```bash
python admin_panel/run_backend.py
```

Или напрямую:
```bash
cd admin_panel/backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Backend будет доступен по адресу: http://localhost:8000
API документация: http://localhost:8000/docs

#### Frontend (Streamlit)

В другом терминале:
```bash
python admin_panel/run_frontend.py
```

Или напрямую:
```bash
streamlit run admin_panel/frontend/app.py --server.port 8501
```

Frontend будет доступен по адресу: http://localhost:8501

## Функционал

### ✅ Реализовано

1. **Пользователи**
   - Просмотр всех пользователей
   - Просмотр pending заявок (без ролей)
   - Назначение/удаление ролей
   - Блокировка/разблокировка пользователей
   - Фильтрация по ролям и статусу

2. **Группы**
   - Просмотр всех групп
   - Создание новых групп
   - Редактирование групп
   - Удаление групп (с проверкой наличия студентов)
   - Фильтрация по специальности, году, форме обучения

### 🚧 В разработке

3. **Преподаватели** - таблица, загрузка Excel, редактирование, Telegram ID
4. **Студенты** - таблица, фильтр по группам, Excel-импорт
5. **Расписание** - Excel-импорт, обновление
6. **Архив** - закрытие семестра, архивирование групп и занятий

## API Endpoints

### Users
- `GET /api/users` - Получить всех пользователей
- `GET /api/users/pending` - Получить pending заявки
- `GET /api/users/{telegram_id}` - Получить пользователя
- `POST /api/users` - Создать пользователя
- `PUT /api/users/{telegram_id}` - Обновить пользователя
- `POST /api/users/assign-role` - Назначить роль
- `POST /api/users/remove-role` - Удалить роль
- `POST /api/users/{telegram_id}/toggle-active` - Блокировка/разблокировка

### Groups
- `GET /api/groups` - Получить все группы
- `GET /api/groups/{group_id}` - Получить группу
- `POST /api/groups` - Создать группу
- `PUT /api/groups/{group_id}` - Обновить группу
- `DELETE /api/groups/{group_id}` - Удалить группу

## Примечания

- Backend и Frontend должны работать одновременно
- Backend использует ту же БД, что и Telegram-бот
- Все изменения в БД видны и в боте, и в админ-панели
- В продакшене нужно настроить CORS для конкретных доменов
