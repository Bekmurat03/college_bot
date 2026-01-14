"""
Скрипт для добавления колонки is_active в таблицу users
"""
import asyncio
from sqlalchemy import text
from bot.database.session import engine


async def migrate():
    """Добавить колонку is_active в таблицу users"""
    async with engine.begin() as conn:
        try:
            # Проверяем, существует ли колонка
            result = await conn.execute(
                text("""
                    SELECT EXISTS (
                        SELECT 1 FROM information_schema.columns 
                        WHERE table_name='users' AND column_name='is_active'
                    )
                """)
            )
            column_exists = result.scalar()
            
            if not column_exists:
                print("[*] Добавляю колонку is_active в таблицу users...")
                await conn.execute(
                    text("ALTER TABLE users ADD COLUMN is_active BOOLEAN DEFAULT TRUE")
                )
                print("[OK] Колонка is_active успешно добавлена!")
            else:
                print("[OK] Колонка is_active уже существует.")
                
        except Exception as e:
            print(f"[ERROR] Ошибка при миграции: {e}")
            raise


async def main():
    await migrate()


if __name__ == "__main__":
    asyncio.run(main())
