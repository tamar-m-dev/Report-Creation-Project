
import re
import calendar
from datetime import datetime, date, time

from src.domain.models import (
    AttendanceReport,
    TypeBRow,
    TypeBSummary,
    ReportType,
)
from .base_parser import BaseParser


class TypeBParser(BaseParser):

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
        super().__init__(report_type=ReportType.TYPE_B)
        self._parsed_rows = []

    # --------------------------------------------------
    # Main parsing
    # --------------------------------------------------

    def parse(self, raw_text: str) -> AttendanceReport:

        self._parsed_rows = []

        cleaned_text = self._clean_text(raw_text)
        lines = cleaned_text.splitlines()
        print("\n========== ALL OCR LINES ==========")

        for i, line in enumerate(lines):
            print(i, repr(line))

        print("========== END ALL OCR LINES ==========\n")
        # מציאת התאריכים התקינים כדי לזהות חודש ושנה
        valid_dates = []

        for line in lines:
            for match in re.findall(
                r"(?<!\d)\d{1,2}/\d{1,2}/\d{2,4}(?!\d)",
                line
            ):
                parsed = self._parse_date(match)

                if parsed:
                    valid_dates.append(parsed)

        if not valid_dates:
            raise ValueError(
                "לא נמצא תאריך תקין בדוח TYPE_B. "
                "לא ניתן לזהות את החודש והשנה."
            )

        # בחירת החודש והשנה שמופיעים בתדירות הגבוהה ביותר
        month_year_counts = {}

        for current_date in valid_dates:
            key = (current_date.year, current_date.month)
            month_year_counts[key] = month_year_counts.get(key, 0) + 1

        year, month = max(
            month_year_counts,
            key=month_year_counts.get
        )

        days_in_month = calendar.monthrange(year, month)[1]

        # יצירת כל תאריכי החודש
        expected_dates = [
            date(year, month, day)
            for day in range(1, days_in_month + 1)
        ]

        # איסוף שורות שיכולות להיות שורות נוכחות
        candidate_lines = []

        for line in lines:
            if self._is_candidate_line(line):
                candidate_lines.append(line)
        print("\n========== CANDIDATE LINES ==========")
        for i, line in enumerate(candidate_lines):
            print(i, repr(line))
        print("========== END CANDIDATE LINES ==========\n")
        # שיוך שורות לתאריכים
        rows_by_date = self._assign_lines(
            candidate_lines,
            expected_dates
        )

        # יצירת שורה לכל יום בחודש
        for current_date in expected_dates:

            line = rows_by_date.get(current_date)

            if line:
                row = self._parse_row_for_date(
                    line,
                    current_date
                )
            else:
                row = self._empty_row(current_date)

            self._parsed_rows.append(row)

        summary = self._parse_summary(lines)

        return AttendanceReport(
            report_type=self.report_type,
            rows=self._parsed_rows,
            summary=summary,
        )

    # --------------------------------------------------
    # Line identification
    # --------------------------------------------------

    def _is_row_line(self, line: str) -> bool:
        return self._is_candidate_line(line)

    def _is_candidate_line(self, line: str) -> bool:

        if re.search(
            r"\d{1,2}/\d{1,2}/\d{2,4}",
            line
        ):
            return True

        if re.search(
            r"(?<!\d)\d{1,2}:\d{2}(?!\d)",
            line
        ):
            return True

        return any(
            day in line
            for day in self.DAY_MAP
        )

    # --------------------------------------------------
    # Assign OCR lines to calendar dates
    # --------------------------------------------------
    def _assign_lines(
            self,
            candidate_lines: list[str],
            expected_dates: list[date]
    ) -> dict:

        rows_by_date = {}
        duplicate_dates = set()

        for line in candidate_lines:
            parsed_date = self._extract_date(line)

            # אין תאריך ברור — לא משייכים לפי ניחוש
            if parsed_date is None:
                continue

            # מתעלמים מתאריך שאינו שייך לחודש הדוח
            if parsed_date not in expected_dates:
                continue

            # אם אותו תאריך מופיע פעמיים, השיוך אינו חד-משמעי
            if parsed_date in rows_by_date:
                duplicate_dates.add(parsed_date)
                continue

            rows_by_date[parsed_date] = line

        # תאריך עם שתי שורות מועמדות אינו משויך אוטומטית
        for duplicated_date in duplicate_dates:
            rows_by_date.pop(duplicated_date, None)

        return rows_by_date

    # --------------------------------------------------
    # Parse a single row
    # --------------------------------------------------

    def _parse_row(self, line: str) -> TypeBRow | None:

        parsed_date = self._extract_date(line)

        if parsed_date is None:
            return None

        return self._parse_row_for_date(
            line,
            parsed_date
        )

    def _parse_row_for_date(
            self,
            line: str,
            current_date: date
    ) -> TypeBRow:

        cleaned = self._clean_line(line)
        times = self._extract_times(cleaned)

        entry_time = None
        exit_time = None
        total_hours = 0.0
        notes = ""

        if len(times) == 2:
            first, second = times

            start_minutes = first.hour * 60 + first.minute
            end_minutes = second.hour * 60 + second.minute

            if end_minutes > start_minutes:
                entry_time = first
                exit_time = second

                total_hours = round(
                    (end_minutes - start_minutes) / 60,
                    2
                )
            else:
                notes = "השעות שזוהו אינן מאפשרות חישוב תקין"

        elif len(times) == 1:
            notes = "זוהתה שעה אחת בלבד; חסרה שעה נוספת"

        elif len(times) > 2:
            notes = "זוהו יותר משתי שעות; נדרש בירור"

        else:
            notes = "לא זוהו שעות בשורה"

        detected_day = self._extract_day(cleaned)
        actual_day = self._weekday_name(current_date)

        if detected_day and detected_day != actual_day:
            notes += (
                f"; יום השבוע שזוהה ב-OCR ({detected_day}) "
                f"אינו תואם לתאריך ({actual_day})"
            )
        is_day_off = any(
            marker in cleaned
            for marker in ["חופש", "מחלה", "היעדרות", "לא עובד"]
        )
        return TypeBRow(
            is_day_off=is_day_off,
            date=current_date,
            day_of_week=actual_day,
            entry_time=entry_time,
            exit_time=exit_time,
            total_hours=total_hours,
            notes=notes

        )

    def _empty_row(self, current_date: date) -> TypeBRow:
        return TypeBRow(
            date=current_date,
            day_of_week=self._weekday_name(current_date),
            entry_time=None,
            exit_time=None,
            total_hours=0.0,
            notes="לא נמצאה שורת OCR שניתן לשייך לתאריך זה",
            is_day_off=False
        )

    # --------------------------------------------------
    # Date extraction
    # --------------------------------------------------

    def _extract_date(self, line: str) -> date | None:

        matches = re.findall(
            r"(?<!\d)(\d{1,2}/\d{1,2}/\d{2,4})(?!\d)",
            line
        )

        for value in matches:

            parsed = self._parse_date(value)

            if parsed:
                return parsed

        return None

    def _parse_date(self, value: str) -> date | None:

        for fmt in ("%d/%m/%Y", "%d/%m/%y"):

            try:
                return datetime.strptime(
                    value,
                    fmt
                ).date()

            except ValueError:
                continue

        return None

    # --------------------------------------------------
    # Time extraction
    # --------------------------------------------------
    def _extract_times(self, line: str) -> list[time]:

        # מסירים תאריכים תקינים כדי שלא יזוהו בטעות כשעות
        text = re.sub(
            r"(?<!\d)\d{1,2}/\d{1,2}/\d{2,4}(?!\d)",
            " ",
            line
        )

        result = []

        # שעות רגילות, כולל ספרה מיותרת אחת שה-OCR הוסיף לפני השעה
        standard_values = re.findall(
            r"(?<!\d)(\d{1,2}:\d{2})(?!\d)",
            text
        )

        # ניסיון נוסף לשעה עם ספרה מיותרת בתחילתה, למשל 912:00
        noisy_values = re.findall(
            r"(?<!\d)\d(\d{2}:\d{2})(?!\d)",
            text
        )

        standard_values.extend(noisy_values)
        for value in standard_values:
            parsed = self._parse_time(value)

            if parsed is not None and parsed not in result:
                result.append(parsed)

        # מסירים שעות שכבר זוהו
        for value in standard_values:
            text = text.replace(value, " ", 1)

        # שעות ללא נקודתיים, לדוגמה 1200 = 12:00
        compact_values = re.findall(
            r"(?<!\d)(\d{4})(?!\d)",
            text
        )

        for value in compact_values:
            hour = int(value[:2])
            minute = int(value[2:])

            if 0 <= hour <= 23 and 0 <= minute <= 59:
                parsed = time(hour, minute)

                if parsed not in result:
                    result.append(parsed)

        return sorted(result)

    def _parse_time(self, value: str) -> time | None:

        try:
            return datetime.strptime(
                value,
                "%H:%M"
            ).time()

        except ValueError:
            return None

    # --------------------------------------------------
    # Total hours extraction
    # --------------------------------------------------

    def _extract_total_hours(
        self,
        line: str
    ) -> float | None:

        text = re.sub(
            r"\d{1,2}/\d{1,2}/\d{2,4}",
            " ",
            line
        )

        text = re.sub(
            r"\d{1,2}:\d{2}",
            " ",
            text
        )

        values = re.findall(
            r"(?<![\d.])(\d{1,2}\.\d{1,2})(?!\d)",
            text
        )

        valid_values = []

        for value in values:

            try:
                number = float(value)

                if 0 < number <= 24:
                    valid_values.append(number)

            except ValueError:
                continue

        if not valid_values:
            return None

        return valid_values[-1]

    # --------------------------------------------------
    # Hebrew weekdays
    # --------------------------------------------------

    def _extract_day(self, line: str) -> str | None:

        for hebrew_day, full_day in self.DAY_MAP.items():

            if hebrew_day in line:
                return full_day

        return None

    def _weekday_name(self, current_date: date) -> str:

        names = [
            "יום שני",
            "יום שלישי",
            "יום רביעי",
            "יום חמישי",
            "יום שישי",
            "יום שבת",
            "יום ראשון",
        ]

        return names[current_date.weekday()]

    # --------------------------------------------------
    # Summary extraction
    # --------------------------------------------------

    def _parse_summary(
        self,
        lines: list[str]
    ) -> TypeBSummary:

        total_days = self._find_summary_number(
            lines,
            ["ימי עבודה", "ימים"]
        )

        total_monthly_hours = self._find_summary_number(
            lines,
            ["שעות חודשיות", "סהכ שעות"]
        )

        hourly_rate = self._find_summary_number(
            lines,
            ["מחיר לשעה"]
        )

        total_payment = self._find_summary_number(
            lines,
            ["סהכ לתשלום", "סהכ תשלום"]
        )

        # ערך ברירת המחדל שמוגדר במודל
        if hourly_rate is None:
            hourly_rate = TypeBSummary.__dataclass_fields__[
                "hourly_rate"
            ].default

        # חישוב חלופי אם הסיכום לא נקרא
        if total_days is None:

            total_days = sum(
                1
                for row in self._parsed_rows
                if row.entry_time is not None
                and row.exit_time is not None
            )

        if total_monthly_hours is None:

            total_monthly_hours = round(
                sum(
                    row.total_hours
                    for row in self._parsed_rows
                ),
                2
            )

        if total_payment is None:

            total_payment = round(
                total_monthly_hours * hourly_rate,
                2
            )

        return TypeBSummary(
            total_days=int(total_days),
            total_monthly_hours=round(
                total_monthly_hours,
                2
            ),
            hourly_rate=float(hourly_rate),
            total_payment=round(
                total_payment,
                2
            )
        )

    def _find_summary_number(
        self,
        lines: list[str],
        labels: list[str]
    ) -> float | None:

        for index, line in enumerate(lines):

            normalized = (
                line.replace(" ", "")
                .replace('"', "")
                .replace("״", "")
                .replace(":", "")
            )

            if not any(
                label.replace(" ", "") in normalized
                for label in labels
            ):
                continue

            # חיפוש מספר באותה שורה או בשתי השורות שאחריה
            for candidate_line in lines[index:index + 3]:

                values = re.findall(
                    r"(?<!\d)\d+(?:[.,]\d{1,2})?(?!\d)",
                    candidate_line
                )

                for value in values:

                    try:
                        return float(
                            value.replace(",", "")
                        )

                    except ValueError:
                        continue

        return None

    # --------------------------------------------------
    # Text cleanup
    # --------------------------------------------------

    def _clean_line(self, line: str) -> str:

        return (
            line.replace("|", " ")
            .replace("\u200e", "")
            .replace("\u200f", "")
            .strip()
        )
