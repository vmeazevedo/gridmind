from pathlib import Path
import re

import duckdb

from gridmind.analytics.filters import build_filter_clause


PROCESSED_FILE = Path("data/processed/aneel_mmgd.parquet")


class QueryEngine:
    """Manage DuckDB connections for GridMind Parquet queries."""

    def __init__(self, source: Path = PROCESSED_FILE, filters=None):
        self.source = Path(source)
        self.filters = filters or {}
        self._connection = None

    def __enter__(self):
        if self._connection is not None:
            raise RuntimeError("QueryEngine is already open")

        if not self.source.is_file():
            raise FileNotFoundError(self.source)

        self._connection = duckdb.connect()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        if self._connection is not None:
            try:
                self._connection.close()
            finally:
                self._connection = None

        return False

    @property
    def source_parameter(self) -> str:
        """Return the absolute dataset path for SQL parameter binding."""
        return str(self.source.resolve())

    def execute(self, sql: str, parameters=None):
        """Execute SQL with optional parameterized global filters."""
        if self._connection is None:
            raise RuntimeError(
                "QueryEngine must be used inside a with statement"
            )

        parameters = list(parameters or [])

        if self.filters:
            clause, filter_parameters = build_filter_clause(
                **self.filters
            )

            if clause:
                pattern = re.compile(
                    r"\b(FROM|JOIN)\s+read_parquet\(\?\)",
                    flags=re.IGNORECASE,
                )
                matches = list(pattern.finditer(sql))

                source_positions = [
                    sql[:match.start()].count("?")
                    for match in matches
                ]

                if source_positions:
                    if max(source_positions) >= len(parameters):
                        raise RuntimeError(
                            "Par?metros da consulta incompat?veis "
                            "com as fontes Parquet."
                        )

                    for match in reversed(matches):
                        replacement = (
                            f"{match.group(1)} (SELECT * FROM read_parquet(?) "
                            f"WHERE {clause})"
                        )
                        sql = (
                            sql[:match.start()]
                            + replacement
                            + sql[match.end():]
                        )

                    expanded_parameters = []

                    for index, parameter in enumerate(parameters):
                        expanded_parameters.append(parameter)

                        if index in source_positions:
                            expanded_parameters.extend(filter_parameters)

                    parameters = expanded_parameters

        return self._connection.execute(sql, parameters)
