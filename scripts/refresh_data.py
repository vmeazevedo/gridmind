"""Refresh official datasets independently and export a consolidated quality report."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from time import sleep

import duckdb

from gridmind.ingestion import aneel, sector
from gridmind.ingestion.free_market import ingest_market
from gridmind.quality.release import check_market, check_mmgd, check_series
from gridmind.transformation.aneel import transform_dataset, validate_processed_dataset
from scripts.snapshot_aneel import sha256


GRAIN = {
    "aneel_mmgd": "empreendimento por captura",
    "aneel_siga": "data e UF principal após deduplicação por CEG",
    "ons": "mês e subsistema",
    "epe": "mês e classe, mercado por mês e UF",
    "ccee": "mês e submercado",
}
SOURCES = tuple(GRAIN)


def publish(files):
    """Keep each published path readable and restore earlier replacements on failure."""
    backups = {}
    try:
        for staged, target in files:
            target.parent.mkdir(exist_ok=True, parents=True)
            backup = staged.with_suffix(".previous")
            if target.exists():
                copyfile(target, backup)
            staged.replace(target)
            backups[target] = backup
    except Exception:
        for target, backup in reversed(backups.items()):
            if backup.exists():
                backup.replace(target)
            else:
                target.unlink(missing_ok=True)
        raise


def stage(source, directory, files, processed):
    if source == "aneel_mmgd":
        raw = directory / aneel.RAW_FILE.name
        aneel.download_dataset(force=True, destination=raw)
        output = directory / "processed" / raw.name
        transform_dataset(raw, output)
        validate_processed_dataset(output)
        return [raw], [(output, processed / output.name), (raw, processed.parent / 'raw' / raw.name)]

    inputs = files or sector.download_files(source, directory)
    sector.ingest(source, inputs, destination=directory)
    names = [source]
    if source == "epe":
        ingest_market(inputs, destination=directory)
        names.append("epe_market")
    return inputs, [(directory / f"{name}.parquet", processed / f"{name}.parquet") for name in names]


def audit(source, directory):
    path = directory / f"{source}.parquet"
    if source == "aneel_mmgd":
        return check_mmgd(path)
    result = check_series(source, path)
    if source == "epe":
        market = check_market(directory)
        result["market"] = market
        result["errors"].extend(market["errors"])
    return result


def check_coverage(path, previous):
    if not previous.is_file():
        return
    with duckdb.connect() as db:
        if path.stem in ("aneel_mmgd", "aneel_siga"):
            column = "data_atualizacao" if path.name == "aneel_mmgd.parquet" else "period"
            latest = db.execute(f"""
                SELECT (SELECT max({column}) FROM read_parquet(?)),
                       (SELECT max({column}) FROM read_parquet(?))
            """, [str(path), str(previous)]).fetchone()
            if latest[0] < latest[1]:
                raise ValueError(f"Referência mais antiga em {path.name}")
        else:
            lost = db.execute("""
                SELECT DISTINCT period FROM read_parquet(?)
                EXCEPT SELECT DISTINCT period FROM read_parquet(?) LIMIT 1
            """, [str(previous), str(path)]).fetchone()
            if lost:
                raise ValueError(f"Período perdido em {path.name}: {lost[0]}")


def run(*, audit_only=False, ccee_files=None, root=Path("data")):
    processed = root / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    output = root / "quality"
    output.mkdir(exist_ok=True)
    results = {}
    for source in SOURCES:
        info = {
            "origin": aneel.API_URL if source == "aneel_mmgd" else sector.SOURCES[source].page,
            "unit": "MW" if source == "aneel_mmgd" else sector.SOURCES[source].unit,
            "grain": GRAIN[source],
            "status": "failed",
        }
        results[source] = info
        try:
            with TemporaryDirectory(dir=root) as temp:
                directory = Path(temp)
                if audit_only:
                    candidate = processed
                    manifest = output / f"{source}.json"
                    if manifest.is_file():
                        active = json.loads(manifest.read_text(encoding="utf-8"))
                        for item in active["outputs"]:
                            if sha256(processed / item["file"]) != item["sha256"]:
                                raise ValueError(f"SHA-256 divergente em {item['file']}")
                        for key in ("inputs", "outputs", "ingested_at", "method"):
                            info[key] = active[key]
                else:
                    local = ccee_files if source == "ccee" else None
                    inputs, replacements = stage(source, directory, local, processed)
                    candidate = replacements[0][0].parent
                    info["inputs"] = [{"file": p.name, "sha256": sha256(p)} for p in inputs]
                    info["ingested_at"] = datetime.now(timezone.utc).isoformat()
                    info["method"] = "local" if local else "http"
                info.update(audit(source, candidate))
                if info["errors"]:
                    raise ValueError(", ".join(info["errors"][:3]))
                if not audit_only:
                    for staged, target in replacements:
                        if target.parent == processed:
                            check_coverage(staged, target)
                    # Keep the provenance of the active files even if the next download fails.
                    manifest = directory / f"{source}.json"
                    info["outputs"] = [
                        {"file": target.name, "sha256": sha256(staged)}
                        for staged, target in replacements if target.parent == processed
                    ]
                    content = json.dumps({**info, "status": "published"}, ensure_ascii=False, default=str, indent=2)
                    manifest.write_text(content, encoding="utf-8")
                    publish([*replacements, (manifest, output / manifest.name)])
                info["status"] = "validated" if audit_only else "published"
        except Exception as exc:
            info["error"] = f"{type(exc).__name__}: {exc}"
        print(source, info["status"], info.get("error", info.get("reference")), flush=True)

    report = {"checked_at": datetime.now(timezone.utc).isoformat(), "sources": results}
    name = "audit" if audit_only else "refresh"
    with TemporaryDirectory(dir=output) as temp:
        path = Path(temp) / f"{name}.json"
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
        path.replace(output / path.name)
    return all(item["status"] != "failed" for item in results.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--audit-only", action="store_true")
    mode.add_argument("--daily", action="store_true")
    parser.add_argument("--ccee-files", type=Path, nargs="+")
    args = parser.parse_args()
    if args.audit_only and args.ccee_files:
        parser.error("--ccee-files exige atualização")
    while True:
        ok = run(audit_only=args.audit_only, ccee_files=args.ccee_files)
        if not args.daily:
            raise SystemExit(0 if ok else 1)
        sleep(86400)


if __name__ == "__main__":
    main()
