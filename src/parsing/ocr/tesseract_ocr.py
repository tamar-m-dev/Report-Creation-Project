
import os
from pathlib import Path
from typing import Optional

import cv2
import numpy as np
import pytesseract
from pdf2image import convert_from_path
from PIL import Image

from .base_ocr import BaseOCR


class TesseractOCR(BaseOCR):
    """מימוש מנוע OCR לזיהוי טקסט מתוך קובצי PDF"""

    def __init__(self, tesseract_cmd: Optional[str] = None, dpi: int = 400):
        pytesseract.pytesseract.tesseract_cmd = (
            tesseract_cmd or r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        )
        self.dpi = dpi
        self.poppler_path = r"C:\poppler\Library\bin"

    def _preprocess_image(self, image: Image.Image):
        """שיפור איכות התמונה לפני OCR"""

        # המרה למערך תמונה בגווני אפור
        gray = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2GRAY)

        # הגדלת ניגודיות מקומית
        clahe = cv2.createCLAHE(
            clipLimit=2.0,
            tileGridSize=(8, 8)
        )
        enhanced = clahe.apply(gray)

        # הסרת רעשים קלה
        denoised = cv2.medianBlur(enhanced, 3)

        # סף בינארי אדפטיבי
        processed = cv2.adaptiveThreshold(
            denoised,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            31,
            11
        )

        return processed

    def extract_text(self, pdf_path: str | Path) -> str:
        pdf_path = str(pdf_path)

        if not os.path.exists(pdf_path):
            raise FileNotFoundError(
                f"קובץ ה-PDF לא נמצא בנתיב: {pdf_path}"
            )

        if not os.path.exists(pytesseract.pytesseract.tesseract_cmd):
            raise FileNotFoundError("Tesseract לא נמצא בנתיב שהוגדר")

        if not os.path.exists(self.poppler_path):
            raise FileNotFoundError("Poppler לא נמצא בנתיב שהוגדר")

        try:
            images = convert_from_path(
                pdf_path,
                dpi=self.dpi,
                poppler_path=self.poppler_path
            )

            raw_text_pages = []

            for image in images:
                processed_image = self._preprocess_image(image)

                config = "--psm 6 -c preserve_interword_spaces=1"

                text = pytesseract.image_to_string(
                    processed_image,
                    lang="heb+eng",
                    config=config
                )

                raw_text_pages.append(text)

            return "\n".join(raw_text_pages)

        except Exception as e:
            raise RuntimeError(
                f"שגיאה בתהליך ה-OCR עבור הקובץ {pdf_path}: {e}"
            ) from e
