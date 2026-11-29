from typing import Dict
from src.transformation.base_strategy import BaseTransformationStrategy

class TransformationRegistry:
    def __init__(self):
        # מילון המאחסן את המפתח (Type) ואת אובייקט האסטרטגיה
        self._strategies: Dict[str, BaseTransformationStrategy] = {}

    def register(self, report_type: str, strategy: BaseTransformationStrategy) -> None:
        """רישום אסטרטגיה חדשה למילון"""
        self._strategies[report_type] = strategy

    def get_strategy(self, report_type: str) -> BaseTransformationStrategy:
        """שליפת האסטרטגיה מתוך המילון לפי מפתח ה-Type"""
        strategy = self._strategies.get(report_type)
        if not strategy:
            raise ValueError(f'לא נמצאה אסטרטגיה רשומה עבור סוג דו"ח: {report_type}')
        return strategy