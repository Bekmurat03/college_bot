"""
Pydantic схемы для API
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, date, time
from admin_panel.backend.models import Role


# ========== User Schemas ==========
class UserRoleSchema(BaseModel):
    role: Role
    created_at: datetime

    class Config:
        from_attributes = True


class UserBase(BaseModel):
    telegram_id: int
    full_name: Optional[str] = None
    username: Optional[str] = None
    language: str = "kk"
    active_role: Optional[Role] = None
    is_active: bool = True


class UserCreate(BaseModel):
    telegram_id: int
    full_name: Optional[str] = None
    username: Optional[str] = None
    language: str = "kk"


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    username: Optional[str] = None
    language: Optional[str] = None
    active_role: Optional[Role] = None
    is_active: Optional[bool] = None


class UserResponse(UserBase):
    roles: List[UserRoleSchema] = []
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class UserPendingResponse(BaseModel):
    """Заявка на регистрацию (пользователь без ролей)"""
    telegram_id: int
    full_name: Optional[str] = None
    username: Optional[str] = None
    language: str
    created_at: datetime

    class Config:
        from_attributes = True


class UserRoleAssign(BaseModel):
    """Назначение роли пользователю"""
    telegram_id: int
    role: Role


class UserRoleRemove(BaseModel):
    """Удаление роли у пользователя"""
    telegram_id: int
    role: Role


# ========== Group Schemas ==========
class GroupBase(BaseModel):
    code: str = Field(..., description="Код группы (например: 1302001)")
    name: str = Field(..., description="Название группы")
    specialty: str = Field(..., description="Специальность")
    year: int = Field(..., description="Год набора")
    study_form: str = Field(..., description="Форма обучения: Бюджет или Платное")


class GroupCreate(GroupBase):
    pass


class GroupUpdate(BaseModel):
    code: Optional[str] = None
    name: Optional[str] = None
    specialty: Optional[str] = None
    year: Optional[int] = None
    study_form: Optional[str] = None


class GroupResponse(GroupBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


# ========== Teacher Schemas ==========
class TeacherSubjectResponse(BaseModel):
    id: int
    subject: str
    created_at: datetime

    class Config:
        from_attributes = True


class TeacherBase(BaseModel):
    full_name: str
    user_id: Optional[int] = None  # Telegram ID


class TeacherCreate(TeacherBase):
    subjects: List[str] = []  # Список предметов


class TeacherUpdate(BaseModel):
    full_name: Optional[str] = None
    user_id: Optional[int] = None
    subjects: Optional[List[str]] = None  # Обновление предметов


class TeacherResponse(TeacherBase):
    id: int
    subjects: List[TeacherSubjectResponse] = []
    is_connected: bool = False
    connection_code: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class TeacherImportResponse(BaseModel):
    """Ответ на импорт преподавателей"""
    processed: int
    imported: int
    errors: List[Dict[str, str]]


class TeacherConnectionCodeResponse(BaseModel):
    """Ответ с кодом подключения"""
    teacher_id: int
    full_name: str
    connection_code: str
    is_connected: bool


class TeacherDisconnectResponse(BaseModel):
    """Ответ на отключение преподавателя"""
    success: bool
    message: str


# ========== Student Schemas ==========
class StudentBase(BaseModel):
    full_name: str
    iin: Optional[str] = None
    gender: Optional[str] = None
    date_of_birth: Optional[date] = None
    group_id: int


class StudentCreate(StudentBase):
    pass


class StudentUpdate(BaseModel):
    full_name: Optional[str] = None
    iin: Optional[str] = None
    gender: Optional[str] = None
    date_of_birth: Optional[date] = None
    group_id: Optional[int] = None


class StudentResponse(StudentBase):
    id: int
    created_at: datetime
    group_name: Optional[str] = None  # Название группы

    class Config:
        from_attributes = True


class StudentImportResponse(BaseModel):
    """Ответ на импорт студентов"""
    processed: int
    imported: int
    errors: List[Dict[str, str]]


# ========== Schedule Schemas ==========
class LessonBase(BaseModel):
    teacher_id: int
    group_id: int
    subject: str
    room: Optional[str] = None
    date: date
    start_time: time
    end_time: time


class LessonCreate(LessonBase):
    pass


class LessonResponse(LessonBase):
    id: int
    status: str
    is_replaced: bool = False
    current_teacher_id: Optional[int] = None
    created_at: datetime
    teacher_name: Optional[str] = None
    group_name: Optional[str] = None

    class Config:
        from_attributes = True
        json_encoders = {
            date: lambda v: v.isoformat() if v else None,
            time: lambda v: v.isoformat() if v else None,
            datetime: lambda v: v.isoformat() if v else None,
        }


class ScheduleImportResponse(BaseModel):
    """Ответ на импорт расписания"""
    processed: int
    imported: int
    errors: List[Dict[str, Any]]  # Изменено с Dict[str, str] на Dict[str, Any]


class ScheduleClearRequest(BaseModel):
    """Запрос на очистку расписания"""
    date_from: Optional[date] = None
    date_to: Optional[date] = None


# ========== Common Schemas ==========
class MessageResponse(BaseModel):
    message: str


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None



# ========== Connection Code Schemas ==========
class ConnectionCodeCreate(BaseModel):
    """Создание кода подключения"""
    role: str  # teacher, curator, deputy, admin
    related_entity_id: Optional[int] = None
    expiration_days: int = 7


class ConnectionCodeResponse(BaseModel):
    """Ответ с кодом подключения"""
    id: int
    code: str
    role: str
    related_entity_id: Optional[int] = None
    is_used: bool
    used_by_id: Optional[int] = None
    used_at: Optional[datetime] = None
    expires_at: datetime
    created_at: datetime

    class Config:
        from_attributes = True
