"""
Сервис для экспорта посещаемости студентов в Excel
"""
from datetime import date, datetime
from typing import Optional, Dict, List, Any
from io import BytesIO
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, case
from sqlalchemy.orm import selectinload

# Импортируем модели из bot
import sys
from pathlib import Path
bot_path = Path(__file__).resolve().parent.parent.parent.parent / "bot"
sys.path.insert(0, str(bot_path))

from bot.database.models import (
    Student, Group, Lesson, Attendance, Absence, 
    AttendanceStatus, AbsenceReason
)


class AttendanceExportService:
    """Сервис для экспорта посещаемости в Excel"""
    
    @staticmethod
    async def generate_attendance_excel(
        session: AsyncSession,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> bytes:
        """
        Генерировать Excel-отчёт по посещаемости студентов
        
        Args:
            session: Сессия БД
            start_date: Начало периода
            end_date: Конец периода
        
        Returns:
            Байты Excel-файла с 3 листами
        """
        # Создаём Excel workbook
        wb = Workbook()
        
        # Удаляем дефолтный лист
        if 'Sheet' in wb.sheetnames:
            wb.remove(wb['Sheet'])
        
        # Лист 1: Сводка по группам
        await AttendanceExportService._create_groups_summary_sheet(
            wb, session, start_date, end_date
        )
        
        # Лист 2: Проблемные студенты
        await AttendanceExportService._create_problem_students_sheet(
            wb, session, start_date, end_date
        )
        
        # Лист 3: Причины пропусков
        await AttendanceExportService._create_absence_reasons_sheet(
            wb, session, start_date, end_date
        )
        
        # Сохраняем в BytesIO
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        return output.getvalue()
    
    @staticmethod
    async def _create_groups_summary_sheet(
        wb: Workbook,
        session: AsyncSession,
        start_date: Optional[date],
        end_date: Optional[date]
    ):
        """Создать лист со сводкой по группам"""
        ws = wb.create_sheet("Сводка по группам")
        
        # Стили
        header_font = Font(bold=True, size=12, color="FFFFFF")
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        
        cell_alignment = Alignment(horizontal="left", vertical="center")
        number_alignment = Alignment(horizontal="center", vertical="center")
        
        border_side = Side(style='thin', color='000000')
        border = Border(left=border_side, right=border_side, top=border_side, bottom=border_side)
        
        # Заголовок
        ws.merge_cells('A1:H1')
        title_cell = ws['A1']
        title_cell.value = "СВОДКА ПО ПОСЕЩАЕМОСТИ ГРУПП"
        title_cell.font = Font(bold=True, size=14)
        title_cell.alignment = Alignment(horizontal="center", vertical="center")
        
        # Период
        ws.merge_cells('A2:H2')
        period_cell = ws['A2']
        if start_date and end_date:
            period_cell.value = f"Период: {start_date.strftime('%d.%m.%Y')} - {end_date.strftime('%d.%m.%Y')}"
        else:
            period_cell.value = f"Дата формирования: {datetime.now().strftime('%d.%m.%Y %H:%M')}"
        period_cell.alignment = Alignment(horizontal="center", vertical="center")
        
        ws.append([])
        
        # Заголовки столбцов
        headers = [
            'Группа',
            'Студентов',
            'Всего уроков',
            'Присутствовали',
            'Отсутствовали',
            'Болели',
            'Отпросились',
            'Посещаемость %'
        ]
        ws.append(headers)
        
        header_row = ws[4]
        for cell in header_row:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = border
        
        # Получаем данные по группам
        groups_data = await AttendanceExportService._get_groups_attendance_data(
            session, start_date, end_date
        )
        
        # Заполняем данные
        for idx, group_data in enumerate(groups_data, start=5):
            ws.append([
                group_data['group_name'],
                group_data['students_count'],
                group_data['total_lessons'],
                group_data['present_count'],
                group_data['absent_count'],
                group_data['sick_count'],
                group_data['excused_count'],
                group_data['attendance_rate']
            ])
            
            current_row = ws[idx]
            current_row[0].alignment = cell_alignment
            for i in range(1, 8):
                current_row[i].alignment = number_alignment
            
            # Цветовая индикация посещаемости
            attendance_cell = current_row[7]
            attendance_rate = group_data['attendance_rate']
            if attendance_rate >= 80:
                attendance_cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
            elif attendance_rate >= 60:
                attendance_cell.fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
            else:
                attendance_cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
            
            for cell in current_row:
                cell.border = border
        
        # Настройка ширины столбцов
        ws.column_dimensions['A'].width = 20  # Группа
        ws.column_dimensions['B'].width = 12  # Студентов
        ws.column_dimensions['C'].width = 14  # Всего уроков
        ws.column_dimensions['D'].width = 15  # Присутствовали
        ws.column_dimensions['E'].width = 15  # Отсутствовали
        ws.column_dimensions['F'].width = 12  # Болели
        ws.column_dimensions['G'].width = 14  # Отпросились
        ws.column_dimensions['H'].width = 16  # Посещаемость %
        
        ws.row_dimensions[1].height = 25
        ws.row_dimensions[4].height = 30
    
    @staticmethod
    async def _create_problem_students_sheet(
        wb: Workbook,
        session: AsyncSession,
        start_date: Optional[date],
        end_date: Optional[date]
    ):
        """Создать лист с проблемными студентами"""
        ws = wb.create_sheet("Проблемные студенты")
        
        # Стили
        header_font = Font(bold=True, size=12, color="FFFFFF")
        header_fill = PatternFill(start_color="C00000", end_color="C00000", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        
        cell_alignment = Alignment(horizontal="left", vertical="center")
        number_alignment = Alignment(horizontal="center", vertical="center")
        
        border_side = Side(style='thin', color='000000')
        border = Border(left=border_side, right=border_side, top=border_side, bottom=border_side)
        
        # Заголовок
        ws.merge_cells('A1:F1')
        title_cell = ws['A1']
        title_cell.value = "ПРОБЛЕМНЫЕ СТУДЕНТЫ (пропуски > 30%)"
        title_cell.font = Font(bold=True, size=14)
        title_cell.alignment = Alignment(horizontal="center", vertical="center")
        
        # Период
        ws.merge_cells('A2:F2')
        period_cell = ws['A2']
        if start_date and end_date:
            period_cell.value = f"Период: {start_date.strftime('%d.%m.%Y')} - {end_date.strftime('%d.%m.%Y')}"
        else:
            period_cell.value = f"Дата формирования: {datetime.now().strftime('%d.%m.%Y %H:%M')}"
        period_cell.alignment = Alignment(horizontal="center", vertical="center")
        
        ws.append([])
        
        # Заголовки столбцов
        headers = [
            'Группа',
            'ФИО студента',
            'Всего уроков',
            'Присутствовал',
            'Пропустил',
            'Процент пропусков'
        ]
        ws.append(headers)
        
        header_row = ws[4]
        for cell in header_row:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = border
        
        # Получаем проблемных студентов
        problem_students = await AttendanceExportService._get_problem_students_data(
            session, start_date, end_date
        )
        
        if not problem_students:
            ws.append(['', 'Проблемных студентов не обнаружено', '', '', '', ''])
            ws.merge_cells('B5:F5')
            ws['B5'].alignment = Alignment(horizontal="center", vertical="center")
            ws['B5'].font = Font(italic=True, color="006100")
        else:
            # Заполняем данные
            for idx, student_data in enumerate(problem_students, start=5):
                ws.append([
                    student_data['group_name'],
                    student_data['student_name'],
                    student_data['total_lessons'],
                    student_data['present_count'],
                    student_data['absent_count'],
                    student_data['absent_percent']
                ])
                
                current_row = ws[idx]
                current_row[0].alignment = cell_alignment
                current_row[1].alignment = cell_alignment
                for i in range(2, 6):
                    current_row[i].alignment = number_alignment
                
                # Цветовая индикация
                percent_cell = current_row[5]
                absent_percent = student_data['absent_percent']
                if absent_percent >= 50:
                    percent_cell.fill = PatternFill(start_color="FF0000", end_color="FF0000", fill_type="solid")
                    percent_cell.font = Font(bold=True, color="FFFFFF")
                elif absent_percent >= 30:
                    percent_cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
                
                for cell in current_row:
                    cell.border = border
        
        # Настройка ширины столбцов
        ws.column_dimensions['A'].width = 20  # Группа
        ws.column_dimensions['B'].width = 35  # ФИО
        ws.column_dimensions['C'].width = 14  # Всего уроков
        ws.column_dimensions['D'].width = 15  # Присутствовал
        ws.column_dimensions['E'].width = 12  # Пропустил
        ws.column_dimensions['F'].width = 18  # Процент пропусков
        
        ws.row_dimensions[1].height = 25
        ws.row_dimensions[4].height = 30
    
    @staticmethod
    async def _create_absence_reasons_sheet(
        wb: Workbook,
        session: AsyncSession,
        start_date: Optional[date],
        end_date: Optional[date]
    ):
        """Создать лист с причинами пропусков"""
        ws = wb.create_sheet("Причины пропусков")
        
        # Стили
        header_font = Font(bold=True, size=12, color="FFFFFF")
        header_fill = PatternFill(start_color="70AD47", end_color="70AD47", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")
        
        cell_alignment = Alignment(horizontal="left", vertical="center")
        number_alignment = Alignment(horizontal="center", vertical="center")
        
        border_side = Side(style='thin', color='000000')
        border = Border(left=border_side, right=border_side, top=border_side, bottom=border_side)
        
        # Заголовок
        ws.merge_cells('A1:C1')
        title_cell = ws['A1']
        title_cell.value = "СТАТИСТИКА ПРИЧИН ПРОПУСКОВ"
        title_cell.font = Font(bold=True, size=14)
        title_cell.alignment = Alignment(horizontal="center", vertical="center")
        
        # Период
        ws.merge_cells('A2:C2')
        period_cell = ws['A2']
        if start_date and end_date:
            period_cell.value = f"Период: {start_date.strftime('%d.%m.%Y')} - {end_date.strftime('%d.%m.%Y')}"
        else:
            period_cell.value = f"Дата формирования: {datetime.now().strftime('%d.%m.%Y %H:%M')}"
        period_cell.alignment = Alignment(horizontal="center", vertical="center")
        
        ws.append([])
        
        # Заголовки столбцов
        headers = ['Причина', 'Количество', 'Процент']
        ws.append(headers)
        
        header_row = ws[4]
        for cell in header_row:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = border
        
        # Получаем статистику причин
        reasons_data = await AttendanceExportService._get_absence_reasons_data(
            session, start_date, end_date
        )
        
        total_absences = sum(r['count'] for r in reasons_data)
        
        # Заполняем данные
        for idx, reason_data in enumerate(reasons_data, start=5):
            percent = (reason_data['count'] / total_absences * 100) if total_absences > 0 else 0
            
            ws.append([
                reason_data['reason'],
                reason_data['count'],
                f"{percent:.1f}%"
            ])
            
            current_row = ws[idx]
            current_row[0].alignment = cell_alignment
            current_row[1].alignment = number_alignment
            current_row[2].alignment = number_alignment
            
            for cell in current_row:
                cell.border = border
        
        # Итоговая строка
        if reasons_data:
            total_row_idx = len(reasons_data) + 5
            ws.append(['ИТОГО:', total_absences, '100%'])
            
            total_row = ws[total_row_idx]
            for cell in total_row:
                cell.font = Font(bold=True)
                cell.border = border
                cell.alignment = number_alignment
            total_row[0].alignment = cell_alignment
        
        # Настройка ширины столбцов
        ws.column_dimensions['A'].width = 30  # Причина
        ws.column_dimensions['B'].width = 15  # Количество
        ws.column_dimensions['C'].width = 15  # Процент
        
        ws.row_dimensions[1].height = 25
        ws.row_dimensions[4].height = 20
    
    @staticmethod
    async def _get_groups_attendance_data(
        session: AsyncSession,
        start_date: Optional[date],
        end_date: Optional[date]
    ) -> List[Dict[str, Any]]:
        """Получить данные по посещаемости групп"""
        # Получаем все группы
        result = await session.execute(
            select(Group).options(selectinload(Group.students))
        )
        groups = result.scalars().all()
        
        groups_data = []
        
        for group in groups:
            # Получаем уроки группы за период
            query = select(Lesson).where(Lesson.group_id == group.id)
            if start_date:
                query = query.where(Lesson.date >= start_date)
            if end_date:
                query = query.where(Lesson.date <= end_date)
            
            result = await session.execute(query)
            lessons = result.scalars().all()
            
            if not lessons:
                continue
            
            # Получаем записи посещаемости
            lesson_ids = [l.id for l in lessons]
            result = await session.execute(
                select(Attendance).where(Attendance.lesson_id.in_(lesson_ids))
            )
            attendances = result.scalars().all()
            
            # Подсчитываем статистику
            present_count = sum(1 for a in attendances if a.status == AttendanceStatus.PRESENT)
            absent_count = sum(1 for a in attendances if a.status == AttendanceStatus.ABSENT)
            
            # Получаем причины отсутствий (из Absence)
            student_ids = [s.id for s in group.students] if group.students else []
            if student_ids:
                query = select(Absence).where(Absence.student_id.in_(student_ids))
                if start_date:
                    query = query.where(Absence.start_date >= start_date)
                if end_date:
                    query = query.where(Absence.start_date <= end_date)
                
                result = await session.execute(query)
                absences = result.scalars().all()
                
                sick_count = sum(1 for a in absences if a.reason == AbsenceReason.SICK)
                excused_count = sum(1 for a in absences if a.reason == AbsenceReason.EXCUSED)
            else:
                sick_count = 0
                excused_count = 0
            
            total_records = len(attendances)
            attendance_rate = round((present_count / total_records * 100), 1) if total_records > 0 else 0
            
            groups_data.append({
                'group_name': group.name,
                'students_count': len(group.students) if group.students else 0,
                'total_lessons': len(lessons),
                'present_count': present_count,
                'absent_count': absent_count,
                'sick_count': sick_count,
                'excused_count': excused_count,
                'attendance_rate': attendance_rate
            })
        
        # Сортируем по посещаемости (худшие первыми)
        groups_data.sort(key=lambda x: x['attendance_rate'])
        
        return groups_data
    
    @staticmethod
    async def _get_problem_students_data(
        session: AsyncSession,
        start_date: Optional[date],
        end_date: Optional[date]
    ) -> List[Dict[str, Any]]:
        """Получить данные по проблемным студентам (пропуски > 30%)"""
        # Получаем всех студентов
        result = await session.execute(
            select(Student).options(selectinload(Student.group))
        )
        students = result.scalars().all()
        
        problem_students = []
        
        for student in students:
            if not student.group:
                continue
            
            # Получаем уроки группы студента
            query = select(Lesson).where(Lesson.group_id == student.group_id)
            if start_date:
                query = query.where(Lesson.date >= start_date)
            if end_date:
                query = query.where(Lesson.date <= end_date)
            
            result = await session.execute(query)
            lessons = result.scalars().all()
            
            if not lessons:
                continue
            
            lesson_ids = [l.id for l in lessons]
            
            # Получаем записи посещаемости студента
            result = await session.execute(
                select(Attendance).where(
                    and_(
                        Attendance.lesson_id.in_(lesson_ids),
                        Attendance.student_id == student.id
                    )
                )
            )
            attendances = result.scalars().all()
            
            if not attendances:
                continue
            
            present_count = sum(1 for a in attendances if a.status == AttendanceStatus.PRESENT)
            absent_count = sum(1 for a in attendances if a.status == AttendanceStatus.ABSENT)
            
            total_records = len(attendances)
            absent_percent = round((absent_count / total_records * 100), 1) if total_records > 0 else 0
            
            # Только студенты с пропусками > 30%
            if absent_percent > 30:
                problem_students.append({
                    'group_name': student.group.name,
                    'student_name': student.full_name,
                    'total_lessons': total_records,
                    'present_count': present_count,
                    'absent_count': absent_count,
                    'absent_percent': absent_percent
                })
        
        # Сортируем по проценту пропусков (худшие первыми)
        problem_students.sort(key=lambda x: x['absent_percent'], reverse=True)
        
        return problem_students
    
    @staticmethod
    async def _get_absence_reasons_data(
        session: AsyncSession,
        start_date: Optional[date],
        end_date: Optional[date]
    ) -> List[Dict[str, Any]]:
        """Получить статистику причин пропусков"""
        # Получаем все отсутствия за период
        query = select(Absence)
        if start_date:
            query = query.where(Absence.start_date >= start_date)
        if end_date:
            query = query.where(Absence.start_date <= end_date)
        
        result = await session.execute(query)
        absences = result.scalars().all()
        
        # Подсчитываем по причинам
        reasons_count = {}
        for absence in absences:
            reason = absence.reason
            if reason == AbsenceReason.SICK:
                reason_text = "Болезнь"
            elif reason == AbsenceReason.EXCUSED:
                reason_text = "Уважительная причина"
            elif reason == AbsenceReason.FAMILY:
                reason_text = "Семейные обстоятельства"
            else:
                reason_text = "Неуважительная причина"
            
            reasons_count[reason_text] = reasons_count.get(reason_text, 0) + 1
        
        # Также считаем пропуски без причины (из Attendance)
        query = select(Attendance).where(Attendance.status == AttendanceStatus.ABSENT)
        if start_date or end_date:
            query = query.join(Lesson)
            if start_date:
                query = query.where(Lesson.date >= start_date)
            if end_date:
                query = query.where(Lesson.date <= end_date)
        
        result = await session.execute(query)
        absent_attendances = result.scalars().all()
        
        # Пропуски без указания причины
        unexplained_count = len(absent_attendances) - sum(reasons_count.values())
        if unexplained_count > 0:
            reasons_count["Без указания причины"] = unexplained_count
        
        # Формируем список
        reasons_data = [
            {'reason': reason, 'count': count}
            for reason, count in reasons_count.items()
        ]
        
        # Сортируем по количеству (больше первыми)
        reasons_data.sort(key=lambda x: x['count'], reverse=True)
        
        return reasons_data
    
    @staticmethod
    def get_filename(start_date: Optional[date] = None, end_date: Optional[date] = None) -> str:
        """Получить имя файла для экспорта"""
        if start_date and end_date:
            return f"attendance_{start_date.strftime('%Y_%m_%d')}_{end_date.strftime('%Y_%m_%d')}.xlsx"
        else:
            now = datetime.now()
            return f"attendance_{now.strftime('%Y_%m')}.xlsx"
