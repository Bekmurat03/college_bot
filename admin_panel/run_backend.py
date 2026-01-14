"""
Скрипт для запуска FastAPI backend
"""
import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "admin_panel.backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,  # Автоперезагрузка при изменениях
    )
