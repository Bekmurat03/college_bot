# 🚀 Production Deployment Guide

Полное руководство по развёртыванию College System в production.

## 📋 Содержание

- [Требования](#требования)
- [Быстрый старт](#быстрый-старт)
- [Настройка окружения](#настройка-окружения)
- [SSL сертификаты](#ssl-сертификаты)
- [Управление системой](#управление-системой)
- [Мониторинг](#мониторинг)
- [Резервное копирование](#резервное-копирование)
- [Обновление](#обновление)
- [Troubleshooting](#troubleshooting)

---

## 🔧 Требования

### Сервер
- Ubuntu 20.04+ / Debian 11+ / CentOS 8+
- Минимум 2 CPU cores
- Минимум 4GB RAM
- Минимум 20GB свободного места

### Софт
- Docker 20.10+
- Docker Compose 2.0+
- Git

### Домены
- `api.yourdomain.com` - для Backend API
- `admin.yourdomain.com` - для Web Admin Panel

---

## ⚡ Быстрый старт

### 1. Установка Docker

```bash
# Ubuntu/Debian
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Добавляем пользователя в группу docker
sudo usermod -aG docker $USER

# ВАЖНО: Перелогиньтесь для применения изменений!
# Выйдите из SSH и зайдите снова, или выполните:
newgrp docker

# Проверка доступа
docker ps

# Установка Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Проверка версий
docker --version
docker-compose --version
```

**⚠️ ВАЖНО**: После `usermod -aG docker` нужно перелогиниться! Иначе будет ошибка `Permission denied`.

### 2. Клонирование проекта

```bash
git clone https://github.com/yourusername/college_system.git
cd college_system
```

### 3. Настройка окружения

```bash
# Копируем пример конфигурации
cp .env.example .env

# Редактируем .env
nano .env
```

### 4. Запуск системы

```bash
# Делаем скрипт исполняемым
chmod +x deploy.sh

# Запускаем все сервисы
./deploy.sh start
```

---

## ⚙️ Настройка окружения

### Файл .env

Откройте `.env` и настройте следующие параметры:

```bash
# Database
POSTGRES_DB=college_bot
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_secure_password_here  # ⚠️ ОБЯЗАТЕЛЬНО ИЗМЕНИТЕ!

# Telegram Bot
BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz  # Получите у @BotFather

# Backend API
SECRET_KEY=generate_random_string_here  # Сгенерируйте: openssl rand -hex 32
API_BASE_URL=http://backend:8000

# Domains (для nginx)
API_DOMAIN=api.yourdomain.com
ADMIN_DOMAIN=admin.yourdomain.com

# Environment
ENVIRONMENT=production
```

### Генерация SECRET_KEY

```bash
openssl rand -hex 32
```

---

## 🔒 SSL сертификаты

### Вариант 1: Let's Encrypt (рекомендуется)

```bash
# Установка certbot
sudo apt install certbot

# Получение сертификатов
sudo certbot certonly --standalone -d api.yourdomain.com
sudo certbot certonly --standalone -d admin.yourdomain.com

# Копирование сертификатов
sudo mkdir -p nginx/ssl
sudo cp /etc/letsencrypt/live/api.yourdomain.com/fullchain.pem nginx/ssl/
sudo cp /etc/letsencrypt/live/api.yourdomain.com/privkey.pem nginx/ssl/
sudo chown -R $USER:$USER nginx/ssl
```

### Вариант 2: Самоподписанные (для тестирования)

```bash
mkdir -p nginx/ssl
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout nginx/ssl/privkey.pem \
  -out nginx/ssl/fullchain.pem \
  -subj "/CN=yourdomain.com"
```

### Автообновление Let's Encrypt

```bash
# Добавьте в crontab
sudo crontab -e

# Добавьте строку:
0 0 1 * * certbot renew --quiet && cp /etc/letsencrypt/live/*/fullchain.pem /path/to/nginx/ssl/ && cp /etc/letsencrypt/live/*/privkey.pem /path/to/nginx/ssl/ && docker-compose restart nginx
```

---

## 🎮 Управление системой

### Команды deploy.sh

```bash
# Запуск всех сервисов
./deploy.sh start

# Остановка всех сервисов
./deploy.sh stop

# Перезапуск всех сервисов
./deploy.sh restart

# Просмотр логов всех сервисов
./deploy.sh logs

# Просмотр логов конкретного сервиса
./deploy.sh logs backend
./deploy.sh logs telegram_bot
./deploy.sh logs web_admin

# Создание резервной копии БД
./deploy.sh backup

# Восстановление из резервной копии
./deploy.sh restore backups/college_db_20260114_120000.sql.gz

# Обновление системы
./deploy.sh update

# Статус системы
./deploy.sh status
```

### Прямые команды Docker

```bash
# Просмотр запущенных контейнеров
docker-compose ps

# Просмотр логов
docker-compose logs -f backend
docker-compose logs -f telegram_bot
docker-compose logs -f web_admin

# Перезапуск отдельного сервиса
docker-compose restart backend

# Вход в контейнер
docker-compose exec backend bash
docker-compose exec postgres psql -U postgres college_bot

# Просмотр использования ресурсов
docker stats
```

---

## 📊 Мониторинг

### Проверка здоровья сервисов

```bash
# Backend API
curl http://localhost:8000/health
# Ответ: {"status":"ok","service":"backend"}

# Web Admin
curl http://localhost:8501/_stcore/health

# PostgreSQL
docker-compose exec postgres pg_isready -U postgres
```

### Логи

Логи сохраняются в директориях:
- `logs/backend/` - логи Backend API
- `logs/bot/` - логи Telegram бота
- `logs/webadmin/` - логи Web Admin
- `nginx/logs/` - логи Nginx

```bash
# Просмотр логов
tail -f logs/backend/*.log
tail -f logs/bot/*.log
tail -f nginx/logs/backend_error.log
```

### Мониторинг ресурсов

```bash
# Использование CPU/RAM контейнерами
docker stats

# Использование диска
df -h
docker system df

# Очистка неиспользуемых образов
docker system prune -a
```

---

## 💾 Резервное копирование

### Автоматический бэкап

```bash
# Создание бэкапа
./deploy.sh backup
```

Бэкапы сохраняются в `backups/` с именем `college_db_YYYYMMDD_HHMMSS.sql.gz`

### Настройка автоматического бэкапа

```bash
# Добавьте в crontab
crontab -e

# Ежедневный бэкап в 3:00
0 3 * * * cd /path/to/college_system && ./deploy.sh backup
```

### Восстановление из бэкапа

```bash
# Список бэкапов
ls -lh backups/

# Восстановление
./deploy.sh restore backups/college_db_20260114_030000.sql.gz
```

### Ручной бэкап

```bash
# Экспорт БД
docker-compose exec -T postgres pg_dump -U postgres college_bot > backup.sql

# Импорт БД
docker-compose exec -T postgres psql -U postgres college_bot < backup.sql
```

---

## 🔄 Обновление

### Обновление кода

```bash
# Автоматическое обновление
./deploy.sh update

# Или вручную:
git pull
docker-compose up -d --build
```

### Миграции БД

```bash
# Запуск миграций
docker-compose exec backend python migrate.py
```

### Откат к предыдущей версии

```bash
# Остановка системы
./deploy.sh stop

# Откат кода
git checkout <previous_commit>

# Восстановление БД из бэкапа
./deploy.sh restore backups/college_db_before_update.sql.gz

# Запуск
./deploy.sh start
```

---

## 🔍 Troubleshooting

### Проблема: Permission denied при запуске Docker

```bash
# Ошибка:
# PermissionError: [Errno 13] Permission denied
# Error while fetching server API version

# Решение:
sudo usermod -aG docker $USER

# Перелогиньтесь!
exit
# Зайдите снова по SSH

# Или обновите группу:
newgrp docker

# Проверка:
docker ps  # Должно работать без sudo
```

### Проблема: Контейнер не запускается

```bash
# Проверка логов
docker-compose logs <service_name>

# Проверка статуса
docker-compose ps

# Пересборка контейнера
docker-compose up -d --build <service_name>
```

### Проблема: База данных недоступна

```bash
# Проверка PostgreSQL
docker-compose exec postgres pg_isready -U postgres

# Проверка подключения
docker-compose exec postgres psql -U postgres -c "SELECT 1"

# Перезапуск БД
docker-compose restart postgres
```

### Проблема: Telegram бот не отвечает

```bash
# Проверка логов бота
docker-compose logs telegram_bot

# Проверка токена
docker-compose exec telegram_bot env | grep BOT_TOKEN

# Перезапуск бота
docker-compose restart telegram_bot
```

### Проблема: Nginx 502 Bad Gateway

```bash
# Проверка backend
curl http://localhost:8000/health

# Проверка логов nginx
tail -f nginx/logs/backend_error.log

# Проверка конфигурации nginx
docker-compose exec nginx nginx -t

# Перезапуск nginx
docker-compose restart nginx
```

### Проблема: Нехватка места на диске

```bash
# Проверка использования
df -h
docker system df

# Очистка старых образов
docker system prune -a

# Очистка старых бэкапов (оставить последние 7)
ls -t backups/*.gz | tail -n +8 | xargs rm
```

### Проблема: Высокое использование RAM

```bash
# Проверка использования
docker stats

# Ограничение памяти для контейнера (в docker-compose.yml)
services:
  backend:
    mem_limit: 1g
    mem_reservation: 512m
```

---

## 📝 Полезные ссылки

После запуска системы доступны:

- **Backend API**: `https://api.yourdomain.com`
- **API Docs**: `https://api.yourdomain.com/docs`
- **Web Admin**: `https://admin.yourdomain.com`
- **Health Check**: `https://api.yourdomain.com/health`

---

## 🆘 Поддержка

При возникновении проблем:

1. Проверьте логи: `./deploy.sh logs`
2. Проверьте статус: `./deploy.sh status`
3. Проверьте конфигурацию `.env`
4. Проверьте SSL сертификаты
5. Создайте issue в репозитории

---

## ✅ Чеклист после установки

- [ ] Изменён `POSTGRES_PASSWORD` в `.env`
- [ ] Сгенерирован `SECRET_KEY` в `.env`
- [ ] Настроен `BOT_TOKEN` в `.env`
- [ ] Настроены домены в `.env`
- [ ] Получены SSL сертификаты
- [ ] Система запущена: `./deploy.sh start`
- [ ] Проверен health check: `curl https://api.yourdomain.com/health`
- [ ] Настроен автоматический бэкап
- [ ] Настроено автообновление SSL
- [ ] Telegram бот отвечает на команды
- [ ] Web Admin доступен и работает

---

**Система готова к использованию! 🎉**
