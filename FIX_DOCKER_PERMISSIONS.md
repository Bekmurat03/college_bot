# 🔧 Исправление прав доступа к Docker

## Проблема
```
PermissionError: [Errno 13] Permission denied
Error while fetching server API version
```

## Решение

### 1. Добавьте пользователя в группу docker

```bash
sudo usermod -aG docker $USER
```

### 2. Примените изменения группы

**Вариант A: Перелогиньтесь (рекомендуется)**
```bash
# Выйдите из SSH и зайдите снова
exit
# Затем снова подключитесь по SSH
```

**Вариант B: Обновите группу в текущей сессии**
```bash
newgrp docker
```

**Вариант C: Перезагрузите сервер**
```bash
sudo reboot
```

### 3. Проверьте доступ

```bash
# Проверьте, что пользователь в группе docker
groups

# Должно быть: ubuntu adm ... docker

# Проверьте Docker
docker ps

# Должно работать без sudo
```

### 4. Запустите систему

```bash
cd ~/college_bot
./deploy.sh start
```

## Альтернатива: Использование sudo (не рекомендуется)

Если не хотите добавлять в группу, используйте sudo:

```bash
sudo docker-compose up -d --build
sudo docker-compose ps
sudo docker-compose logs
```

Но лучше добавить пользователя в группу docker!

## Проверка после исправления

```bash
# 1. Проверка Docker
docker --version
docker ps

# 2. Проверка Docker Compose
docker-compose --version

# 3. Запуск системы
cd ~/college_bot
./deploy.sh start

# 4. Проверка статуса
./deploy.sh status

# 5. Проверка логов
./deploy.sh logs
```

## Готово! ✅

После добавления в группу docker все команды будут работать без sudo.
