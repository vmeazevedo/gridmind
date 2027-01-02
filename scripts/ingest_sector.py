"""Refresh one or all public sector indicators."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from gridmind.ingestion.free_market import ingest_market
from gridmind.ingestion.sector import SOURCES, download_files, ingest


def refresh(source, files):
    count = ingest_market(files) if source == "epe_market" else ingest(source, files)
    print(f"{source}: {count} registros")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sources = [*SOURCES, "epe_market"]
    parser.add_argument("source", choices=["all", *sources], nargs="?", default="all")
    parser.add_argument("--files", nargs="+", type=Path, help="Local official files")
    args = parser.parse_args()
    if args.files and args.source == "all":
        parser.error("--files requires a single source")

    failed = False
    with TemporaryDirectory() as temp:
        workbook = None
        for source in sources if args.source == "all" else [args.source]:
            try:
                files = args.files
                if args.source == "all" and source in ("epe", "epe_market"):
                    # Both EPE datasets must use the same published revision.
                    if workbook is None:
                        workbook = download_files("epe", Path(temp))
                    files = workbook
                refresh(source, files)
            except Exception as error:
                print(f"{source}: falha na importação ({error})")
                failed = True
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
