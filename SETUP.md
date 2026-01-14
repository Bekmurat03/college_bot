# Инструкция по настройке

## 1. Создание базы данных

```sql
CREATE DATABASE college_bot;
```

## 2. Настройка переменных окружения

Скопируйте `.env.example` в `.env` и заполните:

```
BOT_TOKEN=ваш_токен_бота
DB_HOST=localhost
DB_PORT=5432
DB_NAME=college_bot
DB_USER=postgres
DB_PASSWORD=ваш_пароль
```

## 3. Инициализация базы данных

Запустите скрипт инициализации:

```bash
python init_db.py
```

Это создаст все необходимые таблицы.

## 4. Добавление начальных данных

После инициализации необходимо добавить данные в БД:

### Создание пользователя с ролью

```python
# Пример скрипта для добавления пользователя
from bot.database.session import async_session_maker
from bot.services.user_service import UserService
from bot.database.models import Role
import asyncio

async def add_user():
    async with async_session_maker() as session:
        # Создать пользователя
        user = await UserService.get_or_create_user(
            session=session,
            telegram_id=YOUR_TELEGRAM_ID,
            full_name="Имя Фамилия",
            language="kk"
        )
        
        # Добавить роль
        await UserService.add_role(session, user.telegram_id, Role.TEACHER)
        await UserService.set_active_role(session, user.telegram_id, Role.TEACHER)

asyncio.run(add_user())
```

### Создание преподавателя

```python
from bot.database.session import async_session_maker
from bot.database.models import Teacher, User
import asyncio

async def add_teacher():
    async with async_session_maker() as session:
        teacher = Teacher(
            user_id=YOUR_TELEGRAM_ID,
            full_name="Имя Фамилия"
        )
        session.add(teacher)
        await session.commit()

asyncio.run(add_teacher())
```

### Создание группы и куратора

```python
from bot.database.session import async_session_maker
from bot.database.models import Group, Curator, Student
import asyncio

async def add_group():
    async with async_session_maker() as session:
        # Создать группу
        group = Group(name="ИСП-21-1")
        session.add(group)
        await session.flush()
        
        # Создать куратора
        curator = Curator(
            user_id=CURATOR_TELEGRAM_ID,
            group_id=group.id,
            full_name="Имя Куратора"
        )
        session.add(curator)
        
        # Добавить студентов
        students = [
            Student(full_name="Студент 1", group_id=group.id),
            Student(full_name="Студент 2", group_id=group.id),
        ]
        session.add_all(students)
        
        await session.commit()

asyncio.run(add_group())
```

## 5. Запуск бота

```bash
python run.py
```

## 6. Тестирование

1. Найдите вашего бота в Telegram
2. Отправьте команду `/start`
3. Проверьте, что появляется главное меню в соответствии с вашей ролью

## Примечания

- Убедитесь, что PostgreSQL запущен
- Проверьте права доступа к БД
- Для production окружения измените `echo=True` на `echo=False` в `bot/database/session.py`

