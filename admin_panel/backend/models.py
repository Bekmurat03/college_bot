"""
Импорт моделей из основного проекта
"""
from pathlib import Path
import sys

# Добавляем корневую директорию проекта в путь
BASE_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE_DIR))

# Импортируем все модели из основного проекта
from bot.database.models import (
    Base,
    Role,
    AbsenceReason,
    LessonStatus,
    AttendanceStatus,
    User,
    UserRole,
    Teacher,
    TeacherSubject,
    Group,
    Student,
    Curator,
    Lesson,
    Attendance,
    Absence,
    Replacement,
)

__all__ = [
    "Base",
    "Role",
    "AbsenceReason",
    "LessonStatus",
    "AttendanceStatus",
    "User",
    "UserRole",
    "Teacher",
    "TeacherSubject",
    "Group",
    "Student",
    "Curator",
    "Lesson",
    "Attendance",
    "Absence",
    "Replacement",
]
