
import random
from dataclasses import replace
from datetime import time

from src.domain.models import (
    AttendanceReport,
    TypeBRow,
    TypeBSummary,
    ReportType,
)
from src.transformation.base_strategy import BaseTransformationStrategy


class TypeBStrategy(BaseTransformationStrategy):

    MAX_WORK_MINUTES = 12 * 60
    MIN_WORK_MINUTES = 15

    ENTRY_SHIFT_OPTIONS = [-30, -15, 0, 15, 30]
    DURATION_SHIFT_OPTIONS = [-30, -15, 0, 15, 30]

    # ברירת מחדל להשלמת שעה חסרה:
    # משך עבודה סביר של 3 שעות
    DEFAULT_DURATION_MINUTES = 180

    def _to_minutes(self, value: time) -> int:
        return value.hour * 60 + value.minute

    def _to_time(self, minutes: int) -> time:
        return time(minutes // 60, minutes % 60)

    def transform(
        self,
        report: AttendanceReport,
        seed: int = 42
    ) -> AttendanceReport:

        rng = random.Random(seed)
        new_rows = []

        for row in report.rows:

            if not isinstance(row, TypeBRow):
                new_rows.append(row)
                continue

            # יום חופש נשאר ריק
            if row.is_day_off:
                new_rows.append(
                    replace(
                        row,
                        entry_time=None,
                        exit_time=None,
                        total_hours=0.0
                    )
                )
                continue

            entry = row.entry_time
            exit_ = row.exit_time

            # שתי שעות קיימות
            if entry is not None and exit_ is not None:

                entry_minutes = self._to_minutes(entry)
                exit_minutes = self._to_minutes(exit_)

                duration = exit_minutes - entry_minutes

                if not (
                    self.MIN_WORK_MINUTES
                    <= duration
                    <= self.MAX_WORK_MINUTES
                ):
                    new_rows.append(row)
                    continue

                possible_durations = [
                    duration + shift
                    for shift in self.DURATION_SHIFT_OPTIONS
                    if self.MIN_WORK_MINUTES
                    <= duration + shift
                    <= self.MAX_WORK_MINUTES
                ]

                new_duration = rng.choice(possible_durations)

                possible_entries = [
                    entry_minutes + shift
                    for shift in self.ENTRY_SHIFT_OPTIONS
                    if 0 <= entry_minutes + shift
                    and entry_minutes + shift + new_duration < 1440
                ]

                if not possible_entries:
                    new_rows.append(row)
                    continue

                new_entry = rng.choice(possible_entries)
                new_exit = new_entry + new_duration

            # קיימת רק שעת כניסה
            elif entry is not None and exit_ is None:

                new_entry = self._to_minutes(entry)
                duration = self.DEFAULT_DURATION_MINUTES

                new_exit = new_entry + duration

                if new_exit >= 1440:
                    new_rows.append(row)
                    continue

            # קיימת רק שעת יציאה
            elif entry is None and exit_ is not None:

                new_exit = self._to_minutes(exit_)
                duration = self.DEFAULT_DURATION_MINUTES

                new_entry = new_exit - duration

                if new_entry < 0:
                    new_rows.append(row)
                    continue

            # אין בכלל שעות ואין זיהוי של יום עבודה
            else:
                new_rows.append(row)
                continue

            new_row = replace(
                row,
                entry_time=self._to_time(new_entry),
                exit_time=self._to_time(new_exit),
                total_hours=round(
                    (new_exit - new_entry) / 60,
                    2
                ),
                notes=""
            )

            new_rows.append(new_row)

        # חישוב סיכום מחדש
        total_monthly_hours = round(
            sum(
                row.total_hours
                for row in new_rows
                if isinstance(row, TypeBRow)
            ),
            2
        )

        total_days = sum(
            1
            for row in new_rows
            if isinstance(row, TypeBRow)
            and row.entry_time is not None
            and row.exit_time is not None
        )

        old_summary = report.summary

        hourly_rate = (
            old_summary.hourly_rate
            if isinstance(old_summary, TypeBSummary)
            else 32.35
        )

        new_summary = TypeBSummary(
            total_days=total_days,
            total_monthly_hours=total_monthly_hours,
            hourly_rate=hourly_rate,
            total_payment=round(
                total_monthly_hours * hourly_rate,
                2
            )
        )

        return AttendanceReport(
            report_type=ReportType.TYPE_B,
            rows=new_rows,
            summary=new_summary
        )
