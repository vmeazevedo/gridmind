from pathlib import Path

from gridmind.query import PROCESSED_FILE
from gridmind.quality import aneel


class QualityService:
    """Application services for ANEEL dataset quality assessment."""

    def __init__(self, source: Path = PROCESSED_FILE):
        self.source = Path(source)

    def assess(self) -> dict:
        return aneel.assess_aneel_quality(self.source)

    def export_report(
        self,
        report: dict,
        destination: Path = Path("reports/aneel_quality_report.json"),
    ) -> Path:
        return aneel.export_aneel_quality_report(
            report=report,
            destination=destination,
        )
