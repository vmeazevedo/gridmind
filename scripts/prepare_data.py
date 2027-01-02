"""Prepare the MMGD dataset for a new deployment or refresh it explicitly."""

import argparse
import json
import re
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from gridmind.ingestion.aneel import download_dataset
from gridmind.transformation.aneel import (
    PROCESSED_FILE,
    transform_dataset,
    validate_processed_dataset,
)
from scripts.snapshot_aneel import SNAPSHOT_DIR, sha256


def stage_snapshot(snapshot: str, destination: Path) -> None:
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}(-[0-9]{2})?", snapshot):
        raise ValueError("Use AAAA-MM ou AAAA-MM-DD")
    manifest = SNAPSHOT_DIR / f"{snapshot}.json"
    metadata = json.loads(manifest.read_text(encoding="utf-8-sig"))
    shutil.copyfile(SNAPSHOT_DIR / f"{snapshot}.parquet", destination)
    if sha256(destination) != metadata["sha256"]:
        raise ValueError(f"SHA-256 divergente no snapshot {snapshot}")


def prepare(refresh: bool = False, snapshot: str | None = None) -> dict:
    if PROCESSED_FILE.is_file() and not refresh and snapshot is None:
        return validate_processed_dataset(PROCESSED_FILE)

    PROCESSED_FILE.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=PROCESSED_FILE.parent) as temp:
        staged = Path(temp) / PROCESSED_FILE.name
        if snapshot is not None:
            stage_snapshot(snapshot, staged)
        else:
            transform_dataset(download_dataset(force=refresh), staged)
        report = validate_processed_dataset(staged)
        if not report["row_count"]:
            raise ValueError("Empty MMGD dataset")
        staged.replace(PROCESSED_FILE)
        report["file"] = str(PROCESSED_FILE)
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--refresh", action="store_true", help="Download the current ANEEL release")
    source.add_argument("--snapshot", help="Publish a verified local snapshot (YYYY-MM or YYYY-MM-DD)")
    args = parser.parse_args()
    result = prepare(args.refresh, args.snapshot)
    print(f"MMGD | {result['file']} | {result['row_count']:,} registros | {result['status']}")


if __name__ == "__main__":
    main()
