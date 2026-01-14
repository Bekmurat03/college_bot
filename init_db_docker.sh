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
export $(cat .env | grep -v '^#' | xargs)

echo "📊 Параметры подключения:"
echo "  База данных: ${POSTGRES_DB}"
echo "  Пользователь: ${POSTGRES_USER}"
echo "  Хост: localhost:5432"
echo ""

# Проверяем подключение к БД
echo "🔌 Проверка подключения к PostgreSQL..."
if PGPASSWORD=${POSTGRES_PASSWORD} psql -U ${POSTGRES_USER} -d ${POSTGRES_DB} -h localhost -c "SELECT 1;" > /dev/null 2>&1; then
    echo "✅ Подключение к БД успешно"
else
    echo "❌ Не удалось подключиться к БД"
    echo "Проверьте что PostgreSQL запущен:"
    echo "  sudo systemctl status postgresql"
    exit 1
fi
echo ""

echo "📦 Запуск временного контейнера для инициализации БД..."
echo ""

# Запускаем временный контейнер Python
docker run --rm \
  --network host \
  -v $(pwd):/app \
  -w /app \
  -e DATABASE_URL="postgresql+asyncpg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@localhost:5432/${POSTGRES_DB}" \
  python:3.11-slim \
  bash -c "
    echo '📥 Установка зависимостей...'
    pip install -q sqlalchemy asyncpg python-dotenv aiogram
    
    echo '🔨 Создание таблиц...'
    python init_db.py
    
    if [ \$? -eq 0 ]; then
        echo '✅ Таблицы созданы успешно!'
    else
        echo '❌ Ошибка при создании таблиц'
        exit 1
    fi
  "

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Инициализация завершена успешно!"
    echo ""
    echo "📋 Следующие шаги:"
    echo "  1. Запустите систему: ./deploy.sh start"
    echo "  2. Проверьте статус: docker ps"
    echo "  3. Проверьте логи: ./deploy.sh logs"
else
    echo ""
    echo "❌ Ошибка при инициализации БД"
    exit 1
fi
