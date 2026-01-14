from .common import start_router, language_router, navigation_router, teacher_connection_router, role_connection_router
from .teacher import teacher_router
from .curator import curator_router
from .deputy import deputy_router
from .admin import admin_router
from .system_admin import system_admin_router

__all__ = [
    "start_router",
    "language_router",
    "navigation_router",
    "teacher_connection_router",
    "role_connection_router",
    "teacher_router",
    "curator_router",
    "deputy_router",
    "admin_router",
    "system_admin_router",
]

