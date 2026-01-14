"""
Сервис для системного администратора: управление группами
"""
from typing import List, Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from bot.database.models import Group, Student, Curator, User, UserRole, Role


class GroupAdminService:
    """Сервис для управления группами системным администратором"""
    
    @staticmethod
    async def get_all_groups(session: AsyncSession) -> List[Group]:
        """Получить все группы"""
        result = await session.execute(
            select(Group)
            .options(
                selectinload(Group.students),
                selectinload(Group.curator)
            )
            .order_by(Group.name)
        )
        return list(result.scalars().all())
    
    @staticmethod
    async def get_group_details(
        session: AsyncSession,
        group_id: int
    ) -> Optional[Group]:
        """Получить детальную информацию о группе"""
        result = await session.execute(
            select(Group)
            .options(
                selectinload(Group.students),
                selectinload(Group.curator).selectinload(Curator.user)
            )
            .where(Group.id == group_id)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def create_group(
        session: AsyncSession,
        code: str,
        specialty: str,
        year: int,
        study_form: str
    ) -> Group:
        """
        Создать новую группу
        
        Args:
            session: Сессия БД
            code: Код группы (уникальный)
            specialty: Специальность
            year: Год набора
            study_form: Форма обучения ("Бюджет" или "Платное")
        
        Returns:
            Созданная группа
        """
        # Валидация формы обучения
        if study_form not in ["Бюджет", "Платное"]:
            raise ValueError("Форма обучения должна быть 'Бюджет' или 'Платное'")
        
        # Проверяем, существует ли уже группа с таким кодом
        existing = await session.execute(
            select(Group).where(Group.code == code)
        )
        if existing.scalar_one_or_none():
            raise ValueError("Группа с таким кодом уже существует")
        
        # Формируем название группы
        name = f"{code} — {specialty} ({year}, {study_form.lower()})"
        
        group = Group(
            code=code,
            name=name,
            specialty=specialty,
            year=year,
            study_form=study_form
        )
        session.add(group)
        await session.commit()
        await session.refresh(group)
        
        return group
    
    @staticmethod
    async def update_group(
        session: AsyncSession,
        group_id: int,
        name: Optional[str] = None
    ) -> bool:
        """Обновить информацию о группе"""
        group = await session.get(Group, group_id)
        if not group:
            return False
        
        if name is not None:
            # Проверяем уникальность названия
            existing = await session.execute(
                select(Group).where(Group.name == name, Group.id != group_id)
            )
            if existing.scalar_one_or_none():
                raise ValueError("Группа с таким названием уже существует")
            
            group.name = name
        
        await session.commit()
        return True
    
    @staticmethod
    async def assign_curator(
        session: AsyncSession,
        group_id: int,
        user_id: int,
        full_name: str
    ) -> Curator:
        """
        Назначить куратора группе
        
        Args:
            session: Сессия БД
            group_id: ID группы
            user_id: Telegram ID пользователя
            full_name: ФИО куратора
        
        Returns:
            Созданный куратор
        """
        # Проверяем, существует ли уже куратор для этой группы
        existing_curator = await session.execute(
            select(Curator).where(Curator.group_id == group_id)
        )
        if existing_curator.scalar_one_or_none():
            raise ValueError("У этой группы уже есть куратор")
        
        # Проверяем, существует ли уже куратор с этим user_id
        existing_user = await session.execute(
            select(Curator).where(Curator.user_id == user_id)
        )
        if existing_user.scalar_one_or_none():
            raise ValueError("Этот пользователь уже является куратором другой группы")
        
        # Проверяем, существует ли пользователь
        user = await session.get(User, user_id)
        if not user:
            raise ValueError("Пользователь не найден")
        
        # Проверяем, есть ли у пользователя роль куратора
        roles_result = await session.execute(
            select(UserRole.role).where(UserRole.user_id == user_id)
        )
        roles = [row[0] for row in roles_result.all()]
        
        if Role.CURATOR not in roles:
            # Добавляем роль куратора
            from bot.services.user_service import UserService
            await UserService.add_role(session, user_id, Role.CURATOR)
        
        curator = Curator(
            user_id=user_id,
            group_id=group_id,
            full_name=full_name
        )
        session.add(curator)
        await session.commit()
        await session.refresh(curator)
        
        return curator
    
    @staticmethod
    async def add_student_to_group(
        session: AsyncSession,
        group_id: int,
        full_name: str
    ) -> Student:
        """
        Добавить студента в группу
        
        Args:
            session: Сессия БД
            group_id: ID группы
            full_name: ФИО студента
        
        Returns:
            Созданный студент
        """
        # Проверяем, существует ли группа
        group = await session.get(Group, group_id)
        if not group:
            raise ValueError("Группа не найдена")
        
        student = Student(
            full_name=full_name,
            group_id=group_id
        )
        session.add(student)
        await session.commit()
        await session.refresh(student)
        
        return student
    
    @staticmethod
    async def get_available_curators(session: AsyncSession) -> List[User]:
        """
        Получить список пользователей, которые могут быть кураторами
        (имеют роль CURATOR, но ещё не назначены кураторами)
        """
        # Получаем всех пользователей с ролью CURATOR
        curators_with_role = await session.execute(
            select(User.telegram_id)
            .join(UserRole, User.telegram_id == UserRole.user_id)
            .where(UserRole.role == Role.CURATOR)
        )
        curator_user_ids = [row[0] for row in curators_with_role.all()]
        
        # Получаем пользователей, которые уже являются кураторами
        existing_curators = await session.execute(
            select(Curator.user_id)
        )
        existing_user_ids = [row[0] for row in existing_curators.all()]
        
        # Исключаем уже назначенных кураторов
        available_user_ids = set(curator_user_ids) - set(existing_user_ids)
        
        if not available_user_ids:
            return []
        
        # Получаем пользователей
        result = await session.execute(
            select(User)
            .where(User.telegram_id.in_(available_user_ids))
            .order_by(User.full_name)
        )
        return list(result.scalars().all())

    @staticmethod
    async def delete_group(session: AsyncSession, group_id: int) -> Tuple[bool, Optional[str]]:
        """
        Удалить группу с проверками: нельзя удалять, если есть студенты, занятия или куратор.

        Возвращает (success, error_message). Если success=True, группа удалена.
        """
        try:
            group = await session.get(Group, group_id)
            if not group:
                return False, "Группа не найдена"

            # Загружаем связанные сущности (они подгружены через relationship, но на всякий случай проверим)
            students_count = len(group.students) if getattr(group, 'students', None) else 0
            lessons_count = len(group.lessons) if getattr(group, 'lessons', None) else 0
            has_curator = bool(getattr(group, 'curator', None))

            if students_count > 0:
                return False, "Нельзя удалить группу: в ней есть студенты"
            if lessons_count > 0:
                return False, "Нельзя удалить группу: для неё назначены занятия"
            if has_curator:
                return False, "Нельзя удалить группу: сначала снимите куратора"

            await session.delete(group)
            await session.commit()
            return True, None
        except Exception as e:
            await session.rollback()
            return False, str(e)

