"""
Сервис для генерации отчётов и аналитики
"""
from datetime import date, datetime, timedelta
from typing import Dict, List, Any, Optional
from sqlalchemy import select, func, and_, or_, case
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database.models import (
    Lesson, Attendance, Replacement, Student, Group, Teacher, AttendanceStatus
)


class ReportsService:
    """Сервис для работы с отчётами и аналитикой"""
    
    @staticmethod
    async def get_today_report(session: AsyncSession) -> Dict[str, Any]:
        """
        Отчёт за сегодня
        
        Returns:
            - total_lessons: всего уроков
            - completed_lessons: завершённых уроков
            - active_lessons: текущих уроков
            - upcoming_lessons: предстоящих уроков
            - total_students: всего студентов должно быть
            - present_students: присутствующих
            - absent_students: отсутствующих
            - late_students: опоздавших
            - replacements_count: количество замен
            - attendance_rate: процент посещаемости
        """
        today = date.today()
        now = datetime.now().time()
        
        # Получаем все уроки на сегодня
        result = await session.execute(
            select(Lesson)
            .where(Lesson.date == today)
            .options(
                selectinload(Lesson.group).selectinload(Group.students),
                selectinload(Lesson.attendances)
            )
        )
        lessons = result.scalars().all()
        
        total_lessons = len(lessons)
        completed_lessons = sum(1 for l in lessons if l.end_time < now)
        active_lessons = sum(1 for l in lessons if l.start_time <= now < l.end_time)
        upcoming_lessons = sum(1 for l in lessons if l.start_time > now)
        
        # Подсчёт студентов и посещаемости
        total_students = 0
        present_students = 0
        absent_students = 0
        late_students = 0
        
        for lesson in lessons:
            if lesson.end_time < now:  # Только завершённые уроки
                group_size = len(lesson.group.students) if lesson.group.students else 0
                total_students += group_size
                
                for record in lesson.attendances:
                    if record.status == AttendanceStatus.PRESENT:
                        present_students += 1
                    elif record.status == AttendanceStatus.ABSENT:
                        absent_students += 1
                    elif record.status == AttendanceStatus.LATE:
                        late_students += 1
        
        # Количество замен
        result = await session.execute(
            select(func.count(Replacement.id))
            .join(Lesson)
            .where(Lesson.date == today)
        )
        replacements_count = result.scalar() or 0
        
        # Процент посещаемости
        attendance_rate = round((present_students / total_students * 100), 2) if total_students > 0 else 0
        
        return {
            "date": today.isoformat(),
            "total_lessons": total_lessons,
            "completed_lessons": completed_lessons,
            "active_lessons": active_lessons,
            "upcoming_lessons": upcoming_lessons,
            "total_students": total_students,
            "present_students": present_students,
            "absent_students": absent_students,
            "late_students": late_students,
            "replacements_count": replacements_count,
            "attendance_rate": attendance_rate
        }
    
    @staticmethod
    async def get_groups_report(
        session: AsyncSession,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> List[Dict[str, Any]]:
        """
        Отчёт по группам
        
        Returns список групп с:
            - group_name
            - students_count
            - total_lessons
            - attendance_rate
            - absent_rate
            - late_rate
            - problem_students: список проблемных студентов
        """
        if not start_date:
            start_date = date.today() - timedelta(days=7)
        if not end_date:
            end_date = date.today()
        
        # Получаем все группы
        result = await session.execute(
            select(Group).options(selectinload(Group.students))
        )
        groups = result.scalars().all()
        
        report = []
        
        for group in groups:
            # Получаем уроки группы за период
            result = await session.execute(
                select(Lesson)
                .where(
                    and_(
                        Lesson.group_id == group.id,
                        Lesson.date >= start_date,
                        Lesson.date <= end_date
                    )
                )
                .options(selectinload(Lesson.attendances))
            )
            lessons = result.scalars().all()
            
            total_lessons = len(lessons)
            students_count = len(group.students) if group.students else 0
            
            if total_lessons == 0 or students_count == 0:
                report.append({
                    "group_id": group.id,
                    "group_name": group.name,
                    "students_count": students_count,
                    "total_lessons": 0,
                    "attendance_rate": 0,
                    "absent_rate": 0,
                    "late_rate": 0,
                    "problem_students": []
                })
                continue
            
            # Подсчёт посещаемости
            total_records = 0
            present_count = 0
            absent_count = 0
            late_count = 0
            
            student_stats = {}  # {student_id: {present, absent, late}}
            
            for lesson in lessons:
                for record in lesson.attendances:
                    total_records += 1
                    
                    if record.student_id not in student_stats:
                        student_stats[record.student_id] = {
                            "student_id": record.student_id,
                            "present": 0,
                            "absent": 0,
                            "late": 0
                        }
                    
                    if record.status == AttendanceStatus.PRESENT:
                        present_count += 1
                        student_stats[record.student_id]["present"] += 1
                    elif record.status == AttendanceStatus.ABSENT:
                        absent_count += 1
                        student_stats[record.student_id]["absent"] += 1
                    elif record.status == AttendanceStatus.LATE:
                        late_count += 1
                        student_stats[record.student_id]["late"] += 1
            
            attendance_rate = round((present_count / total_records * 100), 2) if total_records > 0 else 0
            absent_rate = round((absent_count / total_records * 100), 2) if total_records > 0 else 0
            late_rate = round((late_count / total_records * 100), 2) if total_records > 0 else 0
            
            # Проблемные студенты (пропуски > 30%)
            problem_students = []
            for student_id, stats in student_stats.items():
                total = stats["present"] + stats["absent"] + stats["late"]
                if total > 0:
                    absent_percent = (stats["absent"] / total) * 100
                    if absent_percent > 30:
                        # Получаем имя студента
                        result = await session.execute(
                            select(Student).where(Student.id == student_id)
                        )
                        student = result.scalar_one_or_none()
                        if student:
                            problem_students.append({
                                "student_id": student_id,
                                "full_name": student.full_name,
                                "absent_count": stats["absent"],
                                "absent_percent": round(absent_percent, 2)
                            })
            
            report.append({
                "group_id": group.id,
                "group_name": group.name,
                "students_count": students_count,
                "total_lessons": total_lessons,
                "attendance_rate": attendance_rate,
                "absent_rate": absent_rate,
                "late_rate": late_rate,
                "problem_students": problem_students
            })
        
        # Сортируем по проблемности (меньше посещаемость = выше в списке)
        report.sort(key=lambda x: x["attendance_rate"])
        
        return report
    
    @staticmethod
    async def get_teachers_report(
        session: AsyncSession,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> List[Dict[str, Any]]:
        """
        Отчёт по преподавателям
        
        Returns список преподавателей с:
            - teacher_name
            - total_lessons: всего уроков
            - completed_lessons: проведённых
            - replaced_lessons: замен (когда его заменяли)
            - replacement_lessons: замен (когда он заменял)
            - average_attendance: средняя посещаемость на его уроках
            - workload: нагрузка (уроков в неделю)
        """
        if not start_date:
            start_date = date.today() - timedelta(days=7)
        if not end_date:
            end_date = date.today()
        
        # Получаем всех преподавателей
        result = await session.execute(select(Teacher))
        teachers = result.scalars().all()
        
        report = []
        
        for teacher in teachers:
            # Уроки преподавателя за период
            result = await session.execute(
                select(Lesson)
                .where(
                    and_(
                        Lesson.teacher_id == teacher.id,
                        Lesson.date >= start_date,
                        Lesson.date <= end_date
                    )
                )
                .options(selectinload(Lesson.attendances))
            )
            lessons = result.scalars().all()
            
            total_lessons = len(lessons)
            completed_lessons = sum(1 for l in lessons if l.end_time < datetime.now().time() or l.date < date.today())
            
            # Замены (когда его заменяли)
            result = await session.execute(
                select(func.count(Replacement.id))
                .join(Lesson)
                .where(
                    and_(
                        Replacement.original_teacher_id == teacher.id,
                        Lesson.date >= start_date,
                        Lesson.date <= end_date
                    )
                )
            )
            replaced_lessons = result.scalar() or 0
            
            # Замены (когда он заменял других)
            result = await session.execute(
                select(func.count(Replacement.id))
                .join(Lesson)
                .where(
                    and_(
                        Replacement.replacement_teacher_id == teacher.id,
                        Lesson.date >= start_date,
                        Lesson.date <= end_date
                    )
                )
            )
            replacement_lessons = result.scalar() or 0
            
            # Средняя посещаемость
            total_records = 0
            present_count = 0
            
            for lesson in lessons:
                for record in lesson.attendances:
                    total_records += 1
                    if record.status == AttendanceStatus.PRESENT:
                        present_count += 1
            
            average_attendance = round((present_count / total_records * 100), 2) if total_records > 0 else 0
            
            # Нагрузка (уроков в неделю)
            days_diff = (end_date - start_date).days + 1
            weeks = days_diff / 7
            workload = round(total_lessons / weeks, 1) if weeks > 0 else 0
            
            report.append({
                "teacher_id": teacher.id,
                "teacher_name": teacher.full_name,
                "total_lessons": total_lessons,
                "completed_lessons": completed_lessons,
                "replaced_lessons": replaced_lessons,
                "replacement_lessons": replacement_lessons,
                "average_attendance": average_attendance,
                "workload": workload
            })
        
        # Сортируем по нагрузке (больше нагрузка = выше в списке)
        report.sort(key=lambda x: x["workload"], reverse=True)
        
        return report
    
    @staticmethod
    async def get_replacements_report(
        session: AsyncSession,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> Dict[str, Any]:
        """
        Отчёт по заменам
        
        Returns:
            - total_replacements: всего замен
            - replacements_by_date: замены по датам
            - most_replaced_teachers: кого чаще всего заменяют
            - most_replacing_teachers: кто чаще всего заменяет
            - replacements_list: список всех замен
        """
        if not start_date:
            start_date = date.today() - timedelta(days=30)
        if not end_date:
            end_date = date.today()
        
        # Получаем все замены за период
        result = await session.execute(
            select(Replacement)
            .join(Lesson)
            .where(
                and_(
                    Lesson.date >= start_date,
                    Lesson.date <= end_date
                )
            )
            .options(
                selectinload(Replacement.lesson).selectinload(Lesson.group),
                selectinload(Replacement.original_teacher),
                selectinload(Replacement.replacement_teacher)
            )
            .order_by(Lesson.date.desc(), Lesson.start_time.desc())
        )
        replacements = result.scalars().all()
        
        total_replacements = len(replacements)
        
        # Замены по датам
        replacements_by_date = {}
        for repl in replacements:
            date_str = repl.lesson.date.isoformat()
            if date_str not in replacements_by_date:
                replacements_by_date[date_str] = 0
            replacements_by_date[date_str] += 1
        
        # Кого чаще всего заменяют
        replaced_teachers = {}
        for repl in replacements:
            teacher_id = repl.original_teacher_id
            if teacher_id not in replaced_teachers:
                replaced_teachers[teacher_id] = {
                    "teacher_id": teacher_id,
                    "teacher_name": repl.original_teacher.full_name,
                    "count": 0
                }
            replaced_teachers[teacher_id]["count"] += 1
        
        most_replaced_teachers = sorted(
            replaced_teachers.values(),
            key=lambda x: x["count"],
            reverse=True
        )[:5]
        
        # Кто чаще всего заменяет
        replacing_teachers = {}
        for repl in replacements:
            teacher_id = repl.replacement_teacher_id
            if teacher_id not in replacing_teachers:
                replacing_teachers[teacher_id] = {
                    "teacher_id": teacher_id,
                    "teacher_name": repl.replacement_teacher.full_name,
                    "count": 0
                }
            replacing_teachers[teacher_id]["count"] += 1
        
        most_replacing_teachers = sorted(
            replacing_teachers.values(),
            key=lambda x: x["count"],
            reverse=True
        )[:5]
        
        # Список замен
        replacements_list = []
        for repl in replacements:
            replacements_list.append({
                "id": repl.id,
                "date": repl.lesson.date.isoformat(),
                "time": f"{repl.lesson.start_time.strftime('%H:%M')} - {repl.lesson.end_time.strftime('%H:%M')}",
                "subject": repl.lesson.subject,
                "group": repl.lesson.group.name,
                "original_teacher": repl.original_teacher.full_name,
                "replacement_teacher": repl.replacement_teacher.full_name,
                "reason": repl.reason,
                "created_at": repl.created_at.isoformat()
            })
        
        return {
            "total_replacements": total_replacements,
            "replacements_by_date": replacements_by_date,
            "most_replaced_teachers": most_replaced_teachers,
            "most_replacing_teachers": most_replacing_teachers,
            "replacements_list": replacements_list
        }
