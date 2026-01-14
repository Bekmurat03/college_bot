"""
Скрипт для запуска Streamlit frontend
"""
import subprocess
import sys

if __name__ == "__main__":
    subprocess.run([
        sys.executable, "-m", "streamlit", "run",
        "admin_panel/frontend/app.py",
        "--server.port=8501",
        "--server.address=0.0.0.0",
    ])
