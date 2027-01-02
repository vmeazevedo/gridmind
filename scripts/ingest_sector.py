"""Refresh one or all public sector indicators."""

import argparse
from pathlib import Path

from gridmind.ingestion.sector import SOURCES, ingest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=["all", *SOURCES], nargs="?", default="all")
    parser.add_argument("--files", nargs="+", type=Path, help="Local official files")
    args = parser.parse_args()
    if args.files and args.source == "all":
        parser.error("--files requires a single source")

    failed = False
    for source in SOURCES if args.source == "all" else [args.source]:
        try:
            count = ingest(source, args.files)
            print(f"{source}: {count} registros")
        except Exception as error:
            print(f"{source}: falha na importação ({error})")
            failed = True
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
