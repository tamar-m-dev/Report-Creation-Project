
from .base_ocr import BaseOCR
import re
from pathlib import Path


class OCRProcessor:
    """מחלקה האחראית על הפעלת מנוע ה-OCR וניקוי הטקסט הגולמי"""

    def __init__(self, ocr_engine: BaseOCR):
        self.ocr_engine = ocr_engine

    def clean_raw_text(self, raw_text: str) -> str:
        if not raw_text:
            return ""

        cleaned = raw_text.replace('\u200e', '').replace('\u200f', '').replace('|', '1')

        cleaned = re.sub(
            r'(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(\d{2,4})',
            r'\1/\2/\3',
            cleaned
        )

        lines = []
        for line in cleaned.splitlines():
            corrected_line = line

            corrected_line = re.sub(r'\b[Oo](\d)', r'0\1', corrected_line)
            corrected_line = re.sub(r'(\d)[Oo]\b', r'\g<1>0', corrected_line)

            corrected_line = re.sub(r'₪\s*(\d)', r'\1', corrected_line)

            corrected_line = re.sub(r'[ \t]+', ' ', corrected_line)

            final_line = corrected_line.strip()
            if final_line:
                lines.append(final_line)

        return "\n".join(lines)

    def process(self, pdf_path: str | Path) -> str:
        """מפעיל את התהליך המלא: חילוץ טקסט וניקויו"""
        raw_text = self.ocr_engine.extract_text(pdf_path)
        return self.clean_raw_text(raw_text)
