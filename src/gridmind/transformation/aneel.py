from pathlib import Path

import duckdb


RAW_FILE = Path("data/raw/aneel_mmgd.parquet")
PROCESSED_DIR = Path("data/processed")
PROCESSED_FILE = PROCESSED_DIR / "aneel_mmgd.parquet"


def transform_dataset(
    source: Path = RAW_FILE,
    destination: Path = PROCESSED_FILE,
) -> Path:
    if not source.exists():
        raise FileNotFoundError(source)

    destination.parent.mkdir(parents=True, exist_ok=True)

    connection = duckdb.connect()

    try:
        source_file = str(source.resolve())
        destination_file = str(destination.resolve())

        connection.execute(
            """
            COPY (
                SELECT
                    CAST(DatGeracaoConjuntoDados AS DATE) AS data_atualizacao,
                    AnmPeriodoReferencia AS periodo_referencia,
                    SigAgente AS distribuidora_codigo,
                    NomAgente AS distribuidora_nome,
                    CodClasseConsumo AS classe_consumo_codigo,
                    DscClasseConsumo AS classe_consumo,
                    CodUFibge AS uf_codigo,
                    SigUF AS uf,
                    CodRegiao AS regiao_codigo,
                    NomRegiao AS regiao,
                    CodMunicipioIbge AS municipio_codigo,
                    NomMunicipio AS municipio,
                    SigTipoConsumidor AS tipo_consumidor,
                    CodEmpreendimento AS empreendimento_codigo,
                    DthAtualizaCadastralEmpreend AS data_atualizacao_cadastral,
                    COALESCE(
                        DscModalidadeHabilitado,
                        'NAO_INFORMADO'
                    ) AS modalidade,
                    QtdUCRecebeCredito AS unidades_consumeras_com_credito,
                    COALESCE(
                        SigTipoGeracao,
                        'NAO_INFORMADO'
                    ) AS tipo_geracao,
                    COALESCE(
                        DscFonteGeracao,
                        'NAO_INFORMADO'
                    ) AS fonte_geracao,
                    DscPorte AS porte,
                    MdaPotenciaInstaladaKW AS potencia_instalada_kw,
                    NomSubEstacao AS subestacao,
                    NumCoordESub AS coordenada_leste,
                    NumCoordNSub AS coordenada_norte
                FROM read_parquet(?)
            )
            TO ?
            (FORMAT PARQUET, COMPRESSION ZSTD)
            """,
            [source_file, destination_file],
        )

        return destination

    finally:
        connection.close()


def validate_processed_dataset(
    file_path: Path = PROCESSED_FILE,
) -> dict:
    if not file_path.exists():
        raise FileNotFoundError(file_path)

    connection = duckdb.connect()

    try:
        file = str(file_path.resolve())

        row_count = connection.execute(
            "SELECT COUNT(*) FROM read_parquet(?)",
            [file],
        ).fetchone()[0]

        columns = [
            column[0]
            for column in connection.execute(
                "DESCRIBE SELECT * FROM read_parquet(?)",
                [file],
            ).fetchall()
        ]

        unique_count = connection.execute(
            """
            SELECT COUNT(DISTINCT empreendimento_codigo)
            FROM read_parquet(?)
            """,
            [file],
        ).fetchone()[0]

        sensitive_columns = {
            "numcpfcnpj",
            "numcnpjdistribuidora",
            "nomtitularempreendimento",
        }

        normalized_columns = {column.lower() for column in columns}
        forbidden = sensitive_columns.intersection(normalized_columns)

        if forbidden:
            raise ValueError(
                f"Sensitive columns found: {sorted(forbidden)}"
            )

        if row_count != unique_count:
            raise ValueError("Duplicate empreendimento_codigo found.")

        return {
            "file": str(file_path),
            "row_count": row_count,
            "empreendimentos_unicos": unique_count,
            "column_count": len(columns),
            "columns": columns,
            "sensitive_columns_found": sorted(forbidden),
            "status": "OK",
        }

    finally:
        connection.close()


