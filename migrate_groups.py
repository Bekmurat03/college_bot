"""
Скрипт для миграции таблицы groups: добавление колонок code, specialty, year, study_form
"""
import asyncio
from sqlalchemy import text
from bot.database.session import engine


async def migrate():
    """Добавить новые колонки в таблицу groups"""
    async with engine.begin() as conn:
        try:
            # Проверяем существующие колонки
            result = await conn.execute(
                text("""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_name='groups'
                """)
            )
            existing_columns = [row[0] for row in result.fetchall()]
            print(f"[*] Существующие колонки в groups: {existing_columns}")
            
            # Добавляем колонку code (если не существует)
            if 'code' not in existing_columns:
                print("[*] Добавляю колонку code...")
                await conn.execute(
                    text("ALTER TABLE groups ADD COLUMN code VARCHAR(50) UNIQUE")
                )
                print("[OK] Колонка code добавлена")
            else:
                print("[OK] Колонка code уже существует")
            
            # Добавляем колонку specialty (если не существует)
            if 'specialty' not in existing_columns:
                print("[*] Добавляю колонку specialty...")
                await conn.execute(
                    text("ALTER TABLE groups ADD COLUMN specialty VARCHAR(255)")
                )
                print("[OK] Колонка specialty добавлена")
            else:
                print("[OK] Колонка specialty уже существует")
            
            # Добавляем колонку year (если не существует)
            if 'year' not in existing_columns:
                print("[*] Добавляю колонку year...")
                await conn.execute(
                    text("ALTER TABLE groups ADD COLUMN year INTEGER")
                )
                print("[OK] Колонка year добавлена")
            else:
                print("[OK] Колонка year уже существует")
            
            # Добавляем колонку study_form (если не существует)
            if 'study_form' not in existing_columns:
                print("[*] Добавляю колонку study_form...")
                await conn.execute(
                    text("ALTER TABLE groups ADD COLUMN study_form VARCHAR(20)")
                )
                print("[OK] Колонка study_form добавлена")
            else:
                print("[OK] Колонка study_form уже существует")
            
            # Если есть существующие группы без code, нужно заполнить их
            # Проверяем, есть ли группы без code
            result = await conn.execute(
                text("SELECT COUNT(*) FROM groups WHERE code IS NULL")
            )
            groups_without_code = result.scalar()
            
            if groups_without_code > 0:
                print(f"[*] Найдено {groups_without_code} групп без кода")
                print("[!] ВНИМАНИЕ: Существующие группы нужно обновить вручную!")
                print("   Для каждой группы нужно установить:")
                print("   - code (уникальный код)")
                print("   - specialty (специальность)")
                print("   - year (год набора)")
                print("   - study_form ('Бюджет' или 'Платное')")
            
            # Делаем name необязательным (если нужно), но лучше оставить как есть
            # В модели name обязательный, но мы формируем его автоматически
            
            print("\n[OK] Миграция groups завершена успешно!")
            
        except Exception as e:
            print(f"[ERROR] Ошибка при миграции: {e}")
            raise


async def migrate_students():
    """Добавить новые колонки в таблицу students"""
    async with engine.begin() as conn:
        try:
            # Проверяем существующие колонки
            result = await conn.execute(
                text("""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_name='students'
                """)
            )
            existing_columns = [row[0] for row in result.fetchall()]
            print(f"[*] Существующие колонки в students: {existing_columns}")
            
            # Добавляем колонку iin (если не существует)
            if 'iin' not in existing_columns:
                print("[*] Добавляю колонку iin...")
                await conn.execute(
                    text("ALTER TABLE students ADD COLUMN iin VARCHAR(12) UNIQUE")
                )
                print("[OK] Колонка iin добавлена")
            else:
                print("[OK] Колонка iin уже существует")
            
            # Добавляем колонку gender (если не существует)
            if 'gender' not in existing_columns:
                print("[*] Добавляю колонку gender...")
                await conn.execute(
                    text("ALTER TABLE students ADD COLUMN gender VARCHAR(1)")
                )
                print("[OK] Колонка gender добавлена")
            else:
                print("[OK] Колонка gender уже существует")
            
            # Добавляем колонку date_of_birth (если не существует)
            if 'date_of_birth' not in existing_columns:
                print("[*] Добавляю колонку date_of_birth...")
                await conn.execute(
                    text("ALTER TABLE students ADD COLUMN date_of_birth DATE")
                )
                print("[OK] Колонка date_of_birth добавлена")
            else:
                print("[OK] Колонка date_of_birth уже существует")
            
            print("\n[OK] Миграция students завершена успешно!")
            
        except Exception as e:
            print(f"[ERROR] Ошибка при миграции students: {e}")
            raise


async def main():
    print("=" * 50)
    print("МИГРАЦИЯ БАЗЫ ДАННЫХ")
    print("=" * 50)
    print()
    
    await migrate()
    print()
    await migrate_students()
    
    print()
    print("=" * 50)
    print("[OK] Все миграции завершены!")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())

