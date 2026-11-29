
from dataclasses import dataclass
from datetime import date, time
from enum import Enum
from typing import Optional, Union


class ReportType(str, Enum):
    TYPE_A = "TYPE_A"
    TYPE_B = "TYPE_B"


@dataclass(frozen=True)
class AttendanceRow:
    date: date
    day_of_week: Optional[str] = None


@dataclass(frozen=True)
class TypeARow(AttendanceRow):
    site: Optional[str] = None
    entry_time: Optional[time] = None
    exit_time: Optional[time] = None
    break_hours: float = 0.0
    total_hours: float = 0.0
    hours_100: float = 0.0
    hours_125: float = 0.0
    hours_150: float = 0.0


@dataclass(frozen=True)
class TypeBRow(AttendanceRow):
    entry_time: Optional[time] = None
    exit_time: Optional[time] = None
    total_hours: float = 0.0
    notes: Optional[str] = None
    is_day_off: bool = False


@dataclass(frozen=True)
class ReportSummary:
    total_days: Optional[int] = None


@dataclass(frozen=True)
class TypeASummary(ReportSummary):
    total_break_hours: float = 0.0
    total_hours: float = 0.0
    total_hours_100: float = 0.0
    total_hours_125: float = 0.0
    total_hours_150: float = 0.0


@dataclass(frozen=True)
class TypeBSummary(ReportSummary):
    total_monthly_hours: float = 0.0
    hourly_rate: float = 32.35
    total_payment: float = 0.0


@dataclass
class AttendanceReport:
    report_type: ReportType
    rows: list[Union[TypeARow, TypeBRow]]
    summary: Union[TypeASummary, TypeBSummary]
