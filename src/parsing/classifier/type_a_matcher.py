
import re

from src.parsing.classifier.base_matcher import BaseReportMatcher
from src.domain.models import ReportType


class TypeAMatcher(BaseReportMatcher):

    @property
    def report_type(self) -> ReportType:
        return ReportType.TYPE_A

    def match_score(self, raw_text: str) -> int:
        score = 0

        # נרמול רווחים כדי להתמודד עם שגיאות OCR
        normalized_text = re.sub(r"\s+", "", raw_text)

        # סימנים מובהקים של סוג A – עמודות אחוזים
        if "150%" in normalized_text:
            score += 5

        if "125%" in normalized_text:
            score += 4

        if "100%" in normalized_text:
            score += 2

        # כותרות שמאפיינות דוח מסוג B
        if "כרטיסעובדלחודש" in normalized_text:
            score -= 10

        if 'סה"כימיעבודה' in normalized_text:
            score -= 10

        return max(0, score)
