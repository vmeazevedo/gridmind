"""Atualiza a base ANEEL e captura um snapshot diario imutavel."""

import logging
from datetime import date
from pathlib import Path

from gridmind.ingestion.aneel import download_dataset, validate_dataset
from gridmind.transformation.aneel import (
    transform_dataset,
    validate_processed_dataset,
)
from scripts.snapshot_aneel import capture


def main():
    root = Path.cwd()
    log_dir = root / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        filename=log_dir / "snapshot_aneel.log",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    snapshot_id = date.today().isoformat()
    snapshot_path = (
        root / "data" / "snapshots" / "aneel_mmgd"
        / f"{snapshot_id}.parquet"
    )

    if snapshot_path.exists():
        logging.info("Snapshot %s ja existe; execucao ignorada.", snapshot_id)
        print(f"Snapshot {snapshot_id} ja existe. Nenhuma alteracao.")
        return

    try:
        print("Baixando dataset atualizado da ANEEL...")
        raw = download_dataset(force=True)
        raw_report = validate_dataset(raw)

        print("Transformando dataset...")
        processed = transform_dataset()
        processed_report = validate_processed_dataset(processed)

        print("Validando e capturando snapshot...")
        destination = capture(snapshot_id)

        logging.info(
            "Snapshot concluido: %s | raw=%s | processed=%s",
            destination,
            raw_report.get("row_count"),
            processed_report.get("row_count"),
        )
        print(f"Snapshot criado: {destination}")
        print(f"Registros: {processed_report['row_count']:,}")

    except Exception:
        logging.exception("Falha na atualizacao/captura ANEEL.")
        raise


if __name__ == "__main__":
    main()
