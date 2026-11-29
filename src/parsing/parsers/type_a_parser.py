
import re
import calendar
from datetime import datetime, date

from src.domain.models import (
    AttendanceReport,
    TypeARow,
    TypeASummary,
    ReportType,
)
from .base_parser import BaseParser


class TypeAParser(BaseParser):

    DATE_PATTERN = re.compile(
        r"(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(\d{2,4})"
    )

    TIME_PATTERN = re.compile(
        r"(?<!\d)(\d{1,2}):(\d{2})(?!\d)"
    )

    DAY_MAP = {
        "ראשון": "יום ראשון",
        "שני": "יום שני",
        "שלישי": "יום שלישי",
        "רביעי": "יום רביעי",
        "חמישי": "יום חמישי",
        "שישי": "יום שישי",
        "שבת": "יום שבת",
    }

    def __init__(self):
        super().__init__(ReportType.TYPE_A)
        self._parsed_rows = []

    def parse(self, raw_text: str) -> AttendanceReport:
        self._parsed_rows = []

        text = self._clean_text(raw_text)
        lines = text.splitlines()

        dates = self._extract_dates(lines)

        if not dates:
            raise ValueError(
                "לא נמצאו תאריכים בדוח. לא ניתן לזהות את החודש והשנה."
            )

        time_rows = self._extract_work_times(lines)
        sites = self._extract_sites(lines)

        # קודם בונים את השורות שהתאריך שלהן זוהה.
        detected_rows = {}

        for index, current_date in enumerate(dates):
            entry = None
            exit_ = None
            break_hours = 0.0
            total_hours = 0.0
            site = sites[index] if index < len(sites) else None

            if index < len(time_rows):
                entry, exit_, break_hours = time_rows[index]

                duration = (
                    self._minutes(exit_)
                    - self._minutes(entry)
                    - round(break_hours * 60)
                )

                if 0 < duration <= 12 * 60:
                    total_hours = round(duration / 60, 2)
                else:
                    entry = None
                    exit_ = None
                    break_hours = 0.0

            detected_rows[current_date] = TypeARow(
                date=current_date,
                day_of_week=self._weekday_name(current_date),
                site=site,
                entry_time=entry,
                exit_time=exit_,
                break_hours=break_hours,
                total_hours=total_hours,
                hours_100=total_hours,
                hours_125=0.0,
                hours_150=0.0,
            )

        # מזהים את החודש והשנה מתוך התאריכים שנמצאו.
        report_date = dates[0]
        year = report_date.year
        month = report_date.month

        # יוצרים שורה לכל יום בחודש.
        number_of_days = calendar.monthrange(year, month)[1]

        for day in range(1, number_of_days + 1):
            current_date = date(year, month, day)

            if current_date in detected_rows:
                row = detected_rows[current_date]
            else:
                # יום שלא זוהה בפירסור נשמר עם אפס שעות.
                row = TypeARow(
                    date=current_date,
                    day_of_week=self._weekday_name(current_date),
                    site=None,
                    entry_time=None,
                    exit_time=None,
                    break_hours=0.0,
                    total_hours=0.0,
                    hours_100=0.0,
                    hours_125=0.0,
                    hours_150=0.0,
                )

            self._parsed_rows.append(row)

        summary = self._parse_summary()

        return AttendanceReport(
            report_type=ReportType.TYPE_A,
            rows=self._parsed_rows,
            summary=summary,
        )

    def _extract_dates(self, lines):
        dates = []

        for line in lines:
            match = self.DATE_PATTERN.search(line)

            if not match:
                continue

            parsed = self._parse_date(match.group(0))

            if parsed and parsed not in dates:
                dates.append(parsed)

        return sorted(dates)

    def _extract_work_times(self, lines):
        rows = []

        for line in lines:
            matches = self.TIME_PATTERN.findall(line)

            if len(matches) != 3:
                continue

            values = [
                self._parse_time(f"{hour}:{minute}")
                for hour, minute in matches
            ]

            if any(value is None for value in values):
                continue

            # לפי מבנה הדוח: הפסקה, יציאה, כניסה
            break_time, exit_time, entry_time = values

            if self._minutes(break_time) > 120:
                continue

            if exit_time <= entry_time:
                continue

            break_hours = round(
                self._minutes(break_time) / 60,
                2
            )

            duration = (
                self._minutes(exit_time)
                - self._minutes(entry_time)
                - self._minutes(break_time)
            )

            if duration <= 0 or duration > 12 * 60:
                continue

            rows.append((
                entry_time,
                exit_time,
                break_hours,
            ))

        return rows

    def _extract_sites(self, lines):
        sites = []

        for line in lines:
            cleaned = line.strip()

            if not cleaned:
                continue

            if re.search(r"\d", cleaned):
                continue

            if any(word in cleaned for word in [
                "תאריך", "כניסה", "יציאה", "הפסקה",
                "סה", "שעות", "יום", "עובד",
                "נ.ע.", "בעמ", "כח אדם",
                "100%", "125%", "150%"
            ]):
                continue

            if len(cleaned) <= 20:
                cleaned = cleaned.strip(" |.,;:'\"")

                if cleaned and cleaned not in self.DAY_MAP:
                    sites.append(cleaned)

        return sites

    def _parse_summary(self):
        worked_rows = [
            row for row in self._parsed_rows
            if row.total_hours > 0
        ]

        total_days = len(worked_rows)

        total_hours = round(
            sum(row.total_hours for row in self._parsed_rows),
            2
        )

        total_break_hours = round(
            sum(row.break_hours for row in self._parsed_rows),
            2
        )

        total_100 = round(
            sum(row.hours_100 for row in self._parsed_rows),
            2
        )

        total_125 = round(
            sum(row.hours_125 for row in self._parsed_rows),
            2
        )

        total_150 = round(
            sum(row.hours_150 for row in self._parsed_rows),
            2
        )

        return TypeASummary(
            total_days=total_days,
            total_break_hours=total_break_hours,
            total_hours=total_hours,
            total_hours_100=total_100,
            total_hours_125=total_125,
            total_hours_150=total_150,
        )

    def _parse_date(self, value):
        for fmt in ("%d/%m/%Y", "%d/%m/%y"):
            try:
                return datetime.strptime(value, fmt).date()
            except ValueError:
                continue

        return None

    def _parse_time(self, value):
        try:
            return datetime.strptime(value, "%H:%M").time()
        except ValueError:
            return None

    def _minutes(self, value):
        return value.hour * 60 + value.minute

    def _weekday_name(self, value: date):
        days = [
            "יום שני",
            "יום שלישי",
            "יום רביעי",
            "יום חמישי",
            "יום שישי",
            "יום שבת",
            "יום ראשון",
        ]

        return days[value.weekday()]

    def _is_row_line(self, line):
        return bool(self.DATE_PATTERN.search(line))

    def _parse_row(self, line):
        # הפענוח מתבצע ברמת הדוח כולו בתוך parse()
        return None
