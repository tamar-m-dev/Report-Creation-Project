
from src.domain.models import ReportType
from .base_parser import BaseParser
from .type_a_parser import TypeAParser
from .type_b_parser import TypeBParser


class ParserFactory:
    """
    מחלקת Factory המטפלת ביצירת הפרסר המתאים לפי סוג הדוח.
    """

    @staticmethod
    def get_parser(report_type: ReportType) -> BaseParser:

        if report_type == ReportType.TYPE_A:
            return TypeAParser()

        if report_type == ReportType.TYPE_B:
            return TypeBParser()

        raise ValueError(
            f"Unsupported report type for parsing: {report_type}"
        )
