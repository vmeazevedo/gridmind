"""Read local sector indicators without making upstream calls."""

from dataclasses import asdict

import duckdb
from fastapi import APIRouter, HTTPException, Query

from gridmind.ingestion import sector


router = APIRouter(prefix="/api/v1/sources", tags=["Sources"])


@router.get("")
def sources():
    return [
        {
            "id": key,
            **asdict(source),
            "available": (sector.PROCESSED / f"{key}.parquet").is_file(),
        }
        for key, source in sector.SOURCES.items()
    ]


@router.get("/{source}")
def indicators(source: str, periods: int = Query(12, ge=1, le=120)):
    if source not in sector.SOURCES:
        raise HTTPException(404, "Unknown source")
    path = sector.PROCESSED / f"{source}.parquet"
    if not path.is_file():
        raise HTTPException(404, "Source has not been imported")
    with duckdb.connect() as db:
        db.execute("SET TimeZone = 'UTC'")
        result = db.execute("""
            SELECT period, category, value, provisional, imported_at
            FROM read_parquet(?)
            QUALIFY dense_rank() OVER (ORDER BY period DESC) <= ?
            ORDER BY period DESC, category
        """, [str(path), periods])
        columns = [column[0] for column in result.description]
        items = [dict(zip(columns, row)) for row in result.fetchall()]
    return {"id": source, **asdict(sector.SOURCES[source]), "items": items}
