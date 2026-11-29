
from abc import ABC, abstractmethod
from src.domain.models import ReportType


class BaseReportMatcher(ABC):

    @abstractmethod
    def match_score(self, raw_text: str) -> int:
        """מחזיר ציון התאמה של הטקסט לסוג הדוח הספציפי"""
        pass

    @property
    @abstractmethod
    def report_type(self) -> ReportType:
        """מחזיר את סוג הדוח (TYPE_A או TYPE_B)"""
        pass
