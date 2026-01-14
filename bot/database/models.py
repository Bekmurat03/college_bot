from datetime import datetime, date, time
from enum import Enum as PyEnum
from typing import Optional
from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


class Role(str, PyEnum):
    """Роли пользователей"""
    TEACHER = "teacher"
    CURATOR = "curator"
    DEPUTY = "deputy"
    ADMIN = "admin"
    SYSTEM_ADMIN = "system_admin"


class AbsenceReason(str, PyEnum):
    """Причины отсутствия студента"""
    SICK = "sick"  # Болел
    EXCUSED = "excused"  # Отпросился
    ABSENT = "absent"  # Неявка


class LessonStatus(str, PyEnum):
    """Статус урока"""
    SCHEDULED = "scheduled"  # Запланирован
    STARTED = "started"  # Начат
    COMPLETED = "completed"  # Завершён
    CANCELLED = "cancelled"  # Отменён


class AttendanceStatus(str, PyEnum):
    """Статус посещаемости студента"""
    PRESENT = "present"  # Присутствует
    LATE = "late"  # Опоздал
    ABSENT = "absent"  # Отсутствует
    SICK = "sick"  # Болел
    EXCUSED = "excused"  # Отпросился


# Таблица связи many-to-many между User и Role
class UserRole(Base):
    __tablename__ = "user_roles"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger, ForeignKey("users.telegram_id"), nullable=False)
    role = Column(Enum(Role), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class User(Base):
    """Пользователь системы"""
    __tablename__ = "users"
    
    telegram_id = Column(BigInteger, primary_key=True)
    full_name = Column(String(255), nullable=True)
    username = Column(String(255), nullable=True)
    language = Column(String(2), default="kk")  # kk или ru
    active_role = Column(Enum(Role), nullable=True)  # Текущая активная роль
    is_active = Column(Boolean, default=True)  # Активен ли пользователь (soft-disable)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    roles = relationship("UserRole", backref="user_obj", cascade="all, delete-orphan")
    teacher_info = relationship("Teacher", back_populates="user", uselist=False)
    curator_info = relationship("Curator", back_populates="user", uselist=False)


class Teacher(Base):
    """Преподаватель"""
    __tablename__ = "teachers"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger, ForeignKey("users.telegram_id"), unique=True, nullable=True)  # Может быть NULL
    full_name = Column(String(255), nullable=False)
    connection_code = Column(String(20), unique=True, nullable=True)  # Код для подключения к Telegram
    is_connected = Column(Boolean, default=False)  # Подключён ли к Telegram
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="teacher_info")
    lessons = relationship("Lesson", foreign_keys="Lesson.teacher_id", back_populates="teacher")
    current_lessons = relationship("Lesson", foreign_keys="Lesson.current_teacher_id", back_populates="current_teacher")
    teacher_subjects = relationship("TeacherSubject", back_populates="teacher", cascade="all, delete-orphan")
    replacements_given = relationship("Replacement", foreign_keys="Replacement.replacement_teacher_id", back_populates="replacement_teacher")
    replacements_taken = relationship("Replacement", foreign_keys="Replacement.original_teacher_id", back_populates="original_teacher")


class TeacherSubject(Base):
    """Предметы преподавателя"""
    __tablename__ = "teacher_subjects"
    
    id = Column(Integer, primary_key=True)
    teacher_id = Column(Integer, ForeignKey("teachers.id"), nullable=False)
    subject = Column(String(255), nullable=False)  # Название предмета
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    teacher = relationship("Teacher", back_populates="teacher_subjects")
    
    # Уникальная комбинация преподавателя и предмета
    __table_args__ = (
        UniqueConstraint('teacher_id', 'subject', name='uq_teacher_subject'),
    )


class Group(Base):
    """Группа студентов"""
    __tablename__ = "groups"
    
    id = Column(Integer, primary_key=True)
    code = Column(String(50), unique=True, nullable=False)  # Код группы (уникальный), например: "1302001"
    name = Column(String(255), nullable=False)  # Название группы (формируется из code, specialty, year, study_form)
    specialty = Column(String(255), nullable=False)  # Специальность
    year = Column(Integer, nullable=False)  # Год набора
    study_form = Column(String(20), nullable=False)  # Форма обучения: "Бюджет" или "Платное"
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    students = relationship("Student", back_populates="group", cascade="all, delete-orphan")
    curator = relationship("Curator", back_populates="group", uselist=False)
    lessons = relationship("Lesson", back_populates="group")


class Student(Base):
    """Студент"""
    __tablename__ = "students"
    
    id = Column(Integer, primary_key=True)
    full_name = Column(String(255), nullable=False)
    iin = Column(String(12), unique=True, nullable=True)  # ИИН (12 цифр)
    gender = Column(String(1), nullable=True)  # М или Ж
    date_of_birth = Column(Date, nullable=True)  # Дата рождения
    group_id = Column(Integer, ForeignKey("groups.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    group = relationship("Group", back_populates="students")
    attendances = relationship("Attendance", back_populates="student")
    absences = relationship("Absence", back_populates="student")


class Curator(Base):
    """Куратор группы"""
    __tablename__ = "curators"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger, ForeignKey("users.telegram_id"), unique=True, nullable=False)
    group_id = Column(Integer, ForeignKey("groups.id"), unique=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="curator_info")
    group = relationship("Group", back_populates="curator")


class Lesson(Base):
    """Урок/Занятие"""
    __tablename__ = "lessons"
    
    id = Column(Integer, primary_key=True)
    teacher_id = Column(Integer, ForeignKey("teachers.id"), nullable=False)  # Оригинальный преподаватель
    current_teacher_id = Column(Integer, ForeignKey("teachers.id"), nullable=True)  # Текущий преподаватель (если замена)
    group_id = Column(Integer, ForeignKey("groups.id"), nullable=False)
    subject = Column(String(255), nullable=False)  # Предмет
    room = Column(String(50), nullable=True)  # Кабинет
    date = Column(Date, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    status = Column(Enum(LessonStatus), default=LessonStatus.SCHEDULED)
    is_replaced = Column(Boolean, default=False)  # Есть ли замена
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    teacher = relationship("Teacher", foreign_keys=[teacher_id], back_populates="lessons")
    current_teacher = relationship("Teacher", foreign_keys=[current_teacher_id], back_populates="current_lessons")
    group = relationship("Group", back_populates="lessons")
    attendances = relationship("Attendance", back_populates="lesson", cascade="all, delete-orphan")
    replacement = relationship("Replacement", back_populates="lesson", uselist=False)


class Attendance(Base):
    """Посещаемость студента на уроке"""
    __tablename__ = "attendances"
    
    id = Column(Integer, primary_key=True)
    lesson_id = Column(Integer, ForeignKey("lessons.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    status = Column(Enum(AttendanceStatus), nullable=False)
    is_late = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    lesson = relationship("Lesson", back_populates="attendances")
    student = relationship("Student", back_populates="attendances")


class Absence(Base):
    """Отсутствие студента (отмеченное куратором)"""
    __tablename__ = "absences"
    
    id = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    reason = Column(Enum(AbsenceReason), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=True)  # Если None - однодневное отсутствие
    comment = Column(Text, nullable=True)
    is_closed = Column(Boolean, default=False)  # Для больничного - закрыт ли
    medical_cert_file_id = Column(String(255), nullable=True)  # Telegram file_id справки
    closed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    student = relationship("Student", back_populates="absences")


class Replacement(Base):
    """Замена преподавателя"""
    __tablename__ = "replacements"
    
    id = Column(Integer, primary_key=True)
    lesson_id = Column(Integer, ForeignKey("lessons.id"), nullable=False)
    original_teacher_id = Column(Integer, ForeignKey("teachers.id"), nullable=False)
    replacement_teacher_id = Column(Integer, ForeignKey("teachers.id"), nullable=False)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    created_by_id = Column(BigInteger, ForeignKey("users.telegram_id"), nullable=True)  # Кто создал замену
    
    # Relationships
    lesson = relationship("Lesson", back_populates="replacement")
    original_teacher = relationship("Teacher", foreign_keys=[original_teacher_id], back_populates="replacements_taken")
    replacement_teacher = relationship("Teacher", foreign_keys=[replacement_teacher_id], back_populates="replacements_given")



class ConnectionCode(Base):
    """Коды подключения для всех ролей"""
    __tablename__ = "connection_codes"
    
    id = Column(Integer, primary_key=True)
    code = Column(String(20), unique=True, nullable=False)  # Уникальный код
    role = Column(Enum(Role), nullable=False)  # Роль для назначения
    related_entity_id = Column(Integer, nullable=True)  # ID связанной сущности (teacher_id, curator_id и т.д.)
    created_by_id = Column(BigInteger, ForeignKey("users.telegram_id"), nullable=True)  # Кто создал код
    is_used = Column(Boolean, default=False)  # Использован ли код
    used_by_id = Column(BigInteger, ForeignKey("users.telegram_id"), nullable=True)  # Кто использовал код
    used_at = Column(DateTime, nullable=True)  # Когда использован
    expires_at = Column(DateTime, nullable=False)  # Срок действия
    created_at = Column(DateTime, default=datetime.utcnow)


# ========== ARCHIVE MODELS ==========

class Semester(Base):
    """Семестр/Учебный период"""
    __tablename__ = "semesters"
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)  # Например: "Осень 2025", "Весна 2026"
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    is_active = Column(Boolean, default=False)
    closed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    lessons_archive = relationship("LessonArchive", back_populates="semester", cascade="all, delete-orphan")
    attendances_archive = relationship("AttendanceArchive", back_populates="semester", cascade="all, delete-orphan")
    replacements_archive = relationship("ReplacementArchive", back_populates="semester", cascade="all, delete-orphan")


class LessonArchive(Base):
    """Архив уроков"""
    __tablename__ = "lessons_archive"
    
    id = Column(Integer, primary_key=True)
    semester_id = Column(Integer, ForeignKey("semesters.id"), nullable=False)
    
    # Копия полей из Lesson
    original_lesson_id = Column(Integer, nullable=False)  # ID из оригинальной таблицы
    teacher_id = Column(Integer, nullable=False)
    current_teacher_id = Column(Integer, nullable=True)
    group_id = Column(Integer, nullable=False)
    subject = Column(String(255), nullable=False)
    room = Column(String(50), nullable=True)
    date = Column(Date, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    status = Column(String(50), nullable=False)
    is_replaced = Column(Boolean, default=False)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False)
    archived_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    semester = relationship("Semester", back_populates="lessons_archive")
    attendances = relationship("AttendanceArchive", back_populates="lesson", cascade="all, delete-orphan")


class AttendanceArchive(Base):
    """Архив посещаемости"""
    __tablename__ = "attendances_archive"
    
    id = Column(Integer, primary_key=True)
    semester_id = Column(Integer, ForeignKey("semesters.id"), nullable=False)
    lesson_archive_id = Column(Integer, ForeignKey("lessons_archive.id"), nullable=False)
    
    # Копия полей из Attendance
    original_attendance_id = Column(Integer, nullable=False)
    original_lesson_id = Column(Integer, nullable=False)
    student_id = Column(Integer, nullable=False)
    status = Column(String(50), nullable=False)
    is_late = Column(Boolean, default=False)
    created_at = Column(DateTime, nullable=False)
    archived_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    semester = relationship("Semester", back_populates="attendances_archive")
    lesson = relationship("LessonArchive", back_populates="attendances")


class ReplacementArchive(Base):
    """Архив замен"""
    __tablename__ = "replacements_archive"
    
    id = Column(Integer, primary_key=True)
    semester_id = Column(Integer, ForeignKey("semesters.id"), nullable=False)
    
    # Копия полей из Replacement
    original_replacement_id = Column(Integer, nullable=False)
    original_lesson_id = Column(Integer, nullable=False)
    original_teacher_id = Column(Integer, nullable=False)
    replacement_teacher_id = Column(Integer, nullable=False)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False)
    created_by_id = Column(BigInteger, nullable=True)
    archived_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    semester = relationship("Semester", back_populates="replacements_archive")
