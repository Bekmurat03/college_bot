#!/bin/bash

# Скрипт для инициализации БД через Docker

echo "🔧 Инициализация базы данных..."
echo ""

# Проверяем .env
if [ ! -f .env ]; then
    echo "❌ Файл .env не найден!"
    echo "Создайте его: cp .env.example .env"
    exit 1
fi

echo "✅ Файл .env найден"
echo ""

# Загружаем переменные из .env
source .env

echo "📦 Запуск временного контейнера для инициализации БД..."
echo ""

# Запускаем временный контейнер Python
docker run --rm \
  --network host \
  -v $(pwd):/app \
  -w /app \
  -e DATABASE_URL="postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@localhost:5432/${POSTGRES_DB}" \
  python:3.11-slim \
  bash -c "
    echo '📥 Установка зависимостей...'
    pip install -q sqlalchemy asyncpg python-dotenv aiogram
    
    echo '🔨 Создание таблиц...'
    python init_db.py
    
    echo '✅ База данных инициализирована!'
  "

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Инициализация завершена успешно!"
    echo ""
    echo "Теперь запустите систему:"
    echo "  ./deploy.sh start"
else
    echo ""
    echo "❌ Ошибка при инициализации БД"
    exit 1
fi
