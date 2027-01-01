from pathlib import Path

import duckdb


PROCESSED_FILE = Path("data/processed/aneel_mmgd.parquet")


class QueryEngine:
    """Manage DuckDB connections for GridMind Parquet queries."""

    def __init__(self, source: Path = PROCESSED_FILE):
        self.source = Path(source)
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
        """Execute SQL using the managed DuckDB connection."""
        if self._connection is None:
            raise RuntimeError(
                "QueryEngine must be used inside a with statement"
            )

        return self._connection.execute(sql, parameters or [])
