#!/bin/bash

# Production Deployment Script for College System
# Usage: ./deploy.sh [start|stop|restart|logs|backup]

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if .env exists
check_env() {
    if [ ! -f .env ]; then
        log_error ".env file not found!"
        log_info "Copy .env.example to .env and configure it:"
        log_info "cp .env.example .env"
        exit 1
    fi
}

# Check if Docker is installed
check_docker() {
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed!"
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose is not installed!"
        exit 1
    fi
}

# Start services
start_services() {
    log_info "Starting College System..."
    check_env
    check_docker
    
    # Create necessary directories
    mkdir -p logs/backend logs/bot logs/webadmin backups
    
    # Build and start containers
    docker-compose up -d --build
    
    log_info "Waiting for services to be healthy..."
    sleep 10
    
    # Check service status
    docker-compose ps
    
    log_info "College System started successfully!"
    log_info "Backend API: http://localhost:8000"
    log_info "Web Admin: http://localhost:8501"
    log_info "API Docs: http://localhost:8000/docs"
}

# Stop services
stop_services() {
    log_info "Stopping College System..."
    docker-compose down
    log_info "College System stopped."
}

# Restart services
restart_services() {
    log_info "Restarting College System..."
    stop_services
    start_services
}

# Show logs
show_logs() {
    SERVICE=${2:-}
    if [ -z "$SERVICE" ]; then
        docker-compose logs -f --tail=100
    else
        docker-compose logs -f --tail=100 $SERVICE
    fi
}

# Backup database
backup_database() {
    log_info "Creating database backup..."
    
    BACKUP_DIR="./backups"
    BACKUP_FILE="$BACKUP_DIR/college_db_$(date +%Y%m%d_%H%M%S).sql"
    
    mkdir -p $BACKUP_DIR
    
    docker-compose exec -T postgres pg_dump -U postgres college_bot > $BACKUP_FILE
    
    if [ $? -eq 0 ]; then
        log_info "Backup created: $BACKUP_FILE"
        
        # Compress backup
        gzip $BACKUP_FILE
        log_info "Backup compressed: ${BACKUP_FILE}.gz"
        
        # Keep only last 7 backups
        ls -t $BACKUP_DIR/*.gz | tail -n +8 | xargs -r rm
        log_info "Old backups cleaned up (keeping last 7)"
    else
        log_error "Backup failed!"
        exit 1
    fi
}

# Restore database
restore_database() {
    BACKUP_FILE=$2
    
    if [ -z "$BACKUP_FILE" ]; then
        log_error "Please specify backup file!"
        log_info "Usage: ./deploy.sh restore <backup_file>"
        exit 1
    fi
    
    if [ ! -f "$BACKUP_FILE" ]; then
        log_error "Backup file not found: $BACKUP_FILE"
        exit 1
    fi
    
    log_warn "This will restore database from: $BACKUP_FILE"
    read -p "Are you sure? (yes/no): " confirm
    
    if [ "$confirm" != "yes" ]; then
        log_info "Restore cancelled."
        exit 0
    fi
    
    log_info "Restoring database..."
    
    # Decompress if needed
    if [[ $BACKUP_FILE == *.gz ]]; then
        gunzip -c $BACKUP_FILE | docker-compose exec -T postgres psql -U postgres college_bot
    else
        docker-compose exec -T postgres psql -U postgres college_bot < $BACKUP_FILE
    fi
    
    if [ $? -eq 0 ]; then
        log_info "Database restored successfully!"
    else
        log_error "Restore failed!"
        exit 1
    fi
}

# Update system
update_system() {
    log_info "Updating College System..."
    
    # Pull latest code
    git pull
    
    # Rebuild and restart
    docker-compose up -d --build
    
    log_info "System updated successfully!"
}

# Show system status
show_status() {
    log_info "College System Status:"
    echo ""
    docker-compose ps
    echo ""
    log_info "Disk usage:"
    docker system df
}

# Main script
case "$1" in
    start)
        start_services
        ;;
    stop)
        stop_services
        ;;
    restart)
        restart_services
        ;;
    logs)
        show_logs $@
        ;;
    backup)
        backup_database
        ;;
    restore)
        restore_database $@
        ;;
    update)
        update_system
        ;;
    status)
        show_status
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|logs|backup|restore|update|status}"
        echo ""
        echo "Commands:"
        echo "  start    - Start all services"
        echo "  stop     - Stop all services"
        echo "  restart  - Restart all services"
        echo "  logs     - Show logs (optional: specify service name)"
        echo "  backup   - Create database backup"
        echo "  restore  - Restore database from backup"
        echo "  update   - Update system from git and rebuild"
        echo "  status   - Show system status"
        exit 1
        ;;
esac

exit 0
