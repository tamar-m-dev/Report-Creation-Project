
from pathlib import Path

import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from src.generation.base_generator import BaseGenerator
from src.domain.models import (
    AttendanceReport,
    ReportType,
    TypeARow,
    TypeBRow,
)


class ExcelGenerator(BaseGenerator):

    def generate(self, report: AttendanceReport, output_path: str) -> None:
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        rows_data = []

        for row in report.rows:

            if isinstance(row, TypeARow):
                rows_data.append({
                    "תאריך": row.date,
                    "יום בשבוע": row.day_of_week,
                    "אתר": row.site or "",
                    "שעת כניסה": row.entry_time,
                    "שעת יציאה": row.exit_time,
                    "הפסקה": row.break_hours,
                    'סה"כ שעות': row.total_hours,
                    "שעות 100%": row.hours_100,
                    "שעות 125%": row.hours_125,
                    "שעות 150%": row.hours_150,
                })

            elif isinstance(row, TypeBRow):
                rows_data.append({
                    "תאריך": row.date,
                    "יום בשבוע": row.day_of_week,
                    "שעת כניסה": row.entry_time,
                    "שעת יציאה": row.exit_time,
                    'סה"כ שעות': row.total_hours,
                    "הערות": row.notes or "",
                    "יום חופש": "כן" if row.is_day_off else "לא",
                })

        df_rows = pd.DataFrame(rows_data)

        summary = report.summary

        if report.report_type == ReportType.TYPE_A:
            summary_data = {
                "מדד": [
                    "סוג דו\"ח",
                    "מספר ימי עבודה",
                    "סה\"כ שעות הפסקה",
                    "סה\"כ שעות",
                    "שעות 100%",
                    "שעות 125%",
                    "שעות 150%",
                ],
                "ערך": [
                    report.report_type.value,
                    summary.total_days or 0,
                    summary.total_break_hours,
                    summary.total_hours,
                    summary.total_hours_100,
                    summary.total_hours_125,
                    summary.total_hours_150,
                ],
            }

        else:
            summary_data = {
                "מדד": [
                    "סוג דו\"ח",
                    "מספר ימי עבודה",
                    "סה\"כ שעות חודשיות",
                    "מחיר לשעה",
                    "סה\"כ לתשלום",
                ],
                "ערך": [
                    report.report_type.value,
                    summary.total_days or 0,
                    summary.total_monthly_hours,
                    summary.hourly_rate,
                    summary.total_payment,
                ],
            }

        df_summary = pd.DataFrame(summary_data)

        with pd.ExcelWriter(
            output_file,
            engine="openpyxl",
            date_format="DD/MM/YYYY",
            datetime_format="DD/MM/YYYY",
        ) as writer:

            df_rows.to_excel(
                writer,
                sheet_name="פירוט נוכחות",
                index=False,
            )

            df_summary.to_excel(
                writer,
                sheet_name="סיכום חודשי",
                index=False,
            )

            self._format_sheet(writer.sheets["פירוט נוכחות"])
            self._format_sheet(writer.sheets["סיכום חודשי"])

        print(f"קובץ האקסל הופק בהצלחה: {output_file}")

    def _format_sheet(self, worksheet):
        header_fill = PatternFill(
            fill_type="solid",
            fgColor="1F4E78",
        )

        for cell in worksheet[1]:
            cell.font = Font(
                bold=True,
                color="FFFFFF",
            )
            cell.fill = header_fill
            cell.alignment = Alignment(
                horizontal="center",
                vertical="center",
            )

        for row in worksheet.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(
                    horizontal="center",
                    vertical="center",
                )

        for column_cells in worksheet.columns:
            max_length = max(
                len(str(cell.value or ""))
                for cell in column_cells
            )
            column_letter = get_column_letter(
                column_cells[0].column
            )
            worksheet.column_dimensions[column_letter].width = min(
                max(max_length + 3, 12),
                30,
            )

        worksheet.freeze_panes = "A2"
        worksheet.auto_filter.ref = worksheet.dimensions
        worksheet.sheet_view.rightToLeft = True
