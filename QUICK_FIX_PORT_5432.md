# 🔧 Исправление: Порт 5432 уже занят

## Проблема
```
ERROR: for postgres  Cannot start service postgres: 
failed to bind host port for 0.0.0.0:5432:172.18.0.2:5432/tcp: 
address already in use
```

## Причина
У вас уже установлен PostgreSQL на сервере (порт 5432 занят).

## ✅ Решение (уже применено)

Я обновил `docker-compose.yml` чтобы использовать вашу установленную PostgreSQL вместо контейнера.

### Что изменилось:
- ❌ PostgreSQL контейнер закомментирован
- ✅ Backend и Bot подключаются к `host.docker.internal:5432`
- ✅ Используются ваши данные: `college_db`, `college_user`, `StrongPassword123`

## 🚀 Запуск системы

### 1. Обновите .env файл

```bash
nano .env
```

Убедитесь что указаны правильные данные:

```bash
# Database (ваша установленная PostgreSQL)
POSTGRES_DB=college_db
POSTGRES_USER=college_user
POSTGRES_PASSWORD=StrongPassword123

# Telegram Bot
BOT_TOKEN=ваш_токен_от_BotFather

# Backend API
SECRET_KEY=$(openssl rand -hex 32)
API_BASE_URL=http://backend:8000

# Environment
ENVIRONMENT=production
```

### 2. Инициализируйте БД

```bash
# Установите Python зависимости
pip3 install -r requirements.txt

# Инициализируйте таблицы
python3 init_db.py
```

### 3. Запустите систему

```bash
./deploy.sh start
```

### 4. Проверьте статус

```bash
./deploy.sh status
docker ps
```

Должны быть запущены:
- ✅ college_backend
- ✅ college_telegram_bot
- ✅ college_webadmin
- ✅ college_nginx

## 🔍 Проверка подключения к БД

```bash
# Проверка из контейнера backend
docker exec -it college_backend python -c "
from sqlalchemy import create_engine
engine = create_engine('postgresql://college_user:StrongPassword123@host.docker.internal:5432/college_db')
conn = engine.connect()
print('✅ Подключение к БД успешно!')
conn.close()
"
```

## 📊 Проверка работы

```bash
# Health check
curl http://localhost:8000/health

# API Docs
curl http://localhost:8000/docs

# Web Admin
curl http://localhost:8501/_stcore/health

# Логи
./deploy.sh logs backend
./deploy.sh logs telegram_bot
```

## ⚠️ Альтернатива: Использовать PostgreSQL в контейнере

Если хотите использовать PostgreSQL в контейнере:

```bash
# 1. Остановите установленный PostgreSQL
sudo systemctl stop postgresql
sudo systemctl disable postgresql

# 2. Раскомментируйте postgres в docker-compose.yml
nano docker-compose.yml
# Раскомментируйте секцию postgres

# 3. Обновите DATABASE_URL в backend и telegram_bot
# Замените host.docker.internal на postgres

# 4. Запустите
./deploy.sh start
```

## ✅ Готово!

Система теперь использует вашу установленную PostgreSQL и должна запуститься без ошибок.
