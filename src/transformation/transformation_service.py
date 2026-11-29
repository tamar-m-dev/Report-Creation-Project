
from src.domain.models import AttendanceReport, ReportType
from src.transformation.strategy_registry import TransformationRegistry
from src.transformation.type_a_strategy import TypeAStrategy
from src.transformation.type_b_strategy import TypeBStrategy


class TransformationService:

    def __init__(self):
        self.registry = TransformationRegistry()

        self.registry.register(
            ReportType.TYPE_A,
            TypeAStrategy()
        )

        self.registry.register(
            ReportType.TYPE_B,
            TypeBStrategy()
        )

    def transform(
        self,
        report: AttendanceReport,
        seed: int = 42
    ) -> AttendanceReport:

        strategy = self.registry.get_strategy(report.report_type)

        print(f"הופעלה אסטרטגיה: {type(strategy).__name__}")

        return strategy.transform(report, seed)
