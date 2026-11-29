from abc import ABC, abstractmethod


class BaseOCR(ABC):
    """מחלקת בסיס אבסטרקטית למנועי OCR"""

    @abstractmethod
    def extract_text(self, pdf_path: str) -> str:
        """מחלץ טקסט גולמי מקובץ PDF"""
        pass