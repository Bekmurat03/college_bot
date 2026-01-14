# 🚀 Быстрый старт с Docker

## ✅ Что уже готово

- Docker установлен
- PostgreSQL установлен и настроен
- База данных `college_db` создана
- Пользователь `college_user` создан

## 📝 Шаги для запуска

### 1. Настройте .env файл

```bash
cd ~/college_bot

# Создайте .env из примера
cp .env.example .env

# Отредактируйте .env
nano .env
```

**Вставьте следующее:**

```bash
# Database (ваша установленная PostgreSQL)
POSTGRES_DB=college_db
POSTGRES_USER=college_user
POSTGRES_PASSWORD=StrongPassword123

# Telegram Bot (получите токен у @BotFather)
BOT_TOKEN=YOUR_BOT_TOKEN_HERE

# Backend API (сгенерируйте секретный ключ)
SECRET_KEY=your_secret_key_here_use_openssl_rand_hex_32
API_BASE_URL=http://backend:8000

# Domains (для nginx)
API_DOMAIN=api.yourdomain.com
ADMIN_DOMAIN=admin.yourdomain.com

# Environment
ENVIRONMENT=production
```

**Генерация SECRET_KEY:**
```bash
openssl rand -hex 32
# Скопируйте результат в SECRET_KEY
```

### 2. Инициализируйте БД через Docker

```bash
# Дайте права на deploy.sh
chmod +x deploy.sh

# Инициализация БД (временный контейнер)
docker run --rm \
  --network host \
  -v $(pwd):/app \
  -w /app \
  python:3.11-slim \
  bash -c "pip install -q sqlalchemy asyncpg python-dotenv && python init_db.py"
```

### 3. Запустите систему

```bash
./deploy.sh start
```

### 4. Проверьте статус

```bash
# Статус контейнеров
docker ps

# Должны быть запущены:
# - college_backend
# - college_telegram_bot
# - college_webadmin
# - college_nginx

# Проверка логов
./deploy.sh logs

# Проверка конкретного сервиса
./deploy.sh logs backend
./deploy.sh logs telegram_bot
```

### 5. Проверьте работу

```bash
# Backend API
curl http://localhost:8000/health
# Ответ: {"status":"ok","service":"backend"}

# API Docs
curl http://localhost:8000/docs

# Web Admin
curl http://localhost:8501/_stcore/health
```

## 🎯 Доступ к системе

После запуска:

- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Web Admin**: http://localhost:8501
- **Telegram Bot**: работает автоматически

## 🔧 Полезные команды

```bash
# Остановить систему
./deploy.sh stop

# Перезапустить
./deploy.sh restart

# Просмотр логов
./deploy.sh logs

# Статус
./deploy.sh status

# Резервная копия БД
./deploy.sh backup

# Вход в контейнер
docker exec -it college_backend bash
docker exec -it college_telegram_bot bash
```

## 🐛 Troubleshooting

### Проблема: "Permission denied" для deploy.sh

```bash
chmod +x deploy.sh
chmod +x fix_docker.sh
```

### Проблема: Контейнер не запускается

```bash
# Проверьте логи
docker logs college_backend
docker logs college_telegram_bot

# Пересоберите контейнер
docker-compose up -d --build backend
```

### Проблема: Не подключается к БД

```bash
# Проверьте PostgreSQL
sudo systemctl status postgresql

# Проверьте подключение
psql -U college_user -d college_db -h localhost
# Пароль: StrongPassword123

# Проверьте из контейнера
docker exec -it college_backend bash
# Внутри контейнера:
apt-get update && apt-get install -y postgresql-client
psql -U college_user -d college_db -h host.docker.internal
```

### Проблема: Порт уже занят

```bash
# Проверьте какие порты заняты
sudo netstat -tulpn | grep -E ':(8000|8501|80|443)'

# Остановите конфликтующие сервисы
sudo systemctl stop nginx  # если установлен
```

## ✅ Готово!

Система запущена и готова к использованию!

Следующие шаги:
1. Создайте администратора: `python add_admin.py`
2. Загрузите данные через Web Admin
3. Настройте SSL сертификаты (см. DEPLOYMENT.md)
