"""
Миграция: создание таблицы connection_codes для универсальной системы подключения
"""
import asyncio
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from bot.database.session import async_session_maker
from sqlalchemy import text


async def migrate():
    """Создать таблицу connection_codes"""
    async with async_session_maker() as session:
        print("=" * 60)
        print("МИГРАЦИЯ: Создание таблицы connection_codes")
        print("=" * 60)
        
        try:
            # Проверяем, существует ли таблица
            check_query = text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'connection_codes'
                )
            """)
            result = await session.execute(check_query)
            table_exists = result.scalar()
            
            if table_exists:
                print("\n✅ Таблица connection_codes уже существует")
                
                # Показываем статистику
                stats_query = text("""
                    SELECT 
                        COUNT(*) as total,
                        COUNT(CASE WHEN is_used = TRUE THEN 1 END) as used,
                        COUNT(CASE WHEN is_used = FALSE AND expires_at > NOW() THEN 1 END) as active
                    FROM connection_codes
                """)
                result = await session.execute(stats_query)
                stats = result.fetchone()
                
                print(f"\n📊 СТАТИСТИКА:")
                print(f"   Всего кодов: {stats[0]}")
                print(f"   Использовано: {stats[1]}")
                print(f"   Активных: {stats[2]}")
                
                return
            
            # Создаём таблицу
            print("\n1. Создание таблицы connection_codes...")
            await session.execute(text("""
                CREATE TABLE connection_codes (
                    id SERIAL PRIMARY KEY,
                    code VARCHAR(20) UNIQUE NOT NULL,
                    role VARCHAR(50) NOT NULL,
                    related_entity_id INTEGER,
                    created_by_id BIGINT REFERENCES users(telegram_id),
                    is_used BOOLEAN DEFAULT FALSE,
                    used_by_id BIGINT REFERENCES users(telegram_id),
                    used_at TIMESTAMP,
                    expires_at TIMESTAMP NOT NULL,
                    created_at TIMESTAMP DEFAULT NOW()
                )
            """))
            print("   ✅ Таблица connection_codes создана")
            
            # Создаём индексы
            print("\n2. Создание индексов...")
            await session.execute(text("""
                CREATE INDEX idx_connection_codes_code ON connection_codes(code)
            """))
            await session.execute(text("""
                CREATE INDEX idx_connection_codes_role ON connection_codes(role)
            """))
            await session.execute(text("""
                CREATE INDEX idx_connection_codes_is_used ON connection_codes(is_used)
            """))
            await session.execute(text("""
                CREATE INDEX idx_connection_codes_expires_at ON connection_codes(expires_at)
            """))
            print("   ✅ Индексы созданы")
            
            await session.commit()
            
            print("\n" + "=" * 60)
            print("✅ МИГРАЦИЯ ЗАВЕРШЕНА УСПЕШНО")
            print("=" * 60)
            
            print("\n📋 СОЗДАНО:")
            print("   ✅ Таблица connection_codes")
            print("   ✅ 4 индекса для оптимизации")
            
            print("\n🔑 ПОЛЯ:")
            print("   - id: Уникальный идентификатор")
            print("   - code: Код подключения (уникальный)")
            print("   - role: Роль (teacher, curator, deputy, admin)")
            print("   - related_entity_id: ID связанной сущности")
            print("   - created_by_id: Кто создал код")
            print("   - is_used: Использован ли код")
            print("   - used_by_id: Кто использовал")
            print("   - used_at: Когда использован")
            print("   - expires_at: Срок действия")
            print("   - created_at: Дата создания")
            
        except Exception as e:
            await session.rollback()
            print(f"\n❌ ОШИБКА: {e}")
            raise


if __name__ == "__main__":
    asyncio.run(migrate())
