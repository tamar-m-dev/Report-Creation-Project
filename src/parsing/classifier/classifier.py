
from src.domain.models import ReportType
from src.parsing.classifier.base_matcher import BaseReportMatcher
from typing import List, Optional
from pathlib import Path


class ReportClassifier:
    def __init__(self):
        self._matchers: List[BaseReportMatcher] = []

    def register_matcher(self, matcher: BaseReportMatcher):
        """רישום Matcher חדש למערכת הסיווג"""
        self._matchers.append(matcher)

    def classify(self, raw_text: str, file_path: Optional[Path] = None) -> ReportType:
        scores = {}

        for matcher in self._matchers:
            score = matcher.match_score(raw_text)
            scores[matcher.report_type] = score

        highest_score = max(scores.values()) if scores else 0

        if highest_score > 0:
            best_types = [
                report_type
                for report_type, score in scores.items()
                if score == highest_score
            ]

            if len(best_types) > 1:
                raise ValueError(
                    "Ambiguous report type: multiple matchers returned the same score."
                )

            return best_types[0]

        text_upper = raw_text.upper()

        if (
            "TYPE A" in text_upper
            or "TYPE_A" in text_upper
            or "% 100" in raw_text
            or "100 %" in raw_text
        ):
            return ReportType.TYPE_A

        if (
            "TYPE B" in text_upper
            or "TYPE_B" in text_upper
            or 'סה:"כ ימי עבודה' in raw_text
            or "ימי עבודה לחודש" in raw_text
            or "שעות חודשיות" in raw_text
            or "מחיר לשעה" in raw_text
            or "כרטיס עובד" in raw_text
        ):
            return ReportType.TYPE_B

        raise ValueError(
            "Could not determine report type automatically from OCR text."
        )
