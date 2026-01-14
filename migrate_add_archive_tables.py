"""
Миграция: Добавление таблиц для архива семестров
"""
import asyncio
import psycopg2
from bot.config.settings import settings


def run_migration():
    """Выполнить миграцию"""
    print("=" * 60)
    print("МИГРАЦИЯ: Добавление таблиц архива семестров")
    print("=" * 60)
    
    # Подключаемся к БД через psycopg2
    conn = psycopg2.connect(
        host="localhost",
        port=5432,
        database="college_bot",
        user="postgres",
        password="Beka"
    )
    
    cursor = conn.cursor()
    
    try:
        print("\n1️⃣ Создание таблицы semesters...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS semesters (
                id SERIAL PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                start_date DATE NOT NULL,
                end_date DATE NOT NULL,
                is_active BOOLEAN DEFAULT FALSE,
                closed_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        print("✅ Таблица semesters создана")
        
        print("\n2️⃣ Создание таблицы lessons_archive...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS lessons_archive (
                id SERIAL PRIMARY KEY,
                semester_id INTEGER NOT NULL REFERENCES semesters(id) ON DELETE CASCADE,
                original_lesson_id INTEGER NOT NULL,
                teacher_id INTEGER NOT NULL,
                current_teacher_id INTEGER,
                group_id INTEGER NOT NULL,
                subject VARCHAR(255) NOT NULL,
                room VARCHAR(50),
                date DATE NOT NULL,
                start_time TIME NOT NULL,
                end_time TIME NOT NULL,
                status VARCHAR(50) NOT NULL,
                is_replaced BOOLEAN DEFAULT FALSE,
                started_at TIMESTAMP,
                completed_at TIMESTAMP,
                created_at TIMESTAMP NOT NULL,
                archived_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        print("✅ Таблица lessons_archive создана")
        
        print("\n3️⃣ Создание таблицы attendances_archive...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS attendances_archive (
                id SERIAL PRIMARY KEY,
                semester_id INTEGER NOT NULL REFERENCES semesters(id) ON DELETE CASCADE,
                lesson_archive_id INTEGER NOT NULL REFERENCES lessons_archive(id) ON DELETE CASCADE,
                original_attendance_id INTEGER NOT NULL,
                original_lesson_id INTEGER NOT NULL,
                student_id INTEGER NOT NULL,
                status VARCHAR(50) NOT NULL,
                is_late BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP NOT NULL,
                archived_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        print("✅ Таблица attendances_archive создана")
        
        print("\n4️⃣ Создание таблицы replacements_archive...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS replacements_archive (
                id SERIAL PRIMARY KEY,
                semester_id INTEGER NOT NULL REFERENCES semesters(id) ON DELETE CASCADE,
                original_replacement_id INTEGER NOT NULL,
                original_lesson_id INTEGER NOT NULL,
                original_teacher_id INTEGER NOT NULL,
                replacement_teacher_id INTEGER NOT NULL,
                reason TEXT,
                created_at TIMESTAMP NOT NULL,
                created_by_id BIGINT,
                archived_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        print("✅ Таблица replacements_archive создана")
        
        print("\n5️⃣ Создание индексов...")
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_lessons_archive_semester 
            ON lessons_archive(semester_id);
            
            CREATE INDEX IF NOT EXISTS idx_attendances_archive_semester 
            ON attendances_archive(semester_id);
            
            CREATE INDEX IF NOT EXISTS idx_replacements_archive_semester 
            ON replacements_archive(semester_id);
            
            CREATE INDEX IF NOT EXISTS idx_lessons_archive_date 
            ON lessons_archive(date);
        """)
        print("✅ Индексы созданы")
        
        # Коммитим изменения
        conn.commit()
        
        print("\n" + "=" * 60)
        print("✅ МИГРАЦИЯ УСПЕШНО ЗАВЕРШЕНА")
        print("=" * 60)
        
    except Exception as e:
        conn.rollback()
        print(f"\n❌ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    run_migration()
