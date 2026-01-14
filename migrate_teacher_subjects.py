"""
Скрипт для создания таблицы teacher_subjects
"""
import asyncio
from sqlalchemy import text
from bot.database.session import engine


async def migrate():
    """Создать таблицу teacher_subjects"""
    async with engine.begin() as conn:
        try:
            # Проверяем, существует ли таблица
            result = await conn.execute(
                text("""
                    SELECT EXISTS (
                        SELECT 1 FROM information_schema.tables 
                        WHERE table_name='teacher_subjects'
                    )
                """)
            )
            table_exists = result.scalar()
            
            if not table_exists:
                print("[*] Создаю таблицу teacher_subjects...")
                await conn.execute(
                    text("""
                        CREATE TABLE teacher_subjects (
                            id SERIAL PRIMARY KEY,
                            teacher_id INTEGER NOT NULL REFERENCES teachers(id) ON DELETE CASCADE,
                            subject VARCHAR(255) NOT NULL,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            UNIQUE(teacher_id, subject)
                        )
                    """)
                )
                print("[OK] Таблица teacher_subjects создана")
            else:
                print("[OK] Таблица teacher_subjects уже существует")
            
            print("\n[OK] Миграция завершена успешно!")
            
        except Exception as e:
            print(f"[ERROR] Ошибка при миграции: {e}")
            raise


async def main():
    print("=" * 50)
    print("МИГРАЦИЯ: Таблица teacher_subjects")
    print("=" * 50)
    print()
    
    await migrate()
    
    print()
    print("=" * 50)
    print("[OK] Миграция завершена!")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())

