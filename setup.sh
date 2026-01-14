#!/bin/bash

# ============================================
# 🚀 Универсальный скрипт установки и запуска
# College Management System
# ============================================

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info() { echo -e "${GREEN}[✓]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[!]${NC} $1"; }
log_error() { echo -e "${RED}[✗]${NC} $1"; }
log_step() { echo -e "${BLUE}[→]${NC} $1"; }

echo ""
echo "╔════════════════════════════════════════╗"
echo "║   College Management System Setup      ║"
echo "╚════════════════════════════════════════╝"
echo ""

# ============================================
# 1. Проверка Docker
# ============================================
log_step "Проверка Docker..."
if ! command -v docker &> /dev/null; then
    log_error "Docker не установлен!"
    exit 1
fi
if ! command -v docker-compose &> /dev/null; then
    log_error "Docker Compose не установлен!"
    exit 1
fi
log_info "Docker установлен"

# Проверка прав доступа к Docker
if ! docker ps &> /dev/null; then
    log_warn "Нет прав доступа к Docker"
    log_step "Добавление пользователя в группу docker..."
    sudo usermod -aG docker $USER
    log_warn "Перелогиньтесь и запустите скрипт снова!"
    log_warn "Выполните: exit, затем зайдите снова по SSH"
    exit 0
fi
log_info "Права доступа к Docker есть"

# ============================================
# 2. Проверка PostgreSQL
# ============================================
log_step "Проверка PostgreSQL..."
if ! command -v psql &> /dev/null; then
    log_error "PostgreSQL не установлен!"
    log_step "Установка PostgreSQL..."
    sudo apt update
    sudo apt install -y postgresql postgresql-contrib
fi

if ! sudo systemctl is-active --quiet postgresql; then
    log_step "Запуск PostgreSQL..."
    sudo systemctl start postgresql
    sudo systemctl enable postgresql
fi
log_info "PostgreSQL запущен"

# ============================================
# 3. Настройка .env
# ============================================
log_step "Настройка .env файла..."

if [ ! -f .env ]; then
    log_step "Создание .env из примера..."
    cp .env.example .env
    
    # Генерация SECRET_KEY
    SECRET_KEY=$(openssl rand -hex 32)
    sed -i "s/SECRET_KEY=.*/SECRET_KEY=${SECRET_KEY}/" .env
    
    log_warn "Отредактируйте .env файл:"
    log_warn "  nano .env"
    log_warn "Укажите BOT_TOKEN от @BotFather"
    log_warn ""
    log_warn "После редактирования запустите скрипт снова:"
    log_warn "  ./setup.sh"
    exit 0
fi

# Проверка BOT_TOKEN
source .env
if [ -z "$BOT_TOKEN" ] || [ "$BOT_TOKEN" = "YOUR_BOT_TOKEN_HERE" ]; then
    log_error "BOT_TOKEN не настроен в .env!"
    log_warn "Отредактируйте .env:"
    log_warn "  nano .env"
    log_warn "Укажите BOT_TOKEN от @BotFather"
    exit 1
fi

log_info ".env файл настроен"

# ============================================
# 4. Создание БД (если не существует)
# ============================================
log_step "Проверка базы данных..."

DB_EXISTS=$(sudo -u postgres psql -tAc "SELECT 1 FROM pg_database WHERE datname='${POSTGRES_DB:-college_db}'")

if [ "$DB_EXISTS" != "1" ]; then
    log_step "Создание базы данных ${POSTGRES_DB:-college_db}..."
    sudo -u postgres psql <<EOF
CREATE DATABASE ${POSTGRES_DB:-college_db};
CREATE USER ${POSTGRES_USER:-college_user} WITH PASSWORD '${POSTGRES_PASSWORD}';
GRANT ALL PRIVILEGES ON DATABASE ${POSTGRES_DB:-college_db} TO ${POSTGRES_USER:-college_user};
\c ${POSTGRES_DB:-college_db}
GRANT ALL ON SCHEMA public TO ${POSTGRES_USER:-college_user};
EOF
    log_info "База данных создана"
else
    log_info "База данных уже существует"
fi

# ============================================
# 5. Инициализация таблиц БД
# ============================================
log_step "Проверка таблиц в БД..."

TABLE_EXISTS=$(PGPASSWORD=${POSTGRES_PASSWORD} psql -U ${POSTGRES_USER:-college_user} -d ${POSTGRES_DB:-college_db} -h localhost -tAc "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='public' AND table_name='users';" 2>/dev/null || echo "0")

if [ "$TABLE_EXISTS" = "0" ]; then
    log_step "Инициализация таблиц БД..."
    
    docker run --rm \
      --network host \
      -v $(pwd):/app \
      -w /app \
      -e DATABASE_URL="postgresql+asyncpg://${POSTGRES_USER:-college_user}:${POSTGRES_PASSWORD}@localhost:5432/${POSTGRES_DB:-college_db}" \
      python:3.11-slim \
      bash -c "
        pip install -q sqlalchemy asyncpg python-dotenv aiogram > /dev/null 2>&1
        python init_db.py
      " 2>&1 | grep -v "WARNING"
    
    if [ $? -eq 0 ]; then
        log_info "Таблицы созданы"
    else
        log_error "Ошибка при создании таблиц"
        exit 1
    fi
else
    log_info "Таблицы уже существуют"
fi

# ============================================
# 6. Остановка старых контейнеров
# ============================================
log_step "Остановка старых контейнеров..."
docker-compose down 2>/dev/null || true
log_info "Старые контейнеры остановлены"

# ============================================
# 7. Сборка и запуск контейнеров
# ============================================
log_step "Сборка Docker образов..."
docker-compose build --quiet

log_step "Запуск контейнеров..."
docker-compose up -d

# ============================================
# 8. Ожидание запуска
# ============================================
log_step "Ожидание запуска сервисов (40 секунд)..."
sleep 10
echo -n "  "
for i in {1..30}; do
    echo -n "."
    sleep 1
done
echo ""

# ============================================
# 9. Проверка статуса
# ============================================
log_step "Проверка статуса контейнеров..."
echo ""
docker-compose ps
echo ""

# Проверка backend
log_step "Проверка Backend API..."
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    log_info "Backend API работает: http://localhost:8000"
else
    log_warn "Backend API не отвечает, проверьте логи:"
    log_warn "  docker logs college_backend"
fi

# Проверка web admin
log_step "Проверка Web Admin..."
if curl -s http://localhost:8501/_stcore/health > /dev/null 2>&1; then
    log_info "Web Admin работает: http://localhost:8501"
else
    log_warn "Web Admin не отвечает, проверьте логи:"
    log_warn "  docker logs college_webadmin"
fi

# Проверка telegram bot
log_step "Проверка Telegram Bot..."
if docker ps | grep -q college_telegram_bot; then
    log_info "Telegram Bot запущен"
else
    log_warn "Telegram Bot не запущен, проверьте логи:"
    log_warn "  docker logs college_telegram_bot"
fi

# ============================================
# 10. Итоги
# ============================================
echo ""
echo "╔════════════════════════════════════════╗"
echo "║          Установка завершена!          ║"
echo "╚════════════════════════════════════════╝"
echo ""
log_info "Система запущена!"
echo ""
echo "📱 Доступ к системе:"
echo "  • Backend API:  http://localhost:8000/docs"
echo "  • Web Admin:    http://localhost:8501"
echo "  • Telegram Bot: работает автоматически"
echo ""
echo "🔧 Полезные команды:"
echo "  • Логи:         docker-compose logs -f"
echo "  • Остановить:   docker-compose down"
echo "  • Перезапуск:   docker-compose restart"
echo "  • Статус:       docker-compose ps"
echo ""
echo "📚 Следующие шаги:"
echo "  1. Создайте администратора:"
echo "     docker exec -it college_backend python /app/add_admin.py"
echo ""
echo "  2. Откройте Web Admin: http://localhost:8501"
echo ""
echo "  3. Загрузите данные (преподаватели, студенты, расписание)"
echo ""
log_info "Готово! 🎉"
echo ""
