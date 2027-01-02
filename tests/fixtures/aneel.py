"""Generate two synthetic MMGD records for the offline Compose smoke test."""

from pathlib import Path

import duckdb


def main():
    destination = Path("data/raw/aneel_mmgd.parquet")
    if destination.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect() as db:
        db.execute("""
            COPY (
                SELECT
                    DATE '2026-01-01' AS DatGeracaoConjuntoDados,
                    '01/2026' AS AnmPeriodoReferencia,
                    'D1' AS SigAgente,
                    'Distribuidora de teste' AS NomAgente,
                    'RE' AS CodClasseConsumo,
                    'Residencial' AS DscClasseConsumo,
                    35 AS CodUFibge, 'SP' AS SigUF,
                    5 AS CodRegiao, 'Sudeste' AS NomRegiao,
                    3550308 AS CodMunicipioIbge, 'Sao Paulo' AS NomMunicipio,
                    'RE' AS SigTipoConsumidor,
                    id AS CodEmpreendimento,
                    DATE '2025-12-12' AS DthAtualizaCadastralEmpreend,
                    'Autoconsumo local' AS DscModalidadeHabilitado,
                    1 AS QtdUCRecebeCredito, 'UFV' AS SigTipoGeracao,
                    'Solar' AS DscFonteGeracao, 'Microgeracao' AS DscPorte,
                    kw AS MdaPotenciaInstaladaKW,
                    NULL::VARCHAR AS NomSubEstacao,
                    NULL::DOUBLE AS NumCoordESub, NULL::DOUBLE AS NumCoordNSub
                FROM (VALUES ('TEST-1', 100.0), ('TEST-2', 300.0)) AS plants(id, kw)
            ) TO ? (FORMAT PARQUET)
        """, [str(destination)])


if __name__ == "__main__":
    main()
