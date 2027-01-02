from pathlib import Path

from gridmind.query import PROCESSED_FILE, QueryEngine


STATE_CENTROIDS = {
    "AC": (-9.02, -70.81), "AL": (-9.57, -36.78),
    "AP": (1.41, -51.77), "AM": (-3.47, -65.10),
    "BA": (-12.97, -41.71), "CE": (-5.20, -39.53),
    "DF": (-15.79, -47.88), "ES": (-19.19, -40.34),
    "GO": (-15.98, -49.86), "MA": (-5.42, -45.44),
    "MT": (-12.64, -55.42), "MS": (-20.51, -54.54),
    "MG": (-18.10, -44.38), "PA": (-3.79, -52.48),
    "PB": (-7.24, -36.78), "PR": (-24.89, -51.55),
    "PE": (-8.28, -37.95), "PI": (-7.72, -42.73),
    "RJ": (-22.25, -42.66), "RN": (-5.81, -36.59),
    "RS": (-30.17, -53.50), "RO": (-10.83, -63.34),
    "RR": (2.05, -61.40), "SC": (-27.33, -50.65),
    "SP": (-22.19, -48.79), "SE": (-10.57, -37.45),
    "TO": (-10.25, -48.25),
}


def get_geographic_analysis(
    source: Path = PROCESSED_FILE,
    *,
    filters: dict | None = None,
) -> dict:
    with QueryEngine(source, filters=filters) as engine:
        states_rows = engine.execute(
            """
            SELECT
                COALESCE(NULLIF(TRIM(uf), ''), 'NAO_INFORMADO') AS uf,
                COUNT(*) AS total_empreendimentos,
                COALESCE(SUM(potencia_instalada_kw), 0) AS potencia_total_kw,
                COUNT(DISTINCT municipio_codigo) AS municipios
            FROM read_parquet(?)
            GROUP BY 1
            ORDER BY potencia_total_kw DESC
            """,
            [engine.source_parameter],
        ).fetchall()

        total_power = sum(float(row[2] or 0) for row in states_rows)
        states = []

        for row in states_rows:
            uf = str(row[0])
            centroid = STATE_CENTROIDS.get(uf)
            power_kw = float(row[2] or 0)

            states.append({
                "uf": uf,
                "total_empreendimentos": int(row[1] or 0),
                "potencia_total_mw": power_kw / 1000,
                "municipios": int(row[3] or 0),
                "participacao_percentual": (
                    100 * power_kw / total_power if total_power else 0
                ),
                "latitude": centroid[0] if centroid else None,
                "longitude": centroid[1] if centroid else None,
            })

        municipality_rows = engine.execute(
            """
            SELECT
                COALESCE(NULLIF(TRIM(uf), ''), 'NAO_INFORMADO') AS uf,
                COALESCE(NULLIF(TRIM(municipio), ''), 'NAO_INFORMADO')
                    AS municipio,
                municipio_codigo,
                COUNT(*) AS total_empreendimentos,
                COALESCE(SUM(potencia_instalada_kw), 0) AS potencia_total_kw
            FROM read_parquet(?)
            GROUP BY 1, 2, 3
            ORDER BY potencia_total_kw DESC
            LIMIT 100
            """,
            [engine.source_parameter],
        ).fetchall()

    municipalities = [
        {
            "uf": row[0],
            "municipio": row[1],
            "municipio_codigo": str(row[2]) if row[2] is not None else None,
            "total_empreendimentos": int(row[3] or 0),
            "potencia_total_mw": float(row[4] or 0) / 1000,
        }
        for row in municipality_rows
    ]

    return {
        "total_estados": len([
            item for item in states if item["latitude"] is not None
        ]),
        "total_municipios_com_mmgd": sum(
            item["municipios"] for item in states
        ),
        "potencia_total_mw": total_power / 1000,
        "estados": states,
        "municipios_top": municipalities,
        "metodologia": {
            "mapa": "Marcadores nos centroides aproximados das UFs.",
            "coordenadas_dos_empreendimentos": False,
            "ranking_municipal": (
                "Agregacao por codigo e nome de municipio presentes "
                "no cadastro ANEEL."
            ),
        },
    }
