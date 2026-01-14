"""
Скрипт для запуска Web Admin Panel
Запускает одновременно FastAPI backend и Streamlit frontend
"""
import subprocess
import sys
import time
import signal
import os
from pathlib import Path

# Цвета для вывода в консоль
class Colors:
    GREEN = '\033[92m'
    BLUE = '\033[94m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    END = '\033[0m'
    BOLD = '\033[1m'


def print_colored(text, color=Colors.END):
    """Вывести цветной текст"""
    print(f"{color}{text}{Colors.END}")


def check_port(port):
    """Проверить, занят ли порт"""
    import socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    result = sock.connect_ex(('127.0.0.1', port))
    sock.close()
    return result == 0


def run_backend():
    """Запустить FastAPI backend"""
    print_colored("\n🚀 Запуск FastAPI Backend...", Colors.BLUE)
    print_colored("   URL: http://localhost:8000", Colors.GREEN)
    print_colored("   API Docs: http://localhost:8000/docs\n", Colors.GREEN)
    
    import uvicorn
    uvicorn.run(
        "admin_panel.backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )


def run_frontend():
    """Запустить Streamlit frontend"""
    print_colored("\n🚀 Запуск Streamlit Frontend...", Colors.BLUE)
    print_colored("   URL: http://localhost:8501\n", Colors.GREEN)
    
    subprocess.run([
        sys.executable, "-m", "streamlit", "run",
        "admin_panel/frontend/app.py",
        "--server.port=8501",
        "--server.address=0.0.0.0",
        "--server.headless=true",
    ])


def run_both():
    """Запустить оба сервиса одновременно"""
    import multiprocessing
    
    # Проверяем порты
    if check_port(8000):
        print_colored("⚠️  Порт 8000 уже занят! Backend может не запуститься.", Colors.YELLOW)
    
    if check_port(8501):
        print_colored("⚠️  Порт 8501 уже занят! Frontend может не запуститься.", Colors.YELLOW)
    
    print_colored("\n" + "="*60, Colors.BOLD)
    print_colored("🎓 Web Admin Panel - Запуск", Colors.BOLD)
    print_colored("="*60, Colors.BOLD)
    
    # Создаём процессы
    backend_process = multiprocessing.Process(target=run_backend, name="Backend")
    frontend_process = multiprocessing.Process(target=run_frontend, name="Frontend")
    
    # Обработчик сигналов для корректного завершения
    def signal_handler(sig, frame):
        print_colored("\n\n🛑 Остановка сервисов...", Colors.YELLOW)
        backend_process.terminate()
        frontend_process.terminate()
        backend_process.join()
        frontend_process.join()
        print_colored("✅ Сервисы остановлены", Colors.GREEN)
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Запускаем процессы
        backend_process.start()
        time.sleep(2)  # Даём время backend запуститься
        frontend_process.start()
        
        print_colored("\n✅ Оба сервиса запущены!", Colors.GREEN)
        print_colored("\n📋 Доступные URL:", Colors.BOLD)
        print_colored("   Backend API:  http://localhost:8000", Colors.GREEN)
        print_colored("   API Docs:     http://localhost:8000/docs", Colors.GREEN)
        print_colored("   Frontend:     http://localhost:8501", Colors.GREEN)
        print_colored("\n💡 Нажмите Ctrl+C для остановки\n", Colors.YELLOW)
        
        # Ждём завершения процессов
        backend_process.join()
        frontend_process.join()
        
    except KeyboardInterrupt:
        signal_handler(None, None)
    except Exception as e:
        print_colored(f"\n❌ Ошибка: {e}", Colors.RED)
        backend_process.terminate()
        frontend_process.terminate()


def main():
    """Главная функция"""
    # Проверяем, что мы в правильной директории
    if not Path("admin_panel").exists():
        print_colored("❌ Ошибка: папка admin_panel не найдена!", Colors.RED)
        print_colored("   Запустите скрипт из корневой директории проекта", Colors.YELLOW)
        sys.exit(1)
    
    # Меню выбора
    print_colored("\n" + "="*60, Colors.BOLD)
    print_colored("🎓 Web Admin Panel - Меню запуска", Colors.BOLD)
    print_colored("="*60, Colors.BOLD)
    print_colored("\nВыберите режим запуска:", Colors.BOLD)
    print_colored("  1. Запустить оба сервиса (Backend + Frontend)", Colors.GREEN)
    print_colored("  2. Только Backend (FastAPI)", Colors.BLUE)
    print_colored("  3. Только Frontend (Streamlit)", Colors.BLUE)
    print_colored("  0. Выход", Colors.RED)
    
    choice = input("\nВаш выбор: ").strip()
    
    if choice == "1":
        run_both()
    elif choice == "2":
        run_backend()
    elif choice == "3":
        run_frontend()
    elif choice == "0":
        print_colored("👋 До свидания!", Colors.GREEN)
        sys.exit(0)
    else:
        print_colored("❌ Неверный выбор!", Colors.RED)
        sys.exit(1)


if __name__ == "__main__":
    main()
