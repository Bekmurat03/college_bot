"""
Сервис для системного администратора: управление преподавателями
"""
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from bot.database.models import Teacher, User, TeacherSubject


class TeacherAdminService:
    """Сервис для управления преподавателями системным администратором"""
    
    @staticmethod
    async def get_all_teachers(session: AsyncSession) -> List[Teacher]:
        """Получить всех преподавателей"""
        result = await session.execute(
            select(Teacher)
            .options(selectinload(Teacher.user))
            .order_by(Teacher.full_name)
        )
        return list(result.scalars().all())
    
    @staticmethod
    async def get_teacher_details(
        session: AsyncSession,
        teacher_id: int
    ) -> Optional[Teacher]:
        """Получить детальную информацию о преподавателе"""
        result = await session.execute(
            select(Teacher)
            .options(selectinload(Teacher.user))
            .where(Teacher.id == teacher_id)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def create_teacher(
        session: AsyncSession,
        full_name: str,
        user_id: Optional[int] = None
    ) -> Teacher:
        """
        Создать преподавателя
        
        Args:
            session: Сессия БД
            full_name: ФИО преподавателя
            user_id: Telegram ID пользователя (опционально)
        
        Returns:
            Созданный преподаватель
        """
        # Проверяем, существует ли уже преподаватель с таким ФИО
        existing_by_name = await session.execute(
            select(Teacher).where(Teacher.full_name == full_name)
        )
        if existing_by_name.scalar_one_or_none():
            raise ValueError("Преподаватель с таким ФИО уже существует")
        
        # Если указан user_id, проверяем
        if user_id:
            # Проверяем, существует ли уже преподаватель с этим user_id
            existing = await session.execute(
                select(Teacher).where(Teacher.user_id == user_id, Teacher.user_id.isnot(None))
            )
            if existing.scalar_one_or_none():
                raise ValueError("Преподаватель с таким Telegram ID уже существует")
            
            # Проверяем, существует ли пользователь
            user = await session.get(User, user_id)
            if not user:
                raise ValueError("Пользователь не найден")
        
        teacher = Teacher(
            user_id=user_id,
            full_name=full_name
        )
        session.add(teacher)
        await session.commit()
        await session.refresh(teacher)
        
        return teacher
    
    @staticmethod
    async def link_telegram_user(
        session: AsyncSession,
        teacher_id: int,
        user_id: int
    ) -> bool:
        """
        Привязать Telegram-пользователя к преподавателю
        
        Args:
            session: Сессия БД
            teacher_id: ID преподавателя
            user_id: Telegram ID пользователя
        
        Returns:
            True если успешно, False если ошибка
        """
        # Проверяем, существует ли преподаватель
        teacher = await session.get(Teacher, teacher_id)
        if not teacher:
            raise ValueError("Преподаватель не найден")
        
        # Проверяем, не привязан ли уже этот Telegram ID к другому преподавателю
        existing = await session.execute(
            select(Teacher).where(
                Teacher.user_id == user_id,
                Teacher.user_id.isnot(None),
                Teacher.id != teacher_id
            )
        )
        if existing.scalar_one_or_none():
            raise ValueError("Этот Telegram ID уже привязан к другому преподавателю")
        
        # Проверяем, существует ли пользователь
        user = await session.get(User, user_id)
        if not user:
            raise ValueError("Пользователь не найден")
        
        # Привязываем
        teacher.user_id = user_id
        await session.commit()
        
        return True
    
    @staticmethod
    async def update_teacher(
        session: AsyncSession,
        teacher_id: int,
        full_name: Optional[str] = None
    ) -> bool:
        """Обновить информацию о преподавателе"""
        teacher = await session.get(Teacher, teacher_id)
        if not teacher:
            return False
        
        if full_name is not None:
            teacher.full_name = full_name
        
        await session.commit()
        return True
    
    @staticmethod
    async def get_teacher_subjects(
        session: AsyncSession,
        teacher_id: int
    ) -> List[str]:
        """
        Получить список предметов преподавателя
        (из таблицы teacher_subjects, а также из занятий для совместимости)
        """
        # Получаем предметы из таблицы teacher_subjects
        result = await session.execute(
            select(TeacherSubject.subject)
            .where(TeacherSubject.teacher_id == teacher_id)
            .distinct()
        )
        subjects_from_table = [row[0] for row in result.all()]
        
        # Также получаем предметы из занятий (для совместимости)
        from bot.database.models import Lesson
        result_lessons = await session.execute(
            select(Lesson.subject)
            .where(Lesson.teacher_id == teacher_id)
            .distinct()
        )
        subjects_from_lessons = [row[0] for row in result_lessons.all()]
        
        # Объединяем и убираем дубликаты
        all_subjects = list(set(subjects_from_table + subjects_from_lessons))
        return sorted(all_subjects)
    
    @staticmethod
    async def add_subject_to_teacher(
        session: AsyncSession,
        teacher_id: int,
        subject: str
    ) -> bool:
        """
        Добавить предмет преподавателю
        
        Args:
            session: Сессия БД
            teacher_id: ID преподавателя
            subject: Название предмета
        
        Returns:
            True если успешно, False если ошибка
        """
        # Проверяем, существует ли преподаватель
        teacher = await session.get(Teacher, teacher_id)
        if not teacher:
            raise ValueError("Преподаватель не найден")
        
        # Проверяем, не существует ли уже такая связь
        existing = await session.execute(
            select(TeacherSubject).where(
                TeacherSubject.teacher_id == teacher_id,
                TeacherSubject.subject == subject
            )
        )
        if existing.scalar_one_or_none():
            raise ValueError("Предмет уже добавлен преподавателю")
        
        # Создаём связь
        teacher_subject = TeacherSubject(
            teacher_id=teacher_id,
            subject=subject
        )
        session.add(teacher_subject)
        await session.commit()
        
        return True
    
    @staticmethod
    async def remove_subject_from_teacher(
        session: AsyncSession,
        teacher_id: int,
        subject: str
    ) -> bool:
        """
        Удалить предмет у преподавателя
        
        Args:
            session: Сессия БД
            teacher_id: ID преподавателя
            subject: Название предмета
        
        Returns:
            True если успешно, False если ошибка
        """
        # Находим связь
        result = await session.execute(
            select(TeacherSubject).where(
                TeacherSubject.teacher_id == teacher_id,
                TeacherSubject.subject == subject
            )
        )
        teacher_subject = result.scalar_one_or_none()
        
        if not teacher_subject:
            raise ValueError("Предмет не найден у преподавателя")
        
        # Удаляем связь
        await session.delete(teacher_subject)
        await session.commit()
        
        return True
    
    @staticmethod
    async def get_all_subjects(session: AsyncSession) -> List[str]:
        """
        Получить все уникальные предметы из системы
        (из занятий и из teacher_subjects)
        """
        from bot.database.models import Lesson
        
        # Получаем предметы из занятий
        result_lessons = await session.execute(
            select(Lesson.subject).distinct()
        )
        subjects_from_lessons = [row[0] for row in result_lessons.all()]
        
        # Получаем предметы из teacher_subjects
        result_teacher_subjects = await session.execute(
            select(TeacherSubject.subject).distinct()
        )
        subjects_from_teacher_subjects = [row[0] for row in result_teacher_subjects.all()]
        
        # Объединяем и убираем дубликаты
        all_subjects = list(set(subjects_from_lessons + subjects_from_teacher_subjects))
        return sorted(all_subjects)

