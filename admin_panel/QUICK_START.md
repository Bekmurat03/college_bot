# Быстрый старт Web Admin Panel

## Шаг 1: Установка зависимостей

```bash
pip install -r requirements.txt
```

## Шаг 2: Проверка настроек

Убедитесь, что файл `.env` в корне проекта содержит настройки БД:
```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=college_bot
DB_USER=postgres
DB_PASSWORD=ваш_пароль
```

## Шаг 3: Запуск Admin Panel

### Вариант А: Запуск обоих сервисов (рекомендуется)

```bash
python admin_panel/run.py
```

Выберите опцию **1** для запуска обоих сервисов одновременно.

### Вариант Б: Запуск по отдельности

**Backend** (в первом терминале):
```bash
python admin_panel/run_backend.py
```

**Frontend** (во втором терминале):
```bash
python admin_panel/run_frontend.py
```

### URL после запуска:

- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Frontend**: http://localhost:8501

## Шаг 5: Проверка подключения

В третьем терминале (опционально):
```bash
python admin_panel/check_api.py
```

## Структура

- **Backend (FastAPI)**: `admin_panel/backend/`
- **Frontend (Streamlit)**: `admin_panel/frontend/`
- **API Base URL**: http://localhost:8000 (можно изменить в `admin_panel/frontend/config.py`)

## Реализованный функционал

✅ **Пользователи**
- Просмотр всех пользователей
- Pending заявки
- Назначение/удаление ролей
- Блокировка/разблокировка

✅ **Группы**
- Просмотр всех групп
- Создание/редактирование/удаление
- Фильтрация

🚧 **В разработке**: Преподаватели, Студенты, Расписание, Архив
