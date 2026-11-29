from abc import ABC, abstractmethod
from src.domain.models import AttendanceReport

class BaseGenerator(ABC):
    @abstractmethod
    def generate(self, report: AttendanceReport, output_path: str) -> None:
        """מתודה אבסטרקטיבית מחייבת להפקת קובץ הפלט מתוך אובייקט הדו"ח"""
        pass