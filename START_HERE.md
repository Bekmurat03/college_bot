# 🚀 НАЧНИТЕ ЗДЕСЬ

## Быстрый запуск за 5 минут

### 1️⃣ Настройте .env

```bash
cd ~/college_bot
cp .env.example .env
nano .env
```

**Измените эти строки:**

```bash
# Ваш токен от @BotFather в Telegram
BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz

# Сгенерируйте секретный ключ
SECRET_KEY=$(openssl rand -hex 32)
```

Сохраните: `Ctrl+O`, `Enter`, `Ctrl+X`

### 2️⃣ Дайте права на скрипты

```bash
chmod +x deploy.sh
chmod +x init_db_docker.sh
```

### 3️⃣ Инициализируйте БД

```bash
./init_db_docker.sh
```

### 4️⃣ Запустите систему

```bash
./deploy.sh start
```

### 5️⃣ Проверьте работу

```bash
# Статус контейнеров
docker ps

# Проверка API
curl http://localhost:8000/health

# Логи
./deploy.sh logs
```

## ✅ Готово!

Система запущена:
- 🌐 **Backend API**: http://localhost:8000/docs
- 💻 **Web Admin**: http://localhost:8501
- 🤖 **Telegram Bot**: работает

## 📚 Дополнительно

- **Создать админа**: см. `add_admin.py`
- **Полная документация**: см. `DEPLOYMENT.md`
- **Проблемы**: см. `QUICK_START_DOCKER.md`

## 🆘 Если что-то не работает

```bash
# Проверьте логи
./deploy.sh logs backend
./deploy.sh logs telegram_bot

# Перезапустите
./deploy.sh restart

# Остановите
./deploy.sh stop
```
