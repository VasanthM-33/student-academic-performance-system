"""
Generates Excel (.xlsx) and Word (.docx) reports for faculty/coordinator use.
Every function returns an in-memory BytesIO buffer ready to be sent with
Flask's send_file - nothing is written to disk.
"""

from io import BytesIO
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from docx import Document
from docx.shared import Pt


HEADER_FILL = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True)


def build_excel_report(title, headers, rows):
    """
    title: string shown at the top of the sheet
    headers: list[str]
    rows: list[list] - each inner list matches the headers order
    Returns a BytesIO buffer containing the .xlsx file.
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "Report"

    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
    title_cell = ws.cell(row=1, column=1, value=title)
    title_cell.font = Font(bold=True, size=14)
    title_cell.alignment = Alignment(horizontal="center")

    ws.cell(row=2, column=1, value=f"Generated: {datetime.now().strftime('%d-%m-%Y %H:%M')}")

    header_row_index = 4
    for col_index, header in enumerate(headers, start=1):
        cell = ws.cell(row=header_row_index, column=col_index, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center")

    for row_offset, row_data in enumerate(rows, start=1):
        for col_index, value in enumerate(row_data, start=1):
            ws.cell(row=header_row_index + row_offset, column=col_index, value=value)

    for col_index, header in enumerate(headers, start=1):
        ws.column_dimensions[chr(64 + col_index) if col_index <= 26 else "A"].width = max(15, len(str(header)) + 4)

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


def build_word_report(title, headers, rows, subtitle=None):
    """
    Same shape as build_excel_report but produces a .docx with a proper table.
    """
    doc = Document()

    heading = doc.add_heading(title, level=1)
    heading.alignment = 1  # center

    if subtitle:
        sub = doc.add_paragraph(subtitle)
        sub.alignment = 1

    generated = doc.add_paragraph(f"Generated: {datetime.now().strftime('%d-%m-%Y %H:%M')}")
    generated.runs[0].font.size = Pt(9)

    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Light Grid Accent 1"

    header_cells = table.rows[0].cells
    for i, header in enumerate(headers):
        header_cells[i].text = str(header)
        for paragraph in header_cells[i].paragraphs:
            for run in paragraph.runs:
                run.font.bold = True

    for row_data in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row_data):
            cells[i].text = "" if value is None else str(value)

    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer
