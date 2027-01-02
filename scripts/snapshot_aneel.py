"""Armazena uma copia mensal integral do Parquet analitico da ANEEL."""

import argparse
import hashlib
import json
import re
import shutil
from datetime import date, datetime, timezone
from pathlib import Path

import duckdb


SOURCE = Path("data/processed/aneel_mmgd.parquet")
SNAPSHOT_DIR = Path("data/snapshots/aneel_mmgd")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def capture(month: str, replace: bool = False) -> Path:
    if not re.fullmatch(r"\d{4}-\d{2}(?:-\d{2})?", month):
        raise ValueError("Identificador deve ser AAAA-MM ou AAAA-MM-DD.")

    try:
        parsed = datetime.strptime(
            month,
            "%Y-%m-%d" if len(month) == 10 else "%Y-%m",
        )
    except ValueError as exc:
        raise ValueError("Data de snapshot invalida.") from exc

    expected = "%Y-%m-%d" if len(month) == 10 else "%Y-%m"
    if parsed.strftime(expected) != month:
        raise ValueError("Identificador de snapshot invalido.")

    if not SOURCE.is_file():
        raise FileNotFoundError(
            f"Dataset processado nao encontrado: {SOURCE}. "
            "Execute primeiro a ingestao e transformacao."
        )

    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    destination = SNAPSHOT_DIR / f"{month}.parquet"
    metadata_path = SNAPSHOT_DIR / f"{month}.json"

    if destination.exists() and not replace:
        raise FileExistsError(
            f"Snapshot {month} ja existe. Use --replace para substituir."
        )

    temporary = SNAPSHOT_DIR / f".{month}.tmp.parquet"
    shutil.copy2(SOURCE, temporary)

    connection = duckdb.connect()
    try:
        result = connection.execute(
            """
            SELECT
                COUNT(*),
                COALESCE(SUM(potencia_instalada_kw), 0),
                COUNT(DISTINCT empreendimento_codigo)
            FROM read_parquet(?)
            """,
            [str(temporary.resolve())],
        ).fetchone()
    finally:
        connection.close()

    if int(result[0]) != int(result[2]):
        temporary.unlink(missing_ok=True)
        raise ValueError(
            "Snapshot invalido: quantidade de linhas difere "
            "da quantidade de empreendimentos unicos."
        )

    file_hash = sha256(temporary)
    temporary.replace(destination)

    metadata = {
        "mes_referencia_captura": month[:7],
        "snapshot_id": month,
        "capturado_em_utc": datetime.now(timezone.utc).isoformat(),
        "arquivo_origem": str(SOURCE),
        "arquivo_snapshot": destination.name,
        "sha256": file_hash,
        "tamanho_bytes": destination.stat().st_size,
        "total_empreendimentos": int(result[0]),
        "potencia_total_mw": float(result[1] or 0) / 1000,
        "tipo": "snapshot_integral_parquet_analitico",
    }

    metadata_temporary = metadata_path.with_suffix(".json.tmp")
    metadata_temporary.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    metadata_temporary.replace(metadata_path)

    print(json.dumps(metadata, ensure_ascii=False, indent=2))
    return destination


def main():
    parser = argparse.ArgumentParser(
        description="Captura mensal integral do dataset analitico GridMind."
    )
    parser.add_argument(
        "--month",
        default=date.today().strftime("%Y-%m"),
        help="Identificador AAAA-MM ou AAAA-MM-DD. Padrao: mes atual.",
    )
    parser.add_argument(
        "--replace",
        action="store_true",
        help="Substitui o snapshot do mes caso ja exista.",
    )
    args = parser.parse_args()
    capture(args.month, args.replace)


if __name__ == "__main__":
    main()
