"""
Скрипт для проверки подключения к API
"""
import requests
import sys
from admin_panel.frontend.config import API_BASE_URL


def check_api():
    """Проверить доступность API"""
    try:
        response = requests.get(f"{API_BASE_URL}/api/health", timeout=5)
        if response.status_code == 200:
            print("✅ API доступен!")
            print(f"   URL: {API_BASE_URL}")
            return True
        else:
            print(f"❌ API вернул код {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print(f"❌ Не удалось подключиться к API")
        print(f"   URL: {API_BASE_URL}")
        print("\n💡 Убедитесь, что backend запущен:")
        print("   python admin_panel/run_backend.py")
        return False
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False


if __name__ == "__main__":
    print("Проверка подключения к API...")
    print(f"API URL: {API_BASE_URL}\n")
    
    if check_api():
        sys.exit(0)
    else:
        sys.exit(1)
