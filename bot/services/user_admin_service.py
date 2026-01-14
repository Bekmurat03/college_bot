"""
Сервис для системного администратора: управление пользователями
"""
from typing import List, Optional, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from bot.database.models import User, UserRole, Role
from datetime import datetime


class UserAdminService:
    """Сервис для управления пользователями системным администратором"""
    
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
    async def get_user_details(
        session: AsyncSession,
        telegram_id: int
    ) -> Optional[Dict]:
        """
        Получить детальную информацию о пользователе
        
        Returns:
            {
                'user': User,
                'roles': List[Role],
                'is_blocked': bool
            }
        """
        user = await session.get(User, telegram_id)
        if not user:
            return None
        
        # Загружаем роли
        roles_result = await session.execute(
            select(UserRole.role)
            .where(UserRole.user_id == telegram_id)
        )
        roles = [row[0] for row in roles_result.all()]
        
        is_blocked = not user.is_active if hasattr(user, 'is_active') else False
        
        return {
            'user': user,
            'roles': roles,
            'is_blocked': is_blocked
        }
    
    @staticmethod
    async def add_role_to_user(
        session: AsyncSession,
        telegram_id: int,
        role: Role
    ) -> bool:
        """Добавить роль пользователю"""
        # Проверяем, существует ли пользователь
        user = await session.get(User, telegram_id)
        if not user:
            return False
        
        # Проверяем, есть ли уже такая роль
        existing = await session.execute(
            select(UserRole)
            .where(
                UserRole.user_id == telegram_id,
                UserRole.role == role
            )
        )
        
        if existing.scalar_one_or_none():
            return False  # Роль уже есть
        
        # Добавляем роль
        user_role = UserRole(user_id=telegram_id, role=role)
        session.add(user_role)
        await session.commit()
        
        # Если это первая роль, устанавливаем её как активную
        if not user.active_role:
            user.active_role = role
            user.updated_at = datetime.utcnow()
            await session.commit()
        
        return True
    
    @staticmethod
    async def remove_role_from_user(
        session: AsyncSession,
        telegram_id: int,
        role: Role
    ) -> bool:
        """Снять роль у пользователя"""
        # Находим и удаляем роль
        result = await session.execute(
            select(UserRole)
            .where(
                UserRole.user_id == telegram_id,
                UserRole.role == role
            )
        )
        user_role = result.scalar_one_or_none()
        
        if not user_role:
            return False  # Роли нет
        
        # Если это была активная роль, нужно установить другую
        user = await session.get(User, telegram_id)
        if user and user.active_role == role:
            # Получаем оставшиеся роли
            remaining_roles_result = await session.execute(
                select(UserRole.role)
                .where(
                    UserRole.user_id == telegram_id,
                    UserRole.role != role
                )
            )
            remaining_roles = [row[0] for row in remaining_roles_result.all()]
            
            if remaining_roles:
                user.active_role = remaining_roles[0]
            else:
                user.active_role = None
            user.updated_at = datetime.utcnow()
        
        # Удаляем роль
        await session.delete(user_role)
        await session.commit()
        
        return True
    
    @staticmethod
    async def block_user(
        session: AsyncSession,
        telegram_id: int
    ) -> bool:
        """Заблокировать пользователя (soft-disable)"""
        user = await session.get(User, telegram_id)
        if not user:
            return False
        
        user.is_active = False
        user.updated_at = datetime.utcnow()
        await session.commit()
        
        return True
    
    @staticmethod
    async def unblock_user(
        session: AsyncSession,
        telegram_id: int
    ) -> bool:
        """Разблокировать пользователя"""
        user = await session.get(User, telegram_id)
        if not user:
            return False
        
        user.is_active = True
        user.updated_at = datetime.utcnow()
        await session.commit()
        
        return True
    
    @staticmethod
    async def update_user_info(
        session: AsyncSession,
        telegram_id: int,
        full_name: Optional[str] = None,
        username: Optional[str] = None
    ) -> bool:
        """Обновить информацию о пользователе"""
        user = await session.get(User, telegram_id)
        if not user:
            return False
        
        if full_name is not None:
            user.full_name = full_name
        if username is not None:
            user.username = username
        
        user.updated_at = datetime.utcnow()
        await session.commit()
        
        return True

