#!/bin/bash

# Скрипт для исправления прав доступа к Docker

echo "🔧 Исправление прав доступа к Docker..."
echo ""

# Добавляем пользователя в группу docker
echo "1. Добавление пользователя в группу docker..."
sudo usermod -aG docker $USER

echo "✅ Пользователь добавлен в группу docker"
echo ""

# Проверяем группы
echo "2. Текущие группы пользователя:"
groups
echo ""

# Инструкции
echo "⚠️  ВАЖНО!"
echo ""
echo "Для применения изменений выполните ОДНО из действий:"
echo ""
echo "Вариант 1 (рекомендуется):"
echo "  exit"
echo "  # Затем зайдите снова по SSH"
echo ""
echo "Вариант 2:"
echo "  newgrp docker"
echo ""
echo "Вариант 3:"
echo "  sudo reboot"
echo ""
echo "После этого проверьте:"
echo "  docker ps"
echo "  ./deploy.sh start"
echo ""
