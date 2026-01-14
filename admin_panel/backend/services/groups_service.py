"""
Сервис для работы с группами
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import List, Optional
from admin_panel.backend.models import Group, Student
from admin_panel.backend.schemas import GroupCreate, GroupUpdate


class GroupsService:
    """Сервис для управления группами"""

    @staticmethod
    async def get_all_groups(session: AsyncSession) -> List[Group]:
        """Получить все группы"""
        result = await session.execute(
            select(Group)
            .options(selectinload(Group.students))
            .order_by(Group.code)
        )
        return list(result.scalars().all())

    @staticmethod
    async def get_group_by_id(session: AsyncSession, group_id: int) -> Optional[Group]:
        """Получить группу по ID"""
        result = await session.execute(
            select(Group)
            .where(Group.id == group_id)
            .options(selectinload(Group.students))
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_group_by_code(session: AsyncSession, code: str) -> Optional[Group]:
        """Получить группу по коду"""
        result = await session.execute(
            select(Group)
            .where(Group.code == code)
            .options(selectinload(Group.students))
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def create_group(session: AsyncSession, group_data: GroupCreate) -> Group:
        """Создать новую группу"""
        # Проверяем, нет ли уже группы с таким кодом
        existing = await GroupsService.get_group_by_code(session, group_data.code)
        if existing:
            raise ValueError(f"Группа с кодом '{group_data.code}' уже существует")

        group = Group(
            code=group_data.code,
            name=group_data.name,
            specialty=group_data.specialty,
            year=group_data.year,
            study_form=group_data.study_form,
        )
        session.add(group)
        await session.commit()
        await session.refresh(group)
        return group

    @staticmethod
    async def update_group(
        session: AsyncSession, group_id: int, group_data: GroupUpdate
    ) -> Optional[Group]:
        """Обновить данные группы"""
        group = await GroupsService.get_group_by_id(session, group_id)
        if not group:
            return None

        # Проверяем уникальность кода, если он изменяется
        if group_data.code and group_data.code != group.code:
            existing = await GroupsService.get_group_by_code(session, group_data.code)
            if existing:
                raise ValueError(f"Группа с кодом '{group_data.code}' уже существует")
            group.code = group_data.code

        if group_data.name is not None:
            group.name = group_data.name
        if group_data.specialty is not None:
            group.specialty = group_data.specialty
        if group_data.year is not None:
            group.year = group_data.year
        if group_data.study_form is not None:
            group.study_form = group_data.study_form

        await session.commit()
        await session.refresh(group)
        return group

    @staticmethod
    async def delete_group(session: AsyncSession, group_id: int) -> bool:
        """Удалить группу"""
        group = await GroupsService.get_group_by_id(session, group_id)
        if not group:
            return False

        # Проверяем, есть ли студенты в группе
        students_count = await session.execute(
            select(Student).where(Student.group_id == group_id)
        )
        if students_count.scalars().first():
            raise ValueError("Нельзя удалить группу, в которой есть студенты")

        await session.delete(group)
        await session.commit()
        return True
