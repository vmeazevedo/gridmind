from pathlib import Path

from gridmind.analytics import aneel
from gridmind.query import PROCESSED_FILE


class AnalyticsService:
    """Application services for ANEEL analytics."""

    def __init__(self, source: Path = PROCESSED_FILE):
        self.source = Path(source)

    def get_national_summary(self) -> dict:
        return aneel.get_national_summary(self.source)

    def get_summary_by_state(self) -> list[dict]:
        return aneel.get_summary_by_state(self.source)

    def get_summary_by_modality(self) -> list[dict]:
        return aneel.get_summary_by_modality(self.source)

    def get_summary_by_state_and_modality(self) -> list[dict]:
        return aneel.get_summary_by_state_and_modality(self.source)

    def get_summary_by_distributor(self) -> list[dict]:
        return aneel.get_summary_by_distributor(self.source)

    def get_summary_by_energy_source(self) -> list[dict]:
        return aneel.get_summary_by_energy_source(self.source)

    def get_summary_by_consumption_class_and_modality(self) -> list[dict]:
        return aneel.get_summary_by_consumption_class_and_modality(
            self.source
        )

    def get_summary_by_consumption_class(self) -> list[dict]:
        return aneel.get_summary_by_consumption_class(self.source)

    def get_summary_by_state_and_consumption_class(self) -> list[dict]:
        return aneel.get_summary_by_state_and_consumption_class(
            self.source
        )

    def get_summary_by_distributor_and_modality(self) -> list[dict]:
        return aneel.get_summary_by_distributor_and_modality(self.source)

    def get_market_concentration_by_distributor(self) -> dict:
        return aneel.get_market_concentration_by_distributor(self.source)

    def get_power_outlier_analysis(
        self,
        min_group_size: int = 30,
        extreme_threshold_kw: float = 4000.0,
    ) -> dict:
        return aneel.get_power_outlier_analysis(
            source=self.source,
            min_group_size=min_group_size,
            extreme_threshold_kw=extreme_threshold_kw,
        )
