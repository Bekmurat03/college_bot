"""
FastAPI backend для Web Admin Panel
"""
from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional

from admin_panel.backend.database import get_session
from admin_panel.backend.schemas import (
    UserResponse,
    UserPendingResponse,
    UserCreate,
    UserUpdate,
    UserRoleAssign,
    UserRoleRemove,
    GroupResponse,
    GroupCreate,
    GroupUpdate,
    TeacherResponse,
    TeacherCreate,
    TeacherUpdate,
    TeacherImportResponse,
    StudentResponse,
    StudentCreate,
    StudentUpdate,
    StudentImportResponse,
    ConnectionCodeCreate,
    ConnectionCodeResponse,
    LessonResponse,
    ScheduleImportResponse,
    ScheduleClearRequest,
    MessageResponse,
    ErrorResponse,
)
from admin_panel.backend.services.users_service import UsersService
from admin_panel.backend.services.groups_service import GroupsService
from admin_panel.backend.services.teachers_service import TeachersService
from admin_panel.backend.services.students_service import StudentsService
from admin_panel.backend.services.schedule_service import ScheduleService

app = FastAPI(
    title="College Admin Panel API",
    description="REST API для Web Admin Panel колледжа",
    version="1.0.0",
)

# CORS middleware для работы со Streamlit
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # В продакшене указать конкретные домены
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ========== Users Endpoints ==========
@app.get("/api/users", response_model=List[UserResponse])
async def get_all_users(session: AsyncSession = Depends(get_session)):
    """Получить всех пользователей"""
    users = await UsersService.get_all_users(session)
    return users


@app.get("/api/users/pending", response_model=List[UserPendingResponse])
async def get_pending_users(session: AsyncSession = Depends(get_session)):
    """Получить pending заявки (пользователи без ролей)"""
    users = await UsersService.get_pending_users(session)
    return users


@app.get("/api/users/{telegram_id}", response_model=UserResponse)
async def get_user(
    telegram_id: int, session: AsyncSession = Depends(get_session)
):
    """Получить пользователя по Telegram ID"""
    user = await UsersService.get_user_by_telegram_id(session, telegram_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден"
        )
    return user


@app.post("/api/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_data: UserCreate, session: AsyncSession = Depends(get_session)
):
    """Создать нового пользователя"""
    # Проверяем, не существует ли уже пользователь
    existing = await UsersService.get_user_by_telegram_id(
        session, user_data.telegram_id
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пользователь с таким Telegram ID уже существует",
        )

    user = await UsersService.create_user(session, user_data)
    return user


@app.put("/api/users/{telegram_id}", response_model=UserResponse)
async def update_user(
    telegram_id: int,
    user_data: UserUpdate,
    session: AsyncSession = Depends(get_session),
):
    """Обновить данные пользователя"""
    user = await UsersService.update_user(session, telegram_id, user_data)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден"
        )
    return user


@app.post("/api/users/assign-role", response_model=UserResponse)
async def assign_role(
    role_data: UserRoleAssign, session: AsyncSession = Depends(get_session)
):
    """Назначить роль пользователю"""
    user = await UsersService.assign_role(session, role_data)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден"
        )
    return user


@app.post("/api/users/remove-role", response_model=UserResponse)
async def remove_role(
    role_data: UserRoleRemove, session: AsyncSession = Depends(get_session)
):
    """Удалить роль у пользователя"""
    user = await UsersService.remove_role(session, role_data)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден"
        )
    return user


@app.post("/api/users/{telegram_id}/toggle-active", response_model=UserResponse)
async def toggle_user_active(
    telegram_id: int, session: AsyncSession = Depends(get_session)
):
    """Переключить статус активности пользователя (блокировка/разблокировка)"""
    user = await UsersService.toggle_user_active(session, telegram_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден"
        )
    return user


# ========== Groups Endpoints ==========
@app.get("/api/groups", response_model=List[GroupResponse])
async def get_all_groups(session: AsyncSession = Depends(get_session)):
    """Получить все группы"""
    groups = await GroupsService.get_all_groups(session)
    return groups


@app.get("/api/groups/{group_id}", response_model=GroupResponse)
async def get_group(group_id: int, session: AsyncSession = Depends(get_session)):
    """Получить группу по ID"""
    group = await GroupsService.get_group_by_id(session, group_id)
    if not group:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Группа не найдена"
        )
    return group


@app.post("/api/groups", response_model=GroupResponse, status_code=status.HTTP_201_CREATED)
async def create_group(
    group_data: GroupCreate, session: AsyncSession = Depends(get_session)
):
    """Создать новую группу"""
    try:
        group = await GroupsService.create_group(session, group_data)
        return group
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        )


@app.put("/api/groups/{group_id}", response_model=GroupResponse)
async def update_group(
    group_id: int,
    group_data: GroupUpdate,
    session: AsyncSession = Depends(get_session),
):
    """Обновить данные группы"""
    try:
        group = await GroupsService.update_group(session, group_id, group_data)
        if not group:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Группа не найдена"
            )
        return group
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        )


@app.delete("/api/groups/{group_id}", response_model=MessageResponse)
async def delete_group(group_id: int, session: AsyncSession = Depends(get_session)):
    """Удалить группу"""
    try:
        success = await GroupsService.delete_group(session, group_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Группа не найдена"
            )
        return MessageResponse(message="Группа успешно удалена")
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        )


# ========== Teachers Endpoints ==========
@app.get("/api/teachers", response_model=List[TeacherResponse])
async def get_all_teachers(session: AsyncSession = Depends(get_session)):
    """Получить всех преподавателей"""
    teachers = await TeachersService.get_all_teachers(session)
    return teachers


@app.get("/api/teachers/{teacher_id}", response_model=TeacherResponse)
async def get_teacher(teacher_id: int, session: AsyncSession = Depends(get_session)):
    """Получить преподавателя по ID"""
    teacher = await TeachersService.get_teacher_by_id(session, teacher_id)
    if not teacher:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Преподаватель не найден"
        )
    return teacher


@app.post("/api/teachers", response_model=TeacherResponse, status_code=status.HTTP_201_CREATED)
async def create_teacher(
    teacher_data: TeacherCreate, session: AsyncSession = Depends(get_session)
):
    """Создать нового преподавателя"""
    try:
        teacher = await TeachersService.create_teacher(
            session,
            full_name=teacher_data.full_name,
            user_id=teacher_data.user_id,
            subjects=teacher_data.subjects or []
        )
        return teacher
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        )


@app.put("/api/teachers/{teacher_id}", response_model=TeacherResponse)
async def update_teacher(
    teacher_id: int,
    teacher_data: TeacherUpdate,
    session: AsyncSession = Depends(get_session),
):
    """Обновить данные преподавателя"""
    try:
        teacher = await TeachersService.update_teacher(
            session,
            teacher_id,
            full_name=teacher_data.full_name,
            user_id=teacher_data.user_id,
            subjects=teacher_data.subjects
        )
        if not teacher:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Преподаватель не найден"
            )
        return teacher
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        )


@app.post("/api/teachers/import", response_model=TeacherImportResponse)
async def import_teachers_file(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_session),
):
    """Импортировать преподавателей из Excel/CSV файла"""
    try:
        file_content = await file.read()
        processed, imported, errors = await TeachersService.import_teachers(
            session, file_content, file.filename or "teachers.xlsx"
        )
        return TeacherImportResponse(
            processed=processed,
            imported=imported,
            errors=errors
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        )


@app.get("/api/teachers/template/download")
async def download_teachers_template():
    """Скачать шаблон Excel для импорта преподавателей"""
    template_bytes = TeachersService.generate_template()
    return Response(
        content=template_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=teachers_template.xlsx"}
    )


@app.post("/api/teachers/{teacher_id}/generate-code")
async def generate_teacher_connection_code(
    teacher_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Генерировать код подключения для преподавателя"""
    from admin_panel.backend.schemas import TeacherConnectionCodeResponse
    
    teacher = await TeachersService.get_teacher_by_id(session, teacher_id)
    if not teacher:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Преподаватель не найден"
        )
    
    # Проверяем, не подключён ли уже
    if teacher.is_connected and teacher.user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Преподаватель уже подключён к Telegram"
        )
    
    # Генерируем код
    code = await TeachersService.generate_connection_code(session, teacher_id)
    if not code:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Не удалось сгенерировать код"
        )
    
    return TeacherConnectionCodeResponse(
        teacher_id=teacher.id,
        full_name=teacher.full_name,
        connection_code=code,
        is_connected=teacher.is_connected
    )


@app.post("/api/teachers/{teacher_id}/disconnect")
async def disconnect_teacher_from_telegram(
    teacher_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Отключить преподавателя от Telegram"""
    from admin_panel.backend.schemas import TeacherDisconnectResponse
    
    teacher = await TeachersService.get_teacher_by_id(session, teacher_id)
    if not teacher:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Преподаватель не найден"
        )
    
    success, message = await TeachersService.disconnect_teacher(session, teacher_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message
        )
    
    return TeacherDisconnectResponse(
        success=success,
        message=message
    )


@app.get("/api/teachers/{teacher_id}/connection-status")
async def get_teacher_connection_status(
    teacher_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Получить статус подключения преподавателя"""
    status_info = await TeachersService.get_connection_status(session, teacher_id)
    
    if not status_info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Преподаватель не найден"
        )
    
    return status_info


# ========== Students Endpoints ==========
@app.get("/api/students", response_model=List[StudentResponse])
async def get_all_students(
    group_id: Optional[int] = None,
    session: AsyncSession = Depends(get_session)
):
    """Получить всех студентов (с фильтром по группе)"""
    students = await StudentsService.get_all_students(session, group_id)
    # Преобразуем студентов для правильной сериализации
    result = []
    for student in students:
        student_dict = {
            "id": student.id,
            "full_name": student.full_name,
            "iin": student.iin,
            "gender": student.gender,
            "date_of_birth": student.date_of_birth.isoformat() if student.date_of_birth else None,
            "group_id": student.group_id,
            "created_at": student.created_at.isoformat() if student.created_at else None,
            "group": {
                "id": student.group.id if student.group else None,
                "name": student.group.name if student.group else None,
                "code": student.group.code if student.group else None,
            } if student.group else None,
            "group_name": student.group.name if student.group else None,
        }
        result.append(student_dict)
    return result


@app.get("/api/students/{student_id}", response_model=StudentResponse)
async def get_student(student_id: int, session: AsyncSession = Depends(get_session)):
    """Получить студента по ID"""
    student = await StudentsService.get_student_by_id(session, student_id)
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Студент не найден"
        )
    # Преобразуем для ответа
    return {
        "id": student.id,
        "full_name": student.full_name,
        "iin": student.iin,
        "gender": student.gender,
        "date_of_birth": student.date_of_birth.isoformat() if student.date_of_birth else None,
        "group_id": student.group_id,
        "created_at": student.created_at.isoformat() if student.created_at else None,
        "group": {
            "id": student.group.id if student.group else None,
            "name": student.group.name if student.group else None,
            "code": student.group.code if student.group else None,
        } if student.group else None,
        "group_name": student.group.name if student.group else None,
    }


@app.post("/api/students", response_model=StudentResponse, status_code=status.HTTP_201_CREATED)
async def create_student(
    student_data: StudentCreate,
    session: AsyncSession = Depends(get_session),
):
    """Создать нового студента"""
    try:
        student = await StudentsService.create_student(
            session,
            full_name=student_data.full_name,
            group_id=student_data.group_id,
            iin=student_data.iin,
            gender=student_data.gender,
            date_of_birth=student_data.date_of_birth
        )
        # Преобразуем для ответа
        return {
            "id": student.id,
            "full_name": student.full_name,
            "iin": student.iin,
            "gender": student.gender,
            "date_of_birth": student.date_of_birth.isoformat() if student.date_of_birth else None,
            "group_id": student.group_id,
            "created_at": student.created_at.isoformat() if student.created_at else None,
            "group": {
                "id": student.group.id if student.group else None,
                "name": student.group.name if student.group else None,
                "code": student.group.code if student.group else None,
            } if student.group else None,
            "group_name": student.group.name if student.group else None,
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        )


@app.put("/api/students/{student_id}", response_model=StudentResponse)
async def update_student(
    student_id: int,
    student_data: StudentUpdate,
    session: AsyncSession = Depends(get_session),
):
    """Обновить данные студента"""
    try:
        student = await StudentsService.update_student(
            session,
            student_id,
            full_name=student_data.full_name,
            iin=student_data.iin,
            gender=student_data.gender,
            date_of_birth=student_data.date_of_birth,
            group_id=student_data.group_id
        )
        if not student:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Студент не найден"
            )
        # Преобразуем для ответа
        return {
            "id": student.id,
            "full_name": student.full_name,
            "iin": student.iin,
            "gender": student.gender,
            "date_of_birth": student.date_of_birth.isoformat() if student.date_of_birth else None,
            "group_id": student.group_id,
            "created_at": student.created_at.isoformat() if student.created_at else None,
            "group": {
                "id": student.group.id if student.group else None,
                "name": student.group.name if student.group else None,
                "code": student.group.code if student.group else None,
            } if student.group else None,
            "group_name": student.group.name if student.group else None,
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        )


@app.delete("/api/students/{student_id}", response_model=MessageResponse)
async def delete_student(student_id: int, session: AsyncSession = Depends(get_session)):
    """Удалить студента"""
    try:
        success = await StudentsService.delete_student(session, student_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Студент не найден"
            )
        return MessageResponse(message="Студент успешно удалён")
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        )


@app.post("/api/students/import", response_model=StudentImportResponse)
async def import_students_file(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_session),
):
    """Импортировать студентов из Excel/CSV файла"""
    try:
        file_content = await file.read()
        processed, imported, errors = await StudentsService.import_students(
            session, file_content, file.filename or "students.xlsx"
        )
        return StudentImportResponse(
            processed=processed,
            imported=imported,
            errors=errors
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        )


@app.get("/api/students/template/download")
async def download_students_template():
    """Скачать шаблон Excel для импорта студентов"""
    template_bytes = StudentsService.generate_template()
    return Response(
        content=template_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=students_template.xlsx"}
    )


# ========== Schedule Endpoints ==========
@app.get("/api/schedule", response_model=List[LessonResponse])
async def get_schedule(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    group_id: Optional[int] = None,
    teacher_id: Optional[int] = None,
    session: AsyncSession = Depends(get_session)
):
    """Получить расписание с фильтрами"""
    from datetime import date as date_type
    
    # Парсинг дат
    parsed_date_from = None
    parsed_date_to = None
    
    if date_from:
        try:
            parsed_date_from = date_type.fromisoformat(date_from)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Неверный формат даты date_from: {date_from}"
            )
    
    if date_to:
        try:
            parsed_date_to = date_type.fromisoformat(date_to)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Неверный формат даты date_to: {date_to}"
            )
    
    lessons = await ScheduleService.get_all_lessons(
        session,
        date_from=parsed_date_from,
        date_to=parsed_date_to,
        group_id=group_id,
        teacher_id=teacher_id
    )
    
    # Преобразуем для ответа
    result = []
    for lesson in lessons:
        lesson_dict = {
            "id": lesson.id,
            "teacher_id": lesson.teacher_id,
            "group_id": lesson.group_id,
            "subject": lesson.subject,
            "room": lesson.room,
            "date": lesson.date.isoformat(),
            "start_time": lesson.start_time.isoformat(),
            "end_time": lesson.end_time.isoformat(),
            "status": lesson.status.value if hasattr(lesson.status, 'value') else lesson.status,
            "created_at": lesson.created_at.isoformat() if lesson.created_at else None,
            "teacher_name": lesson.teacher.full_name if lesson.teacher else None,
            "group_name": lesson.group.name if lesson.group else None,
        }
        result.append(lesson_dict)
    
    return result


@app.post("/api/schedule/import", response_model=ScheduleImportResponse)
async def import_schedule_file(
    file: UploadFile = File(...),
    clear_existing: bool = False,
    session: AsyncSession = Depends(get_session),
):
    """Импортировать расписание из Excel/CSV файла"""
    try:
        file_content = await file.read()
        processed, imported, errors = await ScheduleService.import_schedule(
            session, file_content, file.filename or "schedule.xlsx", clear_existing
        )
        
        # Преобразуем ошибки в правильный формат
        formatted_errors = []
        for error in errors:
            formatted_errors.append({
                "row": error.get("row", 0),
                "error": str(error.get("error", "Unknown error"))
            })
        
        return ScheduleImportResponse(
            processed=processed,
            imported=imported,
            errors=formatted_errors
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка импорта: {str(e)}"
        )


@app.post("/api/schedule/clear", response_model=MessageResponse)
async def clear_schedule(
    clear_data: ScheduleClearRequest,
    session: AsyncSession = Depends(get_session)
):
    """Очистить расписание за период"""
    try:
        count = await ScheduleService.clear_schedule(
            session,
            date_from=clear_data.date_from,
            date_to=clear_data.date_to
        )
        return MessageResponse(message=f"Удалено занятий: {count}")
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@app.get("/api/schedule/template/download")
async def download_schedule_template():
    """Скачать шаблон Excel для импорта расписания"""
    template_bytes = ScheduleService.generate_template()
    return Response(
        content=template_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=schedule_template.xlsx"}
    )


# ========== Reports & Analytics Endpoints ==========
@app.get("/api/reports/today")
async def get_today_report(session: AsyncSession = Depends(get_session)):
    """Получить отчёт за сегодня"""
    from admin_panel.backend.services.reports_service import ReportsService
    
    try:
        report = await ReportsService.get_today_report(session)
        return report
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@app.get("/api/reports/groups")
async def get_groups_report(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    session: AsyncSession = Depends(get_session)
):
    """Получить отчёт по группам"""
    from admin_panel.backend.services.reports_service import ReportsService
    from datetime import date
    
    try:
        start = date.fromisoformat(start_date) if start_date else None
        end = date.fromisoformat(end_date) if end_date else None
        
        report = await ReportsService.get_groups_report(session, start, end)
        return report
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date format. Use YYYY-MM-DD"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@app.get("/api/reports/teachers")
async def get_teachers_report(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    session: AsyncSession = Depends(get_session)
):
    """Получить отчёт по преподавателям"""
    from admin_panel.backend.services.reports_service import ReportsService
    from datetime import date
    
    try:
        start = date.fromisoformat(start_date) if start_date else None
        end = date.fromisoformat(end_date) if end_date else None
        
        report = await ReportsService.get_teachers_report(session, start, end)
        return report
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date format. Use YYYY-MM-DD"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@app.get("/api/reports/replacements")
async def get_replacements_report(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    session: AsyncSession = Depends(get_session)
):
    """Получить отчёт по заменам"""
    from admin_panel.backend.services.reports_service import ReportsService
    from datetime import date
    
    try:
        start = date.fromisoformat(start_date) if start_date else None
        end = date.fromisoformat(end_date) if end_date else None
        
        report = await ReportsService.get_replacements_report(session, start, end)
        return report
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date format. Use YYYY-MM-DD"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@app.get("/api/reports/workload/export")
async def export_workload_report(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    session: AsyncSession = Depends(get_session)
):
    """Экспортировать отчёт по нагрузке преподавателей в Excel"""
    from admin_panel.backend.services.workload_export_service import WorkloadExportService
    from datetime import date
    
    try:
        start = date.fromisoformat(start_date) if start_date else None
        end = date.fromisoformat(end_date) if end_date else None
        
        # Генерируем Excel
        excel_bytes = await WorkloadExportService.generate_workload_excel(session, start, end)
        
        # Получаем имя файла
        filename = WorkloadExportService.get_filename(start, end)
        
        return Response(
            content=excel_bytes,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date format. Use YYYY-MM-DD"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@app.get("/api/reports/attendance/export")
async def export_attendance_report(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    session: AsyncSession = Depends(get_session)
):
    """Экспортировать отчёт по посещаемости студентов в Excel"""
    from admin_panel.backend.services.attendance_export_service import AttendanceExportService
    from datetime import date
    
    try:
        start = date.fromisoformat(start_date) if start_date else None
        end = date.fromisoformat(end_date) if end_date else None
        
        # Генерируем Excel
        excel_bytes = await AttendanceExportService.generate_attendance_excel(session, start, end)
        
        # Получаем имя файла
        filename = AttendanceExportService.get_filename(start, end)
        
        return Response(
            content=excel_bytes,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date format. Use YYYY-MM-DD"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# ========== Semester & Archive Endpoints ==========
@app.post("/api/semester/close")
async def close_semester(
    semester_data: dict,
    session: AsyncSession = Depends(get_session)
):
    """Закрыть текущий семестр и создать архив"""
    from admin_panel.backend.services.semester_service import SemesterService
    from datetime import date
    
    try:
        semester_name = semester_data.get("name")
        start_date_str = semester_data.get("start_date")
        end_date_str = semester_data.get("end_date")
        
        if not semester_name or not start_date_str or not end_date_str:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing required fields: name, start_date, end_date"
            )
        
        start_date = date.fromisoformat(start_date_str)
        end_date = date.fromisoformat(end_date_str)
        
        result = await SemesterService.close_semester(
            session,
            semester_name,
            start_date,
            end_date
        )
        
        if result.get("success"):
            return result
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result.get("error", "Unknown error")
            )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date format. Use YYYY-MM-DD"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@app.get("/api/semester/list")
async def get_semesters_list(session: AsyncSession = Depends(get_session)):
    """Получить список всех семестров"""
    from admin_panel.backend.services.semester_service import SemesterService
    
    try:
        semesters = await SemesterService.get_semesters_list(session)
        return semesters
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@app.get("/api/semester/{semester_id}/report")
async def get_semester_report(
    semester_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Получить отчёт по семестру"""
    from admin_panel.backend.services.semester_service import SemesterService
    
    try:
        report = await SemesterService.get_semester_report(session, semester_id)
        
        if report is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Semester not found"
            )
        
        return report
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# ========== Health Check ==========
@app.get("/health")
async def health_check_root():
    """Проверка работоспособности API (для Docker healthcheck)"""
    return {"status": "ok", "service": "backend"}


@app.get("/api/health")
async def health_check():
    """Проверка работоспособности API"""
    return {"status": "ok", "service": "backend"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)



# ========== Connection Codes Endpoints ==========
@app.post("/api/connection-codes", status_code=status.HTTP_201_CREATED)
async def create_connection_code(
    code_data: ConnectionCodeCreate,
    session: AsyncSession = Depends(get_session)
):
    """Создать код подключения"""
    from admin_panel.backend.schemas import ConnectionCodeResponse
    import sys
    from pathlib import Path
    BASE_DIR = Path(__file__).resolve().parent.parent.parent
    sys.path.insert(0, str(BASE_DIR))
    
    from bot.services.connection_code_service import ConnectionCodeService
    from bot.database.models import Role
    
    try:
        # Преобразуем строку роли в enum
        role_map = {
            "teacher": Role.TEACHER,
            "curator": Role.CURATOR,
            "deputy": Role.DEPUTY,
            "admin": Role.ADMIN,
            "system_admin": Role.SYSTEM_ADMIN
        }
        
        role = role_map.get(code_data.role.lower())
        if not role:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Неверная роль: {code_data.role}"
            )
        
        # Создаём код
        connection_code = await ConnectionCodeService.create_connection_code(
            session=session,
            role=role,
            related_entity_id=code_data.related_entity_id,
            expiration_days=code_data.expiration_days
        )
        
        return ConnectionCodeResponse(
            id=connection_code.id,
            code=connection_code.code,
            role=connection_code.role.value,
            related_entity_id=connection_code.related_entity_id,
            is_used=connection_code.is_used,
            used_by_id=connection_code.used_by_id,
            used_at=connection_code.used_at,
            expires_at=connection_code.expires_at,
            created_at=connection_code.created_at
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@app.get("/api/connection-codes")
async def get_connection_codes(
    role: Optional[str] = None,
    include_used: bool = False,
    session: AsyncSession = Depends(get_session)
):
    """Получить коды подключения"""
    from admin_panel.backend.schemas import ConnectionCodeResponse
    import sys
    from pathlib import Path
    BASE_DIR = Path(__file__).resolve().parent.parent.parent
    sys.path.insert(0, str(BASE_DIR))
    
    from bot.services.connection_code_service import ConnectionCodeService
    from bot.database.models import Role
    
    try:
        role_enum = None
        if role:
            role_map = {
                "teacher": Role.TEACHER,
                "curator": Role.CURATOR,
                "deputy": Role.DEPUTY,
                "admin": Role.ADMIN,
                "system_admin": Role.SYSTEM_ADMIN
            }
            role_enum = role_map.get(role.lower())
        
        codes = await ConnectionCodeService.get_active_codes(
            session=session,
            role=role_enum,
            include_used=include_used
        )
        
        return [
            ConnectionCodeResponse(
                id=code.id,
                code=code.code,
                role=code.role.value,
                related_entity_id=code.related_entity_id,
                is_used=code.is_used,
                used_by_id=code.used_by_id,
                used_at=code.used_at,
                expires_at=code.expires_at,
                created_at=code.created_at
            )
            for code in codes
        ]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@app.delete("/api/connection-codes/{code_id}")
async def delete_connection_code(
    code_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Удалить код подключения"""
    import sys
    from pathlib import Path
    BASE_DIR = Path(__file__).resolve().parent.parent.parent
    sys.path.insert(0, str(BASE_DIR))
    
    from bot.services.connection_code_service import ConnectionCodeService
    
    success = await ConnectionCodeService.delete_code(session, code_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Код не найден"
        )
    
    return {"message": "Код удалён"}


@app.post("/api/connection-codes/cleanup")
async def cleanup_expired_codes(session: AsyncSession = Depends(get_session)):
    """Удалить истёкшие коды"""
    import sys
    from pathlib import Path
    BASE_DIR = Path(__file__).resolve().parent.parent.parent
    sys.path.insert(0, str(BASE_DIR))
    
    from bot.services.connection_code_service import ConnectionCodeService
    
    count = await ConnectionCodeService.cleanup_expired_codes(session)
    
    return {"message": f"Удалено истёкших кодов: {count}", "count": count}
