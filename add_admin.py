"""
Скрипт для добавления всех ролей пользователю для тестирования
Использование: python add_admin.py
"""
import asyncio
import sys
from bot.database.session import async_session_maker
from bot.services.user_service import UserService
from bot.database.models import Role

# ID для тестирования
TEST_TELEGRAM_ID = 7414769784


async def add_all_roles_to_user(telegram_id: int):
    """Добавить все роли пользователю для тестирования"""
    async with async_session_maker() as session:
        try:
            # Получаем или создаём пользователя
            user = await UserService.get_or_create_user(
                session=session,
                telegram_id=telegram_id,
                full_name="Test Admin",
                language="ru"
            )
            
            print(f"[*] Пользователь: {user.telegram_id} ({user.full_name})")
            print()
            
            # Добавляем все роли
            print("[*] Добавляю роли...")
            for role in Role:
                await UserService.add_role(session, telegram_id, role)
                print(f"    [+] {role.value}")
            
            print()
            
            # Устанавливаем первую роль как активную (system_admin)
            await UserService.set_active_role(session, telegram_id, Role.SYSTEM_ADMIN)
            print(f"[*] Активная роль установлена: {Role.SYSTEM_ADMIN.value}")
            
            # Получаем список всех ролей пользователя
            roles = await UserService.get_user_roles(session, telegram_id)
            print()
            print("[OK] Роли пользователя:")
            for role in roles:
                print(f"    [+] {role.value}")
            
            print()
            print("=" * 50)
            print("[OK] Пользователь готов к тестированию!")
            print("=" * 50)
            
        except Exception as e:
            print(f"[ERROR] Ошибка: {e}")
            import traceback
            traceback.print_exc()


async def main():
    """Основная функция"""
    print("=" * 50)
    print("Добавление всех ролей пользователю")
    print("=" * 50)
    print()
    
    # Если передан аргумент, используем его, иначе используем TEST_TELEGRAM_ID
    if len(sys.argv) > 1:
        try:
            telegram_id = int(sys.argv[1])
        except ValueError:
            print("[ERROR] Telegram ID должен быть числом!")
            return
    else:
        telegram_id = TEST_TELEGRAM_ID
    
    await add_all_roles_to_user(telegram_id)


if __name__ == "__main__":
    asyncio.run(main())

