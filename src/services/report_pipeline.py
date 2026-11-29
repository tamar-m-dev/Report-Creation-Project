
from pathlib import Path

from src.parsing.ocr import TesseractOCR, OCRProcessor
from src.parsing.classifier import (
    ReportClassifier,
    TypeAMatcher,
    TypeBMatcher,
)
from src.parsing.parsers import ParserFactory
from src.domain.models import AttendanceReport
from src.transformation.transformation_service import TransformationService
from src.generation.excel_generator import ExcelGenerator


class ReportPipeline:

    def __init__(self):
        self.ocr_processor = OCRProcessor(
            ocr_engine=TesseractOCR()
        )

        self.classifier = ReportClassifier()
        self.classifier.register_matcher(TypeAMatcher())
        self.classifier.register_matcher(TypeBMatcher())

        self.parser_factory = ParserFactory()
        self.transformation_service = TransformationService()
        self.excel_generator = ExcelGenerator()

    def process(
        self,
        pdf_path: Path | str,
        output_dir: Path | str = "output",
    ) -> AttendanceReport:

        pdf_path = Path(pdf_path)
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        # 1. OCR
        clean_text = self.ocr_processor.process(pdf_path)

        print("\n========== OCR TEXT ==========")
        print(f"קובץ: {pdf_path}")
        print(clean_text)
        print("========== END OCR TEXT ==========\n")

        # 2. זיהוי סוג הדוח
        report_type = self.classifier.classify(clean_text)

        if report_type == "UNKNOWN":
            raise ValueError(
                f"לא ניתן לזהות את סוג הדוח: {pdf_path}"
            )

        # 3. Parser
        parser = self.parser_factory.get_parser(report_type)
        report_data = parser.parse(clean_text)

        # 4. Transformation
        transformed_report = self.transformation_service.transform(
            report_data,
            seed=42,
        )

        # 5. Excel Generator
        excel_path = output_dir / f"{pdf_path.stem}_output.xlsx"

        self.excel_generator.generate(
            transformed_report,
            str(excel_path),
        )

        return transformed_report
