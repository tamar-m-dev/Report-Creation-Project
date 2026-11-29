from abc import ABC, abstractmethod
from src.domain.models import AttendanceReport

class BaseTransformationStrategy(ABC):
    @abstractmethod
    def transform(self, report: AttendanceReport, seed: int = 42) -> AttendanceReport:
        """מתודה אבסטרקטיבית מחייבת לכל אסטרטגיית טרנספורמציה של דו"ח"""
        pass