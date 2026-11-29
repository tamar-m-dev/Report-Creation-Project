
import re

from src.parsing.classifier.base_matcher import BaseReportMatcher
from src.domain.models import ReportType


class TypeBMatcher(BaseReportMatcher):

    @property
    def report_type(self) -> ReportType:
        return ReportType.TYPE_B

    def match_score(self, raw_text: str) -> int:
        score = 0

        normalized_text = re.sub(r"\s+", "", raw_text)
        normalized_text = normalized_text.replace('"', "")
        normalized_text = normalized_text.replace(":", "")

        # סימנים חזקים של דוח TYPE_B
        if "ימיעבודהלחודש" in normalized_text:
            score += 6

        if "שעותחודשיות" in normalized_text:
            score += 5

        if "יוםשעתסהכ" in normalized_text:
            score += 4

        if "כרטיסעובד" in normalized_text:
            score += 6

        # סימנים נוספים שמופיעים בדוחות TYPE_B
        if "מחירלשעת" in normalized_text:
            score += 3

        if "נסיעות" in normalized_text:
            score += 1

        # מבנה של שורות נוכחות: תאריך ושעות
        date_pattern = r"\b\d{1,2}[./]\d{1,2}[./]\d{2,4}\b"
        time_pattern = r"\b\d{1,2}:\d{2}\b"

        date_count = len(re.findall(date_pattern, raw_text))
        time_count = len(re.findall(time_pattern, raw_text))

        if date_count >= 3:
            score += 2

        if time_count >= 4:
            score += 2

        # סימנים של TYPE_A
        if "150%" in normalized_text or "125%" in normalized_text:
            score -= 10

        return max(0, score)
