"""
Точка входа для запуска всей системы:
- Telegram-бот
- FastAPI Backend (Admin Panel)
- Streamlit Frontend (Admin Panel)
"""
import asyncio
import subprocess
import sys
import time
import signal
import multiprocessing
from pathlib import Path

# Цвета для вывода в консоль
class Colors:
    GREEN = '\033[92m'
    BLUE = '\033[94m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    END = '\033[0m'
    BOLD = '\033[1m'
    CYAN = '\033[96m'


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


def run_bot():
    """Запустить Telegram-бота"""
    print_colored("\n🤖 Запуск Telegram-бота...", Colors.CYAN)
    
    try:
        from bot.main import main
        asyncio.run(main())
    except KeyboardInterrupt:
        print_colored("\n🛑 Бот остановлен", Colors.YELLOW)
    except Exception as e:
        print_colored(f"\n❌ Ошибка бота: {e}", Colors.RED)


def run_backend():
    """Запустить FastAPI backend"""
    print_colored("\n🚀 Запуск FastAPI Backend...", Colors.BLUE)
    print_colored("   URL: http://localhost:8000", Colors.GREEN)
    print_colored("   API Docs: http://localhost:8000/docs\n", Colors.GREEN)
    
    try:
        import uvicorn
        uvicorn.run(
            "admin_panel.backend.main:app",
            host="0.0.0.0",
            port=8000,
            reload=False,  # Отключаем reload при запуске через multiprocessing
            log_level="info"
        )
    except KeyboardInterrupt:
        print_colored("\n🛑 Backend остановлен", Colors.YELLOW)
    except Exception as e:
        print_colored(f"\n❌ Ошибка backend: {e}", Colors.RED)


def run_frontend():
    """Запустить Streamlit frontend"""
    print_colored("\n🌐 Запуск Streamlit Frontend...", Colors.BLUE)
    print_colored("   URL: http://localhost:8501\n", Colors.GREEN)
    
    try:
        subprocess.run([
            sys.executable, "-m", "streamlit", "run",
            "admin_panel/frontend/app.py",
            "--server.port=8501",
            "--server.address=0.0.0.0",
            "--server.headless=true",
        ])
    except KeyboardInterrupt:
        print_colored("\n🛑 Frontend остановлен", Colors.YELLOW)
    except Exception as e:
        print_colored(f"\n❌ Ошибка frontend: {e}", Colors.RED)


def run_all():
    """Запустить все сервисы одновременно"""
    # Проверяем порты
    if check_port(8000):
        print_colored("⚠️  Порт 8000 уже занят! Backend может не запуститься.", Colors.YELLOW)
    
    if check_port(8501):
        print_colored("⚠️  Порт 8501 уже занят! Frontend может не запуститься.", Colors.YELLOW)
    
    print_colored("\n" + "="*70, Colors.BOLD)
    print_colored("🎓 College Bot System - Запуск всех сервисов", Colors.BOLD)
    print_colored("="*70, Colors.BOLD)
    
    # Проверяем наличие необходимых файлов
    if not Path("bot").exists():
        print_colored("❌ Ошибка: папка bot не найдена!", Colors.RED)
        sys.exit(1)
    
    if not Path("admin_panel").exists():
        print_colored("⚠️  Папка admin_panel не найдена! Admin Panel не будет запущен.", Colors.YELLOW)
        print_colored("   Запускается только Telegram-бот...", Colors.YELLOW)
        run_bot()
        return
    
    # Создаём процессы
    bot_process = multiprocessing.Process(target=run_bot, name="TelegramBot")
    backend_process = multiprocessing.Process(target=run_backend, name="Backend")
    frontend_process = multiprocessing.Process(target=run_frontend, name="Frontend")
    
    # Обработчик сигналов для корректного завершения
    def signal_handler(sig, frame):
        print_colored("\n\n🛑 Остановка всех сервисов...", Colors.YELLOW)
        bot_process.terminate()
        backend_process.terminate()
        frontend_process.terminate()
        
        bot_process.join(timeout=5)
        backend_process.join(timeout=5)
        frontend_process.join(timeout=5)
        
        print_colored("✅ Все сервисы остановлены", Colors.GREEN)
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Запускаем процессы
        print_colored("\n📦 Запуск сервисов...", Colors.BOLD)
        
        backend_process.start()
        time.sleep(2)  # Даём время backend запуститься
        
        frontend_process.start()
        time.sleep(1)  # Даём время frontend запуститься
        
        bot_process.start()
        
        print_colored("\n✅ Все сервисы запущены!", Colors.GREEN)
        print_colored("\n📋 Доступные сервисы:", Colors.BOLD)
        print_colored("   🤖 Telegram Bot:      Работает", Colors.CYAN)
        print_colored("   🚀 Backend API:       http://localhost:8000", Colors.GREEN)
        print_colored("   📚 API Docs:          http://localhost:8000/docs", Colors.GREEN)
        print_colored("   🌐 Admin Panel:       http://localhost:8501", Colors.GREEN)
        print_colored("\n💡 Нажмите Ctrl+C для остановки всех сервисов\n", Colors.YELLOW)
        
        # Ждём завершения процессов
        bot_process.join()
        backend_process.join()
        frontend_process.join()
        
    except KeyboardInterrupt:
        signal_handler(None, None)
    except Exception as e:
        print_colored(f"\n❌ Критическая ошибка: {e}", Colors.RED)
        bot_process.terminate()
        backend_process.terminate()
        frontend_process.terminate()


def main():
    """Главная функция с меню выбора"""
    print_colored("\n" + "="*70, Colors.BOLD)
    print_colored("🎓 College Bot System - Меню запуска", Colors.BOLD)
    print_colored("="*70, Colors.BOLD)
    print_colored("\nВыберите режим запуска:", Colors.BOLD)
    print_colored("  1. Запустить всё (Бот + Backend + Frontend) - рекомендуется", Colors.GREEN)
    print_colored("  2. Только Telegram-бот", Colors.CYAN)
    print_colored("  3. Только Admin Panel (Backend + Frontend)", Colors.BLUE)
    print_colored("  4. Только Backend (FastAPI)", Colors.BLUE)
    print_colored("  5. Только Frontend (Streamlit)", Colors.BLUE)
    print_colored("  0. Выход", Colors.RED)
    
    choice = input("\nВаш выбор: ").strip()
    
    if choice == "1":
        run_all()
    elif choice == "2":
        run_bot()
    elif choice == "3":
        # Запускаем только Admin Panel
        if not Path("admin_panel").exists():
            print_colored("❌ Ошибка: папка admin_panel не найдена!", Colors.RED)
            sys.exit(1)
        
        backend_process = multiprocessing.Process(target=run_backend, name="Backend")
        frontend_process = multiprocessing.Process(target=run_frontend, name="Frontend")
        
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
            backend_process.start()
            time.sleep(2)
            frontend_process.start()
            
            print_colored("\n✅ Admin Panel запущен!", Colors.GREEN)
            print_colored("   Backend:  http://localhost:8000", Colors.GREEN)
            print_colored("   Frontend: http://localhost:8501", Colors.GREEN)
            print_colored("\n💡 Нажмите Ctrl+C для остановки\n", Colors.YELLOW)
            
            backend_process.join()
            frontend_process.join()
        except KeyboardInterrupt:
            signal_handler(None, None)
    elif choice == "4":
        run_backend()
    elif choice == "5":
        run_frontend()
    elif choice == "0":
        print_colored("👋 До свидания!", Colors.GREEN)
        sys.exit(0)
    else:
        print_colored("❌ Неверный выбор!", Colors.RED)
        sys.exit(1)


if __name__ == "__main__":
    # Для Windows нужно использовать spawn вместо fork
    if sys.platform == "win32":
        multiprocessing.set_start_method("spawn", force=True)
    
    main()
