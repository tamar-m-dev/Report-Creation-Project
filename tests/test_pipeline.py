from src.parsing.ocr import OCRProcessor
from src.parsing.classifier.classifier import FlexibleClassifier
from src.parsing.classifier.type_a_matcher import TypeAMatcher
from src.parsing.classifier.type_b_matcher import TypeBMatcher
from src.parsing.parsers.type_a_parser import TypeAParser
from src.parsing.parsers.type_b_parser import TypeBParser
from src.transformation.strategy_registry import TransformationRegistry
from src.transformation.type_a_strategy import TypeATransformationStrategy
from src.generation.excel_generator import ExcelGenerator


class ReportPipeline:
    def __init__(self):
        # 1. אתחול מילון האסטרטגיות ורישום הסוגים
        self.registry = TransformationRegistry()
        self.registry.register("TYPE_A", TypeATransformationStrategy())
        # self.registry.register("TYPE_B", TypeBStrategy()) # להוסיף כשמוכן

        # 2. אתחול מסווג הדו"חות וה־Matchers
        self.classifier = FlexibleClassifier()
        self.classifier.register_matcher(TypeAMatcher())
        self.classifier.register_matcher(TypeBMatcher())

        # 3. אתחול מעבד ה־OCR
        self.ocr_processor = OCRProcessor()

    def process(self, source_path_or_text: str, output_path: str = 'attendance_report.xlsx', seed: int = 42) -> None:
        """
        מנהל את הצינור המלא מקצה לקצה:
        זיהוי קובץ/טקסט -> OCR (אם נדרש) -> סיווג אוטומטי -> פרסור -> טרנספורמציה -> גינרוט אקסל
        """
        print('מתחיל עיבוד בצינור הנתונים...')

        # שלב א': טיפול בקובץ מקור (PDF/תמונה) או בטקסט גולמי ישיר
        if source_path_or_text.endswith(('.pdf', '.png', '.jpg', '.jpeg')):
            print('מפעיל עיבוד OCR על קובץ המקור...')
            raw_text = self.ocr_processor.process(source_path_or_text)
        else:
            raw_text = source_path_or_text

            # שלב ב': סיווג אוטומטי של סוג הדו"ח (TYPE_A / TYPE_B)
            report_type = self.classifier.classify(raw_text)
            print(f'זוהה סוג דווח: {report_type}')

        # שלב ג': בחירת הפרסר המתאים לפי סוג הדו"ח
        if report_type == "TYPE_A":
            parser = TypeAParser()
        elif report_type == "TYPE_B":
            parser = TypeBParser()
        else:
            raise ValueError(f'לא נמצא פרסר מתאים עבור סוג הדו"ח: {report_type}')

        parsed_report = parser.parse(raw_text)
        print(f'הפרסור הושלם בהצלחה. זוהו {len(parsed_report.rows)} שורות.')

        # שלב ד': שליפת אסטרטגיית הטרנספורמציה מתוך ה־Registry והרצה
        strategy = self.registry.get_strategy(report_type)
        transformed_report = strategy.transform(parsed_report, seed=seed)
        print('הטרנספורמציה בוצעה בהצלחה.')

        # שלב ה': הפקת קובץ האקסל באמצעות ה־ExcelGenerator
        generator = ExcelGenerator()
        generator.generate(transformed_report, output_path)
        print(f'קובץ האקסל הופק בהצלחה בנתיב: {output_path}')