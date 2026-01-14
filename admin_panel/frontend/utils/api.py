"""
Утилиты для работы с API
"""
import requests
from typing import Optional, Dict, Any
from admin_panel.frontend.config import API_BASE_URL


def api_request(
    method: str,
    endpoint: str,
    data: Optional[Dict[str, Any]] = None,
    params: Optional[Dict[str, Any]] = None,
) -> Optional[Dict[str, Any]]:
    """
    Выполнить запрос к API
    
    Args:
        method: HTTP метод (GET, POST, PUT, DELETE)
        endpoint: Endpoint API (например, "/api/users")
        data: Данные для отправки (для POST/PUT)
        params: Query параметры
    
    Returns:
        JSON ответ или dict с "error" в случае ошибки
    """
    url = f"{API_BASE_URL}{endpoint}"
    
    try:
        if method == "GET":
            response = requests.get(url, params=params, timeout=10)
        elif method == "POST":
            response = requests.post(url, json=data, timeout=10)
        elif method == "PUT":
            response = requests.put(url, json=data, timeout=10)
        elif method == "DELETE":
            response = requests.delete(url, timeout=10)
        else:
            return {"error": f"Неподдерживаемый метод: {method}"}
        
        response.raise_for_status()
        # Если ответ пустой (например, для DELETE)
        if response.status_code == 204 or not response.content:
            return {"message": "Успешно"}
        return response.json()
    except requests.exceptions.HTTPError as e:
        # Пытаемся получить детали ошибки из ответа
        try:
            error_detail = e.response.json().get("detail", str(e))
        except:
            error_detail = str(e)
        return {"error": error_detail}
    except requests.exceptions.RequestException as e:
        return {"error": f"Ошибка подключения: {str(e)}"}


def get_all_users():
    """Получить всех пользователей"""
    return api_request("GET", "/api/users")


def get_pending_users():
    """Получить pending заявки"""
    return api_request("GET", "/api/users/pending")


def assign_role(telegram_id: int, role: str):
    """Назначить роль пользователю"""
    return api_request("POST", "/api/users/assign-role", data={
        "telegram_id": telegram_id,
        "role": role
    })


def remove_role(telegram_id: int, role: str):
    """Удалить роль у пользователя"""
    return api_request("POST", "/api/users/remove-role", data={
        "telegram_id": telegram_id,
        "role": role
    })


def toggle_user_active(telegram_id: int):
    """Переключить статус активности пользователя"""
    return api_request("POST", f"/api/users/{telegram_id}/toggle-active")


def get_all_groups():
    """Получить все группы"""
    return api_request("GET", "/api/groups")


def create_group(group_data: Dict[str, Any]):
    """Создать новую группу"""
    return api_request("POST", "/api/groups", data=group_data)


def update_group(group_id: int, group_data: Dict[str, Any]):
    """Обновить группу"""
    return api_request("PUT", f"/api/groups/{group_id}", data=group_data)


def delete_group(group_id: int):
    """Удалить группу"""
    return api_request("DELETE", f"/api/groups/{group_id}")


# ========== Teachers Functions ==========
def get_all_teachers():
    """Получить всех преподавателей"""
    return api_request("GET", "/api/teachers")


def get_teacher(teacher_id: int):
    """Получить преподавателя по ID"""
    return api_request("GET", f"/api/teachers/{teacher_id}")


def create_teacher(teacher_data: Dict[str, Any]):
    """Создать нового преподавателя"""
    return api_request("POST", "/api/teachers", data=teacher_data)


def update_teacher(teacher_id: int, teacher_data: Dict[str, Any]):
    """Обновить преподавателя"""
    return api_request("PUT", f"/api/teachers/{teacher_id}", data=teacher_data)


def import_teachers_file(file_path: str) -> Dict[str, Any]:
    """Импортировать преподавателей из файла"""
    url = f"{API_BASE_URL}/api/teachers/import"
    try:
        with open(file_path, 'rb') as f:
            files = {'file': (file_path.split('/')[-1], f, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')}
            response = requests.post(url, files=files, timeout=30)
            response.raise_for_status()
            return response.json()
    except requests.exceptions.HTTPError as e:
        try:
            error_detail = e.response.json().get("detail", str(e))
        except:
            error_detail = str(e)
        return {"error": error_detail}
    except requests.exceptions.RequestException as e:
        return {"error": f"Ошибка подключения: {str(e)}"}


def import_teachers_bytes(file_content: bytes, filename: str) -> Dict[str, Any]:
    """Импортировать преподавателей из байтов файла"""
    url = f"{API_BASE_URL}/api/teachers/import"
    try:
        files = {'file': (filename, file_content, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')}
        response = requests.post(url, files=files, timeout=30)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        try:
            error_detail = e.response.json().get("detail", str(e))
        except:
            error_detail = str(e)
        return {"error": error_detail}
    except requests.exceptions.RequestException as e:
        return {"error": f"Ошибка подключения: {str(e)}"}


def download_teachers_template() -> bytes:
    """Скачать шаблон Excel для импорта преподавателей"""
    url = f"{API_BASE_URL}/api/teachers/template/download"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.content
    except requests.exceptions.RequestException as e:
        return None


# ========== Students Functions ==========
def get_all_students(group_id: Optional[int] = None):
    """Получить всех студентов (с фильтром по группе)"""
    params = {"group_id": group_id} if group_id else None
    return api_request("GET", "/api/students", params=params)


def get_student(student_id: int):
    """Получить студента по ID"""
    return api_request("GET", f"/api/students/{student_id}")


def create_student(student_data: Dict[str, Any]):
    """Создать нового студента"""
    return api_request("POST", "/api/students", data=student_data)


def update_student(student_id: int, student_data: Dict[str, Any]):
    """Обновить студента"""
    return api_request("PUT", f"/api/students/{student_id}", data=student_data)


def delete_student(student_id: int):
    """Удалить студента"""
    return api_request("DELETE", f"/api/students/{student_id}")


def import_students_bytes(file_content: bytes, filename: str) -> Dict[str, Any]:
    """Импортировать студентов из байтов файла"""
    url = f"{API_BASE_URL}/api/students/import"
    try:
        files = {'file': (filename, file_content, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')}
        response = requests.post(url, files=files, timeout=30)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        try:
            error_detail = e.response.json().get("detail", str(e))
        except:
            error_detail = str(e)
        return {"error": error_detail}
    except requests.exceptions.RequestException as e:
        return {"error": f"Ошибка подключения: {str(e)}"}


def download_students_template() -> bytes:
    """Скачать шаблон Excel для импорта студентов"""
    url = f"{API_BASE_URL}/api/students/template/download"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.content
    except requests.exceptions.RequestException as e:
        return None


# ========== Schedule Functions ==========
def get_schedule(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    group_id: Optional[int] = None,
    teacher_id: Optional[int] = None
):
    """Получить расписание с фильтрами"""
    params = {}
    if date_from:
        params["date_from"] = date_from
    if date_to:
        params["date_to"] = date_to
    if group_id:
        params["group_id"] = group_id
    if teacher_id:
        params["teacher_id"] = teacher_id
    
    return api_request("GET", "/api/schedule", params=params)


def import_schedule_bytes(file_content: bytes, filename: str, clear_existing: bool = False) -> Dict[str, Any]:
    """Импортировать расписание из байтов файла"""
    url = f"{API_BASE_URL}/api/schedule/import?clear_existing={'true' if clear_existing else 'false'}"
    try:
        files = {'file': (filename, file_content, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')}
        response = requests.post(url, files=files, timeout=60)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        try:
            error_detail = e.response.json().get("detail", str(e))
        except:
            error_detail = str(e)
        return {"error": error_detail}
    except requests.exceptions.RequestException as e:
        return {"error": f"Ошибка подключения: {str(e)}"}


def clear_schedule(date_from: Optional[str] = None, date_to: Optional[str] = None) -> Dict[str, Any]:
    """Очистить расписание за период"""
    data = {}
    if date_from:
        data["date_from"] = date_from
    if date_to:
        data["date_to"] = date_to
    
    return api_request("POST", "/api/schedule/clear", data=data)


def download_schedule_template() -> bytes:
    """Скачать шаблон Excel для импорта расписания"""
    url = f"{API_BASE_URL}/api/schedule/template/download"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.content
    except requests.exceptions.RequestException as e:
        return None



# ========== Teacher Connection Functions ==========
def generate_teacher_connection_code(teacher_id: int) -> Dict[str, Any]:
    """Генерировать код подключения для преподавателя"""
    return api_request("POST", f"/api/teachers/{teacher_id}/generate-code")


def disconnect_teacher_from_telegram(teacher_id: int) -> Dict[str, Any]:
    """Отключить преподавателя от Telegram"""
    return api_request("POST", f"/api/teachers/{teacher_id}/disconnect")


def get_teacher_connection_status(teacher_id: int) -> Dict[str, Any]:
    """Получить статус подключения преподавателя"""
    return api_request("GET", f"/api/teachers/{teacher_id}/connection-status")



# ========== Connection Codes Functions ==========
def create_connection_code(code_data: Dict[str, Any]) -> Dict[str, Any]:
    """Создать код подключения"""
    return api_request("POST", "/api/connection-codes", data=code_data)


def get_connection_codes(role: Optional[str] = None, include_used: bool = False) -> Dict[str, Any]:
    """Получить коды подключения"""
    params = {}
    if role:
        params["role"] = role
    if include_used:
        params["include_used"] = "true"
    return api_request("GET", "/api/connection-codes", params=params)


def delete_connection_code(code_id: int) -> Dict[str, Any]:
    """Удалить код подключения"""
    return api_request("DELETE", f"/api/connection-codes/{code_id}")


def cleanup_expired_codes() -> Dict[str, Any]:
    """Удалить истёкшие коды"""
    return api_request("POST", "/api/connection-codes/cleanup")



# ========== Reports Functions ==========
def get_today_report() -> Optional[Dict[str, Any]]:
    """Получить отчёт за сегодня"""
    return api_request("GET", "/api/reports/today")


def get_groups_report(start_date: Optional[str] = None, end_date: Optional[str] = None) -> Optional[list]:
    """Получить отчёт по группам"""
    params = {}
    if start_date:
        params["start_date"] = start_date
    if end_date:
        params["end_date"] = end_date
    return api_request("GET", "/api/reports/groups", params=params)


def get_teachers_report(start_date: Optional[str] = None, end_date: Optional[str] = None) -> Optional[list]:
    """Получить отчёт по преподавателям"""
    params = {}
    if start_date:
        params["start_date"] = start_date
    if end_date:
        params["end_date"] = end_date
    return api_request("GET", "/api/reports/teachers", params=params)


def get_replacements_report(start_date: Optional[str] = None, end_date: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Получить отчёт по заменам"""
    params = {}
    if start_date:
        params["start_date"] = start_date
    if end_date:
        params["end_date"] = end_date
    return api_request("GET", "/api/reports/replacements", params=params)



def download_workload_export(start_date: Optional[str] = None, end_date: Optional[str] = None) -> Optional[bytes]:
    """Скачать Excel-отчёт по нагрузке преподавателей"""
    params = {}
    if start_date:
        params["start_date"] = start_date
    if end_date:
        params["end_date"] = end_date
    
    url = f"{API_BASE_URL}/api/reports/workload/export"
    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        return response.content
    except requests.exceptions.RequestException as e:
        return None


def download_attendance_export(start_date: Optional[str] = None, end_date: Optional[str] = None) -> Optional[bytes]:
    """Скачать Excel-отчёт по посещаемости студентов"""
    params = {}
    if start_date:
        params["start_date"] = start_date
    if end_date:
        params["end_date"] = end_date
    
    url = f"{API_BASE_URL}/api/reports/attendance/export"
    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        return response.content
    except requests.exceptions.RequestException as e:
        return None



# ========== Semester Functions ==========
def close_semester(semester_name: str, start_date: str, end_date: str) -> Optional[Dict[str, Any]]:
    """Закрыть семестр и создать архив"""
    data = {
        "name": semester_name,
        "start_date": start_date,
        "end_date": end_date
    }
    return api_request("POST", "/api/semester/close", data=data)


def get_semesters_list() -> Optional[list]:
    """Получить список семестров"""
    return api_request("GET", "/api/semester/list")


def get_semester_report(semester_id: int) -> Optional[Dict[str, Any]]:
    """Получить отчёт по семестру"""
    return api_request("GET", f"/api/semester/{semester_id}/report")
