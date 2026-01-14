"""
Миграция: добавление полей connection_code и is_connected в таблицу teachers
"""
import asyncio
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from bot.database.session import async_session_maker
from sqlalchemy import text


async def migrate():
    """Добавить поля connection_code и is_connected в таблицу teachers"""
    async with async_session_maker() as session:
        print("=" * 60)
        print("МИГРАЦИЯ: Добавление полей для подключения преподавателей")
        print("=" * 60)
        
        try:
            # Проверяем, существуют ли уже поля
            check_query = text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'teachers' 
                AND column_name IN ('connection_code', 'is_connected')
            """)
            result = await session.execute(check_query)
            existing_columns = [row[0] for row in result.fetchall()]
            
            if 'connection_code' in existing_columns and 'is_connected' in existing_columns:
                print("\n✅ Поля уже существуют, миграция не требуется")
                return
            
            # Добавляем поле connection_code
            if 'connection_code' not in existing_columns:
                print("\n1. Добавление поля connection_code...")
                await session.execute(text("""
                    ALTER TABLE teachers 
                    ADD COLUMN connection_code VARCHAR(20) UNIQUE
                """))
                print("   ✅ Поле connection_code добавлено")
            else:
                print("\n1. Поле connection_code уже существует")
            
            # Добавляем поле is_connected
            if 'is_connected' not in existing_columns:
                print("\n2. Добавление поля is_connected...")
                await session.execute(text("""
                    ALTER TABLE teachers 
                    ADD COLUMN is_connected BOOLEAN DEFAULT FALSE
                """))
                print("   ✅ Поле is_connected добавлено")
            else:
                print("\n2. Поле is_connected уже существует")
            
            # Обновляем is_connected для преподавателей с user_id
            print("\n3. Обновление is_connected для подключённых преподавателей...")
            result = await session.execute(text("""
                UPDATE teachers 
                SET is_connected = TRUE 
                WHERE user_id IS NOT NULL
            """))
            print(f"   ✅ Обновлено записей: {result.rowcount}")
            
            await session.commit()
            
            print("\n" + "=" * 60)
            print("✅ МИГРАЦИЯ ЗАВЕРШЕНА УСПЕШНО")
            print("=" * 60)
            
            # Статистика
            stats_query = text("""
                SELECT 
                    COUNT(*) as total,
                    COUNT(user_id) as connected,
                    COUNT(*) - COUNT(user_id) as not_connected
                FROM teachers
            """)
            result = await session.execute(stats_query)
            stats = result.fetchone()
            
            print(f"\n📊 СТАТИСТИКА:")
            print(f"   Всего преподавателей: {stats[0]}")
            print(f"   Подключено к Telegram: {stats[1]}")
            print(f"   Не подключено: {stats[2]}")
            
        except Exception as e:
            await session.rollback()
            print(f"\n❌ ОШИБКА: {e}")
            raise


if __name__ == "__main__":
    asyncio.run(migrate())
