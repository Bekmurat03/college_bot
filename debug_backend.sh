#!/bin/bash

echo "🔍 Диагностика Backend контейнера..."
echo ""

# Проверяем статус контейнеров
echo "📊 Статус контейнеров:"
docker ps -a | grep college
echo ""

# Проверяем логи backend
echo "📋 Логи Backend (последние 50 строк):"
docker logs college_backend --tail 50
echo ""

# Проверяем подключение к БД из хоста
echo "🔌 Проверка подключения к PostgreSQL:"
psql -U college_user -d college_db -h localhost -c "SELECT 1;" 2>&1
echo ""

# Проверяем переменные окружения
echo "🔧 Переменные окружения Backend:"
docker exec college_backend env | grep -E "(DATABASE_URL|SECRET_KEY|ENVIRONMENT)"
echo ""

# Пробуем подключиться к БД из контейнера
echo "🔌 Проверка подключения к БД из контейнера:"
docker exec college_backend python -c "
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine

async def test():
    try:
        engine = create_async_engine('postgresql+asyncpg://college_user:StrongPassword123@host.docker.internal:5432/college_db')
        async with engine.connect() as conn:
            print('✅ Подключение к БД успешно!')
        await engine.dispose()
    except Exception as e:
        print(f'❌ Ошибка подключения: {e}')

asyncio.run(test())
" 2>&1
echo ""

# Проверяем доступность host.docker.internal
echo "🌐 Проверка доступности host.docker.internal:"
docker exec college_backend ping -c 2 host.docker.internal 2>&1
echo ""

echo "✅ Диагностика завершена"
