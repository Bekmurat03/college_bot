# 🎓 College Management System

Полнофункциональная система управления колледжем с Telegram ботом и Web Admin панелью.

## 🚀 Возможности

- **Telegram Bot** - интерфейс для преподавателей, кураторов, администрации
- **Web Admin Panel** - управление расписанием, студентами, отчётами
- **REST API** - FastAPI backend для интеграций
- **Многоязычность** - казахский и русский языки
- **Роли и права** - гибкая система доступа
- **Отчёты и аналитика** - посещаемость, нагрузка, замены
- **Архив семестров** - хранение истории

## 🛠 Технологии

- **Backend**: Python 3.11+, FastAPI, SQLAlchemy (async)
- **Bot**: aiogram 3.x
- **Web Admin**: Streamlit
- **Database**: PostgreSQL
- **Deployment**: Docker, Docker Compose, Nginx

## 📁 Структура проекта

```
college_system/
├── bot/                    # Telegram Bot
│   ├── handlers/          # Обработчики по ролям
│   ├── services/          # Бизнес-логика
│   ├── database/          # Модели БД
│   ├── keyboards/         # Клавиатуры
│   ├── locales/           # Переводы (kk/ru)
│   └── middlewares/       # i18n, role check
├── admin_panel/
│   ├── backend/           # FastAPI REST API
│   │   ├── services/      # Сервисы (users, groups, reports)
│   │   ├── schemas/       # Pydantic модели
│   │   └── main.py        # API endpoints
│   └── frontend/          # Streamlit Web Admin
│       ├── pages/         # Страницы (users, schedule, reports)
│       ├── components/    # UI компоненты
│       ├── assets/        # CSS, стили
│       └── utils/         # API клиент
├── nginx/                 # Nginx конфигурация
├── docker-compose.yml     # Docker оркестрация
├── deploy.sh              # Deployment скрипт
└── requirements.txt       # Python зависимости
```

## ⚡ Быстрый старт

### Локальная разработка

```bash
# 1. Клонируйте репозиторий
git clone https://github.com/yourusername/college_system.git
cd college_system

# 2. Создайте виртуальное окружение
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# 3. Установите зависимости
pip install -r requirements.txt

# 4. Настройте .env
cp .env.example .env
# Отредактируйте .env (BOT_TOKEN, DB_PASSWORD)

# 5. Инициализируйте БД
python init_db.py

# 6. Запустите компоненты
python run.py                                    # Telegram Bot
uvicorn admin_panel.backend.main:app --reload   # Backend API
streamlit run admin_panel/frontend/app.py       # Web Admin
```

### Production развёртывание

```bash
# 1. Установите Docker и Docker Compose
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# 2. Настройте .env
cp .env.example .env
nano .env

# 3. Запустите систему
chmod +x deploy.sh
./deploy.sh start
```

**📖 Полная инструкция**: см. [DEPLOYMENT.md](DEPLOYMENT.md)

## 👥 Роли и доступ

| Роль | Описание | Возможности |
|------|----------|-------------|
| **Teacher** | Преподаватель | Занятия, посещаемость, замены |
| **Curator** | Куратор группы | Студенты, отсутствия, больничные |
| **Deputy** | Зам. директора | Нагрузка, замены, расписание |
| **Admin** | Администрация | Группы, отсутствия, сводка |
| **System Admin** | Системный админ | Полный доступ, управление пользователями |

Пользователь может иметь несколько ролей и переключаться между ними.

## 🌍 Языки

- 🇰🇿 Казахский (kk) - по умолчанию
- 🇷🇺 Русский (ru) - автоопределение по Telegram

Переключение языка через кнопку в меню.

## 📱 Основные функции

### Telegram Bot

**Преподаватель**
- 📅 Расписание на сегодня/завтра
- ✅ Отметка посещаемости
- 🔄 Просмотр замен
- 📊 Статистика по занятиям

**Куратор**
- 👥 Список студентов группы
- 🏥 Управление больничными
- 📝 Добавление отсутствий
- 📈 Статистика группы

**Зам. директора**
- 📊 Нагрузка преподавателей
- 🔄 Управление заменами
- 📅 Полное расписание
- 📈 Аналитика

**Администрация**
- 🏫 Управление группами
- 📊 Сводка по колледжу
- 👥 Отсутствия студентов

### Web Admin Panel

- 👤 **Пользователи** - управление, роли, pending заявки
- 👥 **Группы** - создание, редактирование, удаление
- 👨‍🏫 **Преподаватели** - импорт из Excel, коды подключения
- 🎓 **Студенты** - импорт из Excel, управление
- 📅 **Расписание** - импорт, просмотр, очистка
- 📊 **Отчёты** - посещаемость, нагрузка, замены
- 📦 **Архив** - закрытие семестров, история

### REST API

- 🔌 **OpenAPI документация**: `/docs`
- 🔐 **Health check**: `/health`
- 📡 **Endpoints**: users, groups, teachers, students, schedule, reports

## 🎨 Особенности

- ✨ Современный UI с анимациями
- 📱 Адаптивный дизайн
- 🌙 Тёмная тема
- 📊 Экспорт отчётов в Excel
- 🔔 Автоматические уведомления
- 📦 Архивирование семестров
- 🔄 Система замен
- 📈 Аналитика в реальном времени

## 🔧 Управление

```bash
./deploy.sh start      # Запуск системы
./deploy.sh stop       # Остановка
./deploy.sh restart    # Перезапуск
./deploy.sh logs       # Просмотр логов
./deploy.sh backup     # Резервная копия БД
./deploy.sh status     # Статус системы
```

## 📚 Документация

- [DEPLOYMENT.md](DEPLOYMENT.md) - Production развёртывание
- [SETUP.md](SETUP.md) - Настройка и конфигурация
- [НАСТРОЙКА.md](НАСТРОЙКА.md) - Инструкция на русском

## 🔗 Ссылки

После запуска доступны:

- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Web Admin**: http://localhost:8501
- **Health Check**: http://localhost:8000/health

## 📝 Лицензия

MIT License

## 🤝 Поддержка

При возникновении проблем создайте issue в репозитории.

