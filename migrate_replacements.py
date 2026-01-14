"""
Миграция для добавления полей замен в таблицу lessons
"""
import asyncio
import os
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/college_bot")


async def migrate():
    """Выполнить миграцию"""
    print("🔄 Начало миграции для модуля замен...")
    
    engine = create_async_engine(DATABASE_URL, echo=True)
    
    async with engine.begin() as conn:
        try:
            # Добавляем поле current_teacher_id
            print("\n1️⃣ Добавление поля current_teacher_id...")
            await conn.execute(text("""
                ALTER TABLE lessons 
                ADD COLUMN IF NOT EXISTS current_teacher_id INTEGER 
                REFERENCES teachers(id) ON DELETE SET NULL
            """))
            print("✅ Поле current_teacher_id добавлено")
            
            # Добавляем поле is_replaced
            print("\n2️⃣ Добавление поля is_replaced...")
            await conn.execute(text("""
                ALTER TABLE lessons 
                ADD COLUMN IF NOT EXISTS is_replaced BOOLEAN DEFAULT FALSE
            """))
            print("✅ Поле is_replaced добавлено")
            
            # Обновляем существующие записи
            print("\n3️⃣ Обновление существующих записей...")
            await conn.execute(text("""
                UPDATE lessons 
                SET is_replaced = FALSE 
                WHERE is_replaced IS NULL
            """))
            print("✅ Существующие записи обновлены")
            
            print("\n✅ Миграция успешно завершена!")
            
        except Exception as e:
            print(f"\n❌ Ошибка миграции: {e}")
            raise
    
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(migrate())
