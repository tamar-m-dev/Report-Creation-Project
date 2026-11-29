
from abc import ABC, abstractmethod
from src.domain.models import AttendanceReport, ReportType


class BaseParser(ABC):
    """
    מחלקת בסיס אבסטרקטית לכל מנתחי הדוחות.
    """

    def __init__(self, report_type: ReportType):
        self.report_type = report_type

    def parse(self, raw_text: str) -> AttendanceReport:
        cleaned_text = self._clean_text(raw_text)
        lines = cleaned_text.splitlines()

        # קודם מחלצים את כל שורות הנוכחות
        rows = []

        for line in lines:
            if self._is_row_line(line):
                parsed_row = self._parse_row(line)

                if parsed_row:
                    rows.append(parsed_row)

        # רק לאחר חילוץ השורות מחשבים את הסיכום
        summary = self._parse_summary(lines)

        return AttendanceReport(
            report_type=self.report_type,
            rows=rows,
            summary=summary,
        )

    def _clean_text(self, text: str) -> str:
        text = text.replace("│", "|")

        lines = [
            line.strip()
            for line in text.splitlines()
            if line.strip()
        ]

        return "\n".join(lines)

    @abstractmethod
    def _is_row_line(self, line: str) -> bool:
        pass

    @abstractmethod
    def _parse_row(self, line: str):
        pass

    @abstractmethod
    def _parse_summary(self, lines: list[str]):
        pass
