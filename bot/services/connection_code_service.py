"""
Универсальный сервис для работы с кодами подключения всех ролей
"""
import secrets
import string
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from bot.database.models import (
    ConnectionCode, 
    Role, 
    User, 
    UserRole, 
    Teacher, 
    Curator
)
from typing import Optional, Tuple


class ConnectionCodeService:
    """Сервис для управления кодами подключения"""
    
    # Срок действия кода по умолчанию (7 дней)
    DEFAULT_EXPIRATION_DAYS = 7
    
    @staticmethod
    def generate_code(length: int = 8) -> str:
        """
        Генерировать уникальный код подключения
        
        Args:
            length: Длина кода (по умолчанию 8)
            
        Returns:
            Код подключения (например: "ABC12XYZ")
        """
        # Используем только заглавные буквы и цифры для удобства ввода
        alphabet = string.ascii_uppercase + string.digits
        # Исключаем похожие символы: 0, O, I, 1
        alphabet = alphabet.replace('0', '').replace('O', '').replace('I', '').replace('1', '')
        
        code = ''.join(secrets.choice(alphabet) for _ in range(length))
        return code
    
    @staticmethod
    async def generate_unique_code(session: AsyncSession) -> str:
        """
        Генерировать уникальный код, которого нет в БД
        
        Args:
            session: Сессия БД
            
        Returns:
            Уникальный код подключения
        """
        max_attempts = 10
        for _ in range(max_attempts):
            code = ConnectionCodeService.generate_code()
            
            # Проверяем уникальность
            result = await session.execute(
                select(ConnectionCode).where(ConnectionCode.code == code)
            )
            existing = result.scalar_one_or_none()
            
            if not existing:
                return code
        
        # Если не удалось за 10 попыток, увеличиваем длину
        return ConnectionCodeService.generate_code(length=10)
    
    @staticmethod
    async def create_connection_code(
        session: AsyncSession,
        role: Role,
        related_entity_id: Optional[int] = None,
        created_by_id: Optional[int] = None,
        expiration_days: int = DEFAULT_EXPIRATION_DAYS
    ) -> ConnectionCode:
        """
        Создать код подключения
        
        Args:
            session: Сессия БД
            role: Роль для назначения
            related_entity_id: ID связанной сущности (teacher_id, curator_id и т.д.)
            created_by_id: Telegram ID создателя
            expiration_days: Срок действия в днях
            
        Returns:
            Созданный код подключения
        """
        code = await ConnectionCodeService.generate_unique_code(session)
        expires_at = datetime.utcnow() + timedelta(days=expiration_days)
        
        connection_code = ConnectionCode(
            code=code,
            role=role,
            related_entity_id=related_entity_id,
            created_by_id=created_by_id,
            expires_at=expires_at,
            is_used=False
        )
        
        session.add(connection_code)
        await session.commit()
        await session.refresh(connection_code)
        
        return connection_code
    
    @staticmethod
    async def find_code(
        session: AsyncSession,
        code: str
    ) -> Optional[ConnectionCode]:
        """
        Найти код подключения
        
        Args:
            session: Сессия БД
            code: Код подключения
            
        Returns:
            Код подключения или None
        """
        result = await session.execute(
            select(ConnectionCode).where(ConnectionCode.code == code)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def validate_code(
        session: AsyncSession,
        code: str
    ) -> Tuple[bool, Optional[str], Optional[ConnectionCode]]:
        """
        Валидировать код подключения
        
        Args:
            session: Сессия БД
            code: Код подключения
            
        Returns:
            Tuple[валиден, сообщение_об_ошибке, код]
        """
        connection_code = await ConnectionCodeService.find_code(session, code)
        
        if not connection_code:
            return False, "Код не найден", None
        
        if connection_code.is_used:
            return False, "Код уже использован", None
        
        if connection_code.expires_at < datetime.utcnow():
            return False, "Срок действия кода истёк", None
        
        return True, None, connection_code
    
    @staticmethod
    async def use_code(
        session: AsyncSession,
        code: str,
        telegram_id: int,
        full_name: str,
        username: Optional[str] = None,
        language: str = "kk"
    ) -> Tuple[bool, str, Optional[Role]]:
        """
        Использовать код подключения
        
        Args:
            session: Сессия БД
            code: Код подключения
            telegram_id: Telegram ID пользователя
            full_name: ФИО пользователя
            username: Username пользователя
            language: Язык пользователя
            
        Returns:
            Tuple[успех, сообщение, роль]
        """
        # Валидация кода
        is_valid, error_msg, connection_code = await ConnectionCodeService.validate_code(
            session, code
        )
        
        if not is_valid:
            return False, error_msg, None
        
        # Создаём или обновляем пользователя
        user = await session.get(User, telegram_id)
        if not user:
            user = User(
                telegram_id=telegram_id,
                full_name=full_name,
                username=username,
                language=language,
                is_active=True
            )
            session.add(user)
            await session.flush()
        else:
            # Обновляем данные пользователя
            user.full_name = full_name
            if username:
                user.username = username
        
        # Проверяем, есть ли уже такая роль
        result = await session.execute(
            select(UserRole).where(
                and_(
                    UserRole.user_id == telegram_id,
                    UserRole.role == connection_code.role
                )
            )
        )
        existing_role = result.scalar_one_or_none()
        
        if not existing_role:
            # Добавляем роль
            user_role = UserRole(
                user_id=telegram_id,
                role=connection_code.role
            )
            session.add(user_role)
        
        # Устанавливаем активную роль, если её нет
        if not user.active_role:
            user.active_role = connection_code.role
        
        # Обрабатываем связанные сущности
        if connection_code.role == Role.TEACHER and connection_code.related_entity_id:
            # Привязываем преподавателя
            teacher = await session.get(Teacher, connection_code.related_entity_id)
            if teacher:
                teacher.user_id = telegram_id
                teacher.is_connected = True
                teacher.connection_code = None  # Сбрасываем старый код
        
        elif connection_code.role == Role.CURATOR and connection_code.related_entity_id:
            # Привязываем куратора
            curator = await session.get(Curator, connection_code.related_entity_id)
            if curator:
                curator.user_id = telegram_id
        
        # Помечаем код как использованный
        connection_code.is_used = True
        connection_code.used_by_id = telegram_id
        connection_code.used_at = datetime.utcnow()
        
        await session.commit()
        
        return True, "Успешно подключено", connection_code.role
    
    @staticmethod
    async def get_active_codes(
        session: AsyncSession,
        role: Optional[Role] = None,
        include_used: bool = False
    ) -> list[ConnectionCode]:
        """
        Получить активные коды подключения
        
        Args:
            session: Сессия БД
            role: Фильтр по роли (опционально)
            include_used: Включать использованные коды
            
        Returns:
            Список кодов подключения
        """
        from sqlalchemy import cast, String
        
        query = select(ConnectionCode)
        
        if role:
            # Приводим поле role к строке для сравнения (uppercase, так как в БД хранится в uppercase)
            query = query.where(cast(ConnectionCode.role, String) == role.value.upper())
        
        if not include_used:
            query = query.where(ConnectionCode.is_used == False)
        
        # Только не истёкшие
        query = query.where(ConnectionCode.expires_at > datetime.utcnow())
        
        query = query.order_by(ConnectionCode.created_at.desc())
        
        result = await session.execute(query)
        return list(result.scalars().all())
    
    @staticmethod
    async def delete_code(
        session: AsyncSession,
        code_id: int
    ) -> bool:
        """
        Удалить код подключения
        
        Args:
            session: Сессия БД
            code_id: ID кода
            
        Returns:
            Успех операции
        """
        code = await session.get(ConnectionCode, code_id)
        if not code:
            return False
        
        await session.delete(code)
        await session.commit()
        return True
    
    @staticmethod
    async def cleanup_expired_codes(session: AsyncSession) -> int:
        """
        Удалить истёкшие коды
        
        Args:
            session: Сессия БД
            
        Returns:
            Количество удалённых кодов
        """
        result = await session.execute(
            select(ConnectionCode).where(
                ConnectionCode.expires_at < datetime.utcnow()
            )
        )
        expired_codes = result.scalars().all()
        
        count = 0
        for code in expired_codes:
            await session.delete(code)
            count += 1
        
        await session.commit()
        return count
