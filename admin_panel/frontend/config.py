"""
Конфигурация для Streamlit frontend
"""
import os

# URL FastAPI backend
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")
