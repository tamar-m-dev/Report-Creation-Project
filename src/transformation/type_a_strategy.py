
import random
import calendar
from dataclasses import replace
from datetime import date, time

from src.domain.models import (
    AttendanceReport,
    TypeARow,
    TypeASummary,
    ReportType,
)
from src.transformation.base_strategy import BaseTransformationStrategy


class TypeAStrategy(BaseTransformationStrategy):

    ENTRY_TIMES = [
        (7, 45),
        (8, 0),
        (8, 15),
        (8, 30),
        (9, 0),
    ]

    DURATION_OPTIONS = [
        6.5,
        7.0,
        7.25,
        7.5,
        7.75,
        8.0,
    ]

    BREAK_OPTIONS = [0.5, 0.75]

    def _weekday_name(self, value: date) -> str:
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

    def _to_time(self, minutes: int) -> time:
        return time(minutes // 60, minutes % 60)

    def _split_hours(self, total_hours: float, rng):
        units = round(total_hours * 4)

        if units <= 0:
            return 0.0, 0.0, 0.0

        # חלוקה סינתטית בין סוגי השעות
        max_125 = min(round(units * 0.25), units)
        hours_125 = rng.randint(0, max_125)

        remaining = units - hours_125
        max_150 = min(round(units * 0.15), remaining)
        hours_150 = rng.randint(0, max_150)

        hours_100 = units - hours_125 - hours_150

        return (
            hours_100 / 4,
            hours_125 / 4,
            hours_150 / 4,
        )

    def _generate_day(self, current_date: date, rng):
        entry_hour, entry_minute = rng.choice(self.ENTRY_TIMES)
        entry_minutes = entry_hour * 60 + entry_minute

        break_hours = rng.choice(self.BREAK_OPTIONS)
        total_hours = rng.choice(self.DURATION_OPTIONS)

        break_minutes = round(break_hours * 60)

        exit_minutes = (
            entry_minutes
            + round(total_hours * 60)
            + break_minutes
        )

        hours_100, hours_125, hours_150 = self._split_hours(
            total_hours,
            rng
        )

        return TypeARow(
            date=current_date,
            day_of_week=self._weekday_name(current_date),
            site=None,
            entry_time=self._to_time(entry_minutes),
            exit_time=self._to_time(exit_minutes),
            break_hours=break_hours,
            total_hours=total_hours,
            hours_100=hours_100,
            hours_125=hours_125,
            hours_150=hours_150,
        )

    def _create_month_rows(self, rows, rng):
        if not rows:
            return []

        first_date = min(row.date for row in rows)
        year = first_date.year
        month = first_date.month

        existing_rows = {
            row.date: row
            for row in rows
            if isinstance(row, TypeARow)
        }

        number_of_days = calendar.monthrange(year, month)[1]

        complete_rows = []

        for day in range(1, number_of_days + 1):
            current_date = date(year, month, day)

            if current_date in existing_rows:
                original = existing_rows[current_date]

                # אם קיימים נתונים תקינים, נשמור אותם
                if (
                    original.entry_time is not None
                    and original.exit_time is not None
                    and original.total_hours > 0
                ):
                    complete_rows.append(original)
                else:
                    # יום שלא זוהה יקבל נתונים סינתטיים
                    complete_rows.append(
                        self._generate_day(current_date, rng)
                    )
            else:
                # תאריך שלא זוהה יקבל נתונים סינתטיים
                complete_rows.append(
                    self._generate_day(current_date, rng)
                )

        return complete_rows

    def transform(
        self,
        report: AttendanceReport,
        seed: int = 42
    ) -> AttendanceReport:

        rng = random.Random(seed)

        complete_rows = self._create_month_rows(
            report.rows,
            rng
        )

        new_rows = []

        for row in complete_rows:
            if not isinstance(row, TypeARow):
                new_rows.append(row)
                continue

            # שינוי קטן בשעת הכניסה, תוך שמירה על משך העבודה
            shift = rng.choice([-15, 0, 15])

            entry_minutes = (
                row.entry_time.hour * 60
                + row.entry_time.minute
            )

            duration_minutes = round(row.total_hours * 60)
            break_minutes = round(row.break_hours * 60)

            new_entry = entry_minutes + shift
            new_exit = (
                new_entry
                + duration_minutes
                + break_minutes
            )

            if new_entry < 0 or new_exit >= 1440:
                new_entry = entry_minutes
                new_exit = (
                    entry_minutes
                    + duration_minutes
                    + break_minutes
                )

            hours_100, hours_125, hours_150 = (
                self._split_hours(row.total_hours, rng)
            )

            new_rows.append(
                replace(
                    row,
                    entry_time=self._to_time(new_entry),
                    exit_time=self._to_time(new_exit),
                    hours_100=hours_100,
                    hours_125=hours_125,
                    hours_150=hours_150,
                )
            )

        total_days = len(new_rows)

        total_break_hours = round(
            sum(row.break_hours for row in new_rows), 2
        )

        total_hours = round(
            sum(row.total_hours for row in new_rows), 2
        )

        total_100 = round(
            sum(row.hours_100 for row in new_rows), 2
        )

        total_125 = round(
            sum(row.hours_125 for row in new_rows), 2
        )

        total_150 = round(
            sum(row.hours_150 for row in new_rows), 2
        )

        summary = TypeASummary(
            total_days=total_days,
            total_break_hours=total_break_hours,
            total_hours=total_hours,
            total_hours_100=total_100,
            total_hours_125=total_125,
            total_hours_150=total_150,
        )

        return AttendanceReport(
            report_type=ReportType.TYPE_A,
            rows=new_rows,
            summary=summary,
        )
