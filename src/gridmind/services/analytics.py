from pathlib import Path

from gridmind.analytics import aneel
from gridmind.query import PROCESSED_FILE


class AnalyticsService:
    """Application services for ANEEL analytics."""

    def __init__(self, source: Path = PROCESSED_FILE):
        self.source = Path(source)

    @staticmethod
    def _has_filters(filters):
        return bool(
            filters
            and any(values for values in filters.values())
        )

    def _delegate(self, function, filters=None):
        if self._has_filters(filters):
            return function(self.source, filters=filters)
        return function(self.source)

    def get_national_summary(self, filters=None):
        return self._delegate(aneel.get_national_summary, filters)

    def get_summary_by_state(self, filters=None):
        return self._delegate(aneel.get_summary_by_state, filters)

    def get_summary_by_modality(self, filters=None):
        return self._delegate(aneel.get_summary_by_modality, filters)

    def get_summary_by_state_and_modality(self, filters=None):
        return self._delegate(
            aneel.get_summary_by_state_and_modality, filters
        )

    def get_summary_by_distributor(self, filters=None):
        return self._delegate(aneel.get_summary_by_distributor, filters)

    def get_summary_by_energy_source(self, filters=None):
        return self._delegate(aneel.get_summary_by_energy_source, filters)

    def get_summary_by_consumption_class_and_modality(
        self, filters=None
    ):
        return self._delegate(
            aneel.get_summary_by_consumption_class_and_modality,
            filters,
        )

    def get_summary_by_consumption_class(self, filters=None):
        return self._delegate(
            aneel.get_summary_by_consumption_class, filters
        )

    def get_summary_by_state_and_consumption_class(self, filters=None):
        return self._delegate(
            aneel.get_summary_by_state_and_consumption_class,
            filters,
        )

    def get_summary_by_distributor_and_modality(self, filters=None):
        return self._delegate(
            aneel.get_summary_by_distributor_and_modality,
            filters,
        )

    def get_market_concentration_by_distributor(self, filters=None):
        return self._delegate(
            aneel.get_market_concentration_by_distributor,
            filters,
        )

    def get_power_outlier_analysis(
        self,
        min_group_size=30,
        extreme_threshold_kw=4000.0,
        filters=None,
    ):
        kwargs = {
            "source": self.source,
            "min_group_size": min_group_size,
            "extreme_threshold_kw": extreme_threshold_kw,
        }

        if self._has_filters(filters):
            kwargs["filters"] = filters

        return aneel.get_power_outlier_analysis(**kwargs)

    def get_market_intelligence(self, filters=None):
        from gridmind.analytics.market import get_market_intelligence

        return self._delegate(get_market_intelligence, filters)

    def get_geographic_analysis(self, filters=None):
        from gridmind.analytics.geography import get_geographic_analysis
        return self._delegate(get_geographic_analysis, filters)

    def get_temporal_analysis(self):
        from gridmind.analytics.temporal import get_temporal_analysis
        return get_temporal_analysis()

    def get_filter_options(self):
        return aneel.get_filter_options(self.source)
