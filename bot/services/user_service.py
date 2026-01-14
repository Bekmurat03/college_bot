from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from bot.database.models import User, UserRole, Role, Teacher, Curator
from datetime import datetime


class UserService:
    """Сервис для работы с пользователями"""
    
    @staticmethod
    async def get_or_create_user(
        session: AsyncSession,
        telegram_id: int,
        full_name: Optional[str] = None,
        username: Optional[str] = None,
        language: str = "kk"
    ) -> User:
        """Получить или создать пользователя"""
        result = await session.execute(
            select(User)
            .options(selectinload(User.roles))
            .where(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            user = User(
                telegram_id=telegram_id,
                full_name=full_name,
                username=username,
                language=language,
            )
            session.add(user)
            await session.commit()
            await session.refresh(user, ["roles"])
        
        return user
    
    @staticmethod
    async def get_user_roles(session: AsyncSession, user_id: int) -> List[Role]:
        """Получить роли пользователя"""
        result = await session.execute(
            select(UserRole.role)
            .where(UserRole.user_id == user_id)
        )
        return [row[0] for row in result.all()]
    
    @staticmethod
    async def add_role(
        session: AsyncSession,
        user_id: int,
        role: Role
    ) -> None:
        """Добавить роль пользователю"""
        # Проверяем, есть ли уже такая роль
        result = await session.execute(
            select(UserRole)
            .where(UserRole.user_id == user_id, UserRole.role == role)
        )
        if not result.scalar_one_or_none():
            user_role = UserRole(user_id=user_id, role=role)
            session.add(user_role)
            await session.commit()
    
    @staticmethod
    async def set_active_role(
        session: AsyncSession,
        user_id: int,
        role: Role
    ) -> None:
        """Установить активную роль пользователя"""
        user = await session.get(User, user_id)
        if user:
            user.active_role = role
            user.updated_at = datetime.utcnow()
            await session.commit()
    
    @staticmethod
    async def set_language(
        session: AsyncSession,
        user_id: int,
        language: str
    ) -> None:
        """Установить язык пользователя"""
        user = await session.get(User, user_id)
        if user:
            user.language = language
            user.updated_at = datetime.utcnow()
            await session.commit()
    
    @staticmethod
    async def get_user_with_roles(
        session: AsyncSession,
        telegram_id: int
    ) -> Optional[User]:
        """Получить пользователя с загруженными ролями"""
        result = await session.execute(
            select(User)
            .options(selectinload(User.roles))
            .where(User.telegram_id == telegram_id)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_teacher_by_user_id(
        session: AsyncSession,
        user_id: int
    ) -> Optional[Teacher]:
        """Получить преподавателя по user_id"""
        result = await session.execute(
            select(Teacher).where(Teacher.user_id == user_id)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_curator_by_user_id(
        session: AsyncSession,
        user_id: int
    ) -> Optional[Curator]:
        """Получить куратора по user_id"""
        result = await session.execute(
            select(Curator).where(Curator.user_id == user_id)
        )
        return result.scalar_one_or_none()
