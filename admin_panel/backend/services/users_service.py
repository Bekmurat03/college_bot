"""
Сервис для работы с пользователями
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from sqlalchemy.orm import selectinload
from typing import List, Optional
from admin_panel.backend.models import User, UserRole, Role
from admin_panel.backend.schemas import (
    UserCreate,
    UserUpdate,
    UserRoleAssign,
    UserRoleRemove,
)


class UsersService:
    """Сервис для управления пользователями"""

    @staticmethod
    async def get_all_users(session: AsyncSession) -> List[User]:
        """Получить всех пользователей с ролями"""
        result = await session.execute(
            select(User)
            .options(selectinload(User.roles))
            .order_by(User.created_at.desc())
        )
        return list(result.scalars().all())

    @staticmethod
    async def get_pending_users(session: AsyncSession) -> List[User]:
        """Получить пользователей без ролей (pending заявки)"""
        # Пользователи, у которых нет записей в user_roles
        result = await session.execute(
            select(User)
            .outerjoin(UserRole)
            .where(UserRole.id.is_(None))
            .options(selectinload(User.roles))
            .order_by(User.created_at.desc())
        )
        return list(result.scalars().all())

    @staticmethod
    async def get_user_by_telegram_id(
        session: AsyncSession, telegram_id: int
    ) -> Optional[User]:
        """Получить пользователя по Telegram ID"""
        result = await session.execute(
            select(User)
            .where(User.telegram_id == telegram_id)
            .options(selectinload(User.roles))
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def create_user(session: AsyncSession, user_data: UserCreate) -> User:
        """Создать нового пользователя"""
        user = User(
            telegram_id=user_data.telegram_id,
            full_name=user_data.full_name,
            username=user_data.username,
            language=user_data.language,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user

    @staticmethod
    async def update_user(
        session: AsyncSession, telegram_id: int, user_data: UserUpdate
    ) -> Optional[User]:
        """Обновить данные пользователя"""
        user = await UsersService.get_user_by_telegram_id(session, telegram_id)
        if not user:
            return None

        if user_data.full_name is not None:
            user.full_name = user_data.full_name
        if user_data.username is not None:
            user.username = user_data.username
        if user_data.language is not None:
            user.language = user_data.language
        if user_data.active_role is not None:
            user.active_role = user_data.active_role
        if user_data.is_active is not None:
            user.is_active = user_data.is_active

        await session.commit()
        await session.refresh(user)
        return user

    @staticmethod
    async def assign_role(
        session: AsyncSession, role_data: UserRoleAssign
    ) -> Optional[User]:
        """Назначить роль пользователю"""
        user = await UsersService.get_user_by_telegram_id(
            session, role_data.telegram_id
        )
        if not user:
            return None

        # Проверяем, есть ли уже такая роль
        existing_role = await session.execute(
            select(UserRole).where(
                and_(
                    UserRole.user_id == role_data.telegram_id,
                    UserRole.role == role_data.role,
                )
            )
        )
        if existing_role.scalar_one_or_none():
            return user  # Роль уже есть

        # Добавляем роль
        user_role = UserRole(user_id=role_data.telegram_id, role=role_data.role)
        session.add(user_role)
        await session.commit()
        await session.refresh(user, ["roles"])
        return user

    @staticmethod
    async def remove_role(
        session: AsyncSession, role_data: UserRoleRemove
    ) -> Optional[User]:
        """Удалить роль у пользователя"""
        user = await UsersService.get_user_by_telegram_id(
            session, role_data.telegram_id
        )
        if not user:
            return None

        # Удаляем роль
        result = await session.execute(
            select(UserRole).where(
                and_(
                    UserRole.user_id == role_data.telegram_id,
                    UserRole.role == role_data.role,
                )
            )
        )
        user_role = result.scalar_one_or_none()
        if user_role:
            await session.delete(user_role)
            await session.commit()
            await session.refresh(user, ["roles"])

        return user

    @staticmethod
    async def toggle_user_active(
        session: AsyncSession, telegram_id: int
    ) -> Optional[User]:
        """Переключить статус активности пользователя (блокировка/разблокировка)"""
        user = await UsersService.get_user_by_telegram_id(session, telegram_id)
        if not user:
            return None

        user.is_active = not user.is_active
        await session.commit()
        await session.refresh(user)
        return user
