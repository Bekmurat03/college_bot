"""
Сервис для экспорта нагрузки преподавателей в Excel
"""
from datetime import date, datetime
from typing import Optional
from io import BytesIO
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows
from sqlalchemy.ext.asyncio import AsyncSession

# Импортируем WorkloadService из bot
import sys
from pathlib import Path
bot_path = Path(__file__).resolve().parent.parent.parent.parent / "bot"
sys.path.insert(0, str(bot_path))

from bot.services.workload_service import WorkloadService


class WorkloadExportService:
    """Сервис для экспорта нагрузки в Excel"""
    
    @staticmethod
    async def generate_workload_excel(
        session: AsyncSession,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> bytes:
        """
        Генерировать Excel-отчёт по нагрузке преподавателей
        
        Args:
            session: Сессия БД
            start_date: Начало периода
            end_date: Конец периода
        
        Returns:
            Байты Excel-файла
        """
        # Получаем данные о нагрузке всех преподавателей
        workloads = await WorkloadService.get_all_teachers_workload(
            session,
            start_date,
            end_date
        )
        
        if not workloads:
            # Создаём пустой файл с сообщением
            wb = Workbook()
            ws = wb.active
            ws.title = "Нагрузка"
            ws['A1'] = "Нет данных о преподавателях"
            
            output = BytesIO()
            wb.save(output)
            output.seek(0)
            return output.getvalue()
        
        # Подготавливаем данные для DataFrame
        data = []
        for workload in workloads:
            teacher = workload.get('teacher')
            if not teacher:
                continue
            
            data.append({
                'Преподаватель': teacher.full_name,
                'Всего пар': workload.get('total_lessons', 0),
                'Проведено': workload.get('completed', 0),
                'Запланировано': workload.get('scheduled', 0),
                'Принял замен': workload.get('replacements_given', 0),
                'Отдал замен': workload.get('replacements_taken', 0),
            })
        
        # Создаём DataFrame
        df = pd.DataFrame(data)
        
        # Создаём Excel workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Нагрузка преподавателей"
        
        # Стили
        header_font = Font(bold=True, size=12, color="FFFFFF")
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")
        
        cell_alignment = Alignment(horizontal="left", vertical="center")
        number_alignment = Alignment(horizontal="center", vertical="center")
        
        border_side = Side(style='thin', color='000000')
        border = Border(left=border_side, right=border_side, top=border_side, bottom=border_side)
        
        # Заголовок отчёта
        ws.merge_cells('A1:F1')
        title_cell = ws['A1']
        title_cell.value = "ОТЧЁТ ПО НАГРУЗКЕ ПРЕПОДАВАТЕЛЕЙ"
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
        
        # Пустая строка
        ws.append([])
        
        # Заголовки столбцов
        headers = ['Преподаватель', 'Всего пар', 'Проведено', 'Запланировано', 'Принял замен', 'Отдал замен']
        ws.append(headers)
        
        header_row = ws[4]
        for cell in header_row:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = border
        
        # Данные
        for idx, row in enumerate(data, start=5):
            ws.append([
                row['Преподаватель'],
                row['Всего пар'],
                row['Проведено'],
                row['Запланировано'],
                row['Принял замен'],
                row['Отдал замен']
            ])
            
            # Применяем стили к строке
            current_row = ws[idx]
            current_row[0].alignment = cell_alignment  # Имя преподавателя - слева
            for i in range(1, 6):
                current_row[i].alignment = number_alignment  # Числа - по центру
            
            for cell in current_row:
                cell.border = border
        
        # Итоговая строка
        total_row_idx = len(data) + 5
        ws.append([
            'ИТОГО:',
            df['Всего пар'].sum(),
            df['Проведено'].sum(),
            df['Запланировано'].sum(),
            df['Принял замен'].sum(),
            df['Отдал замен'].sum()
        ])
        
        total_row = ws[total_row_idx]
        for cell in total_row:
            cell.font = Font(bold=True)
            cell.border = border
            cell.alignment = number_alignment
        total_row[0].alignment = cell_alignment
        
        # Настройка ширины столбцов
        ws.column_dimensions['A'].width = 35  # Преподаватель
        ws.column_dimensions['B'].width = 12  # Всего пар
        ws.column_dimensions['C'].width = 12  # Проведено
        ws.column_dimensions['D'].width = 15  # Запланировано
        ws.column_dimensions['E'].width = 15  # Принял замен
        ws.column_dimensions['F'].width = 13  # Отдал замен
        
        # Высота строк
        ws.row_dimensions[1].height = 25  # Заголовок
        ws.row_dimensions[4].height = 20  # Заголовки столбцов
        
        # Сохраняем в BytesIO
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        return output.getvalue()
    
    @staticmethod
    def get_filename(start_date: Optional[date] = None, end_date: Optional[date] = None) -> str:
        """
        Получить имя файла для экспорта
        
        Returns:
            Имя файла в формате workload_YYYY_MM.xlsx или workload_YYYY_MM_DD_YYYY_MM_DD.xlsx
        """
        if start_date and end_date:
            return f"workload_{start_date.strftime('%Y_%m_%d')}_{end_date.strftime('%Y_%m_%d')}.xlsx"
        else:
            now = datetime.now()
            return f"workload_{now.strftime('%Y_%m')}.xlsx"
