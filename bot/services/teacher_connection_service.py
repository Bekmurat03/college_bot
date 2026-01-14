"""
Сервис для подключения преподавателей к Telegram
"""
import secrets
import string
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from bot.database.models import Teacher, User, UserRole, Role
from typing import Optional, Tuple


class TeacherConnectionService:
    """Сервис для управления подключением преподавателей"""
    
    @staticmethod
    def generate_connection_code(length: int = 8) -> str:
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
            code = TeacherConnectionService.generate_connection_code()
            
            # Проверяем уникальность
            result = await session.execute(
                select(Teacher).where(Teacher.connection_code == code)
            )
            existing = result.scalar_one_or_none()
            
            if not existing:
                return code
        
        # Если не удалось за 10 попыток, увеличиваем длину
        return TeacherConnectionService.generate_connection_code(length=10)
    
    @staticmethod
    async def assign_connection_code(
        session: AsyncSession,
        teacher_id: int
    ) -> Optional[str]:
        """
        Назначить код подключения преподавателю
        
        Args:
            session: Сессия БД
            teacher_id: ID преподавателя
            
        Returns:
            Код подключения или None если преподаватель не найден
        """
        teacher = await session.get(Teacher, teacher_id)
        if not teacher:
            return None
        
        # Если уже подключён, не генерируем новый код
        if teacher.is_connected and teacher.user_id:
            return None
        
        # Генерируем новый код
        code = await TeacherConnectionService.generate_unique_code(session)
        teacher.connection_code = code
        
        await session.commit()
        await session.refresh(teacher)
        
        return code
    
    @staticmethod
    async def find_teacher_by_code(
        session: AsyncSession,
        connection_code: str
    ) -> Optional[Teacher]:
        """
        Найти преподавателя по коду подключения
        
        Args:
            session: Сессия БД
            connection_code: Код подключения
            
        Returns:
            Преподаватель или None
        """
        result = await session.execute(
            select(Teacher).where(Teacher.connection_code == connection_code)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def connect_teacher(
        session: AsyncSession,
        teacher_id: int,
        telegram_id: int,
        full_name: str,
        username: Optional[str] = None,
        language: str = "kk"
    ) -> Tuple[bool, str]:
        """
        Подключить преподавателя к Telegram
        
        Args:
            session: Сессия БД
            teacher_id: ID преподавателя
            telegram_id: Telegram ID пользователя
            full_name: ФИО пользователя
            username: Username пользователя
            language: Язык пользователя
            
        Returns:
            Tuple[успех, сообщение]
        """
        teacher = await session.get(Teacher, teacher_id)
        if not teacher:
            return False, "Преподаватель не найден"
        
        # Проверяем, не подключён ли уже
        if teacher.is_connected and teacher.user_id:
            return False, "Преподаватель уже подключён к другому аккаунту"
        
        # Проверяем, не привязан ли этот Telegram ID к другому преподавателю
        result = await session.execute(
            select(Teacher).where(
                Teacher.user_id == telegram_id,
                Teacher.id != teacher_id
            )
        )
        existing_teacher = result.scalar_one_or_none()
        if existing_teacher:
            return False, "Этот Telegram аккаунт уже привязан к другому преподавателю"
        
        # Создаём или обновляем пользователя
        user = await session.get(User, telegram_id)
        if not user:
            user = User(
                telegram_id=telegram_id,
                full_name=full_name,
                username=username,
                language=language,
                active_role=Role.TEACHER,
                is_active=True
            )
            session.add(user)
            await session.flush()
        else:
            # Обновляем данные пользователя
            user.full_name = full_name
            if username:
                user.username = username
        
        # Проверяем, есть ли уже роль преподавателя
        result = await session.execute(
            select(UserRole).where(
                UserRole.user_id == telegram_id,
                UserRole.role == Role.TEACHER
            )
        )
        existing_role = result.scalar_one_or_none()
        
        if not existing_role:
            # Добавляем роль преподавателя
            user_role = UserRole(
                user_id=telegram_id,
                role=Role.TEACHER
            )
            session.add(user_role)
        
        # Устанавливаем активную роль
        if not user.active_role:
            user.active_role = Role.TEACHER
        
        # Привязываем преподавателя к пользователю
        teacher.user_id = telegram_id
        teacher.is_connected = True
        teacher.connection_code = None  # Сбрасываем код (одноразовый)
        
        await session.commit()
        await session.refresh(teacher)
        
        return True, "Успешно подключено"
    
    @staticmethod
    async def disconnect_teacher(
        session: AsyncSession,
        teacher_id: int
    ) -> Tuple[bool, str]:
        """
        Отключить преподавателя от Telegram
        
        Args:
            session: Сессия БД
            teacher_id: ID преподавателя
            
        Returns:
            Tuple[успех, сообщение]
        """
        teacher = await session.get(Teacher, teacher_id)
        if not teacher:
            return False, "Преподаватель не найден"
        
        if not teacher.is_connected:
            return False, "Преподаватель не подключён"
        
        # Сохраняем user_id для удаления роли
        user_id = teacher.user_id
        
        # Отключаем преподавателя
        teacher.user_id = None
        teacher.is_connected = False
        teacher.connection_code = None
        
        # Удаляем роль преподавателя у пользователя
        if user_id:
            result = await session.execute(
                select(UserRole).where(
                    UserRole.user_id == user_id,
                    UserRole.role == Role.TEACHER
                )
            )
            user_role = result.scalar_one_or_none()
            if user_role:
                await session.delete(user_role)
            
            # Проверяем, есть ли другие роли
            result = await session.execute(
                select(UserRole).where(UserRole.user_id == user_id)
            )
            other_roles = result.scalars().all()
            
            # Если нет других ролей, сбрасываем active_role
            if not other_roles:
                user = await session.get(User, user_id)
                if user:
                    user.active_role = None
        
        await session.commit()
        
        return True, "Преподаватель отключён"
    
    @staticmethod
    async def get_teacher_status(
        session: AsyncSession,
        teacher_id: int
    ) -> Optional[dict]:
        """
        Получить статус подключения преподавателя
        
        Args:
            session: Сессия БД
            teacher_id: ID преподавателя
            
        Returns:
            Словарь со статусом или None
        """
        teacher = await session.get(Teacher, teacher_id)
        if not teacher:
            return None
        
        status = {
            "id": teacher.id,
            "full_name": teacher.full_name,
            "is_connected": teacher.is_connected,
            "connection_code": teacher.connection_code,
            "user_id": teacher.user_id
        }
        
        if teacher.user_id:
            user = await session.get(User, teacher.user_id)
            if user:
                status["username"] = user.username
                status["telegram_full_name"] = user.full_name
        
        return status
