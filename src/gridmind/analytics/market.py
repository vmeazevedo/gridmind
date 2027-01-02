from pathlib import Path

from gridmind.query import PROCESSED_FILE, QueryEngine


def _normalized(column: str) -> str:
    return (
        f"COALESCE(NULLIF(TRIM(CAST({column} AS VARCHAR)), ''), "
        "'NAO_INFORMADO')"
    )


def _share_rows(rows, total_count, total_power):
    result = []

    for position, row in enumerate(rows, start=1):
        code, name, count, power, average = row
        count = int(count or 0)
        power = float(power or 0)
        average = float(average or 0)

        result.append({
            "posicao": position,
            "codigo": code,
            "nome": name,
            "total_empreendimentos": count,
            "potencia_total_mw": power / 1000,
            "potencia_media_kw": average,
            "participacao_potencia_percentual": (
                100.0 * power / total_power if total_power > 0 else 0.0
            ),
            "participacao_empreendimentos_percentual": (
                100.0 * count / total_count if total_count > 0 else 0.0
            ),
        })

    return result


def get_market_intelligence(
    source: Path = PROCESSED_FILE,
    *,
    filters: dict | None = None,
) -> dict:
    """
    Market shares e perfis territoriais calculados sobre o universo filtrado.

    Os indicadores territoriais descrevem amplitude e intensidade observadas
    na base MMGD. Nao representam penetra??o sobre o total de consumidores
    ou municipios brasileiros, pois esses denominadores n?o existem nesta
    fonte cadastral.
    """
    with QueryEngine(source, filters=filters) as engine:
        file = engine.source_parameter

        national = engine.execute(
            """
            SELECT
                COUNT(*) AS total_empreendimentos,
                COALESCE(SUM(potencia_instalada_kw), 0) AS potencia_total_kw
            FROM read_parquet(?)
            """,
            [file],
        ).fetchone()

        total_count = int(national[0] or 0)
        total_power = float(national[1] or 0)

        state_rows = engine.execute(
            f"""
            SELECT
                {_normalized("uf")} AS codigo,
                {_normalized("uf")} AS nome,
                COUNT(*) AS total_empreendimentos,
                COALESCE(SUM(potencia_instalada_kw), 0) AS potencia_total_kw,
                COALESCE(AVG(potencia_instalada_kw), 0) AS potencia_media_kw
            FROM read_parquet(?)
            GROUP BY 1, 2
            ORDER BY potencia_total_kw DESC
            """,
            [file],
        ).fetchall()

        modality_rows = engine.execute(
            f"""
            SELECT
                {_normalized("modalidade")} AS codigo,
                {_normalized("modalidade")} AS nome,
                COUNT(*) AS total_empreendimentos,
                COALESCE(SUM(potencia_instalada_kw), 0) AS potencia_total_kw,
                COALESCE(AVG(potencia_instalada_kw), 0) AS potencia_media_kw
            FROM read_parquet(?)
            GROUP BY 1, 2
            ORDER BY potencia_total_kw DESC
            """,
            [file],
        ).fetchall()

        distributor_rows = engine.execute(
            f"""
            WITH normalized AS (
                SELECT
                    {_normalized("distribuidora_codigo")} AS codigo_original,
                    {_normalized("distribuidora_nome")} AS nome,
                    potencia_instalada_kw
                FROM read_parquet(?)
            ),
            identified AS (
                SELECT
                    CASE
                        WHEN codigo_original <> 'NAO_INFORMADO'
                            THEN codigo_original
                        WHEN nome <> 'NAO_INFORMADO'
                            THEN 'NOME:' || nome
                        ELSE 'NAO_INFORMADO'
                    END AS identity_key,
                    codigo_original,
                    nome,
                    potencia_instalada_kw
                FROM normalized
            )
            SELECT
                COALESCE(MAX(NULLIF(codigo_original, 'NAO_INFORMADO')),
                         'NAO_INFORMADO') AS codigo,
                MAX(nome) AS nome,
                COUNT(*) AS total_empreendimentos,
                COALESCE(SUM(potencia_instalada_kw), 0) AS potencia_total_kw,
                COALESCE(AVG(potencia_instalada_kw), 0) AS potencia_media_kw
            FROM identified
            GROUP BY identity_key
            ORDER BY potencia_total_kw DESC
            """,
            [file],
        ).fetchall()

        profile_rows = engine.execute(
            f"""
            SELECT
                {_normalized("uf")} AS uf,
                COUNT(*) AS total_empreendimentos,
                COALESCE(SUM(potencia_instalada_kw), 0) AS potencia_total_kw,
                COALESCE(AVG(potencia_instalada_kw), 0) AS potencia_media_kw,
                COUNT(DISTINCT municipio_codigo) AS municipios_com_mmgd,
                COUNT(DISTINCT distribuidora_codigo) AS distribuidoras,
                COUNT(DISTINCT modalidade) AS modalidades
            FROM read_parquet(?)
            GROUP BY 1
            ORDER BY potencia_total_kw DESC
            """,
            [file],
        ).fetchall()

        modality_by_state = engine.execute(
            f"""
            SELECT
                {_normalized("uf")} AS uf,
                {_normalized("modalidade")} AS modalidade,
                COALESCE(SUM(potencia_instalada_kw), 0) AS potencia_total_kw
            FROM read_parquet(?)
            GROUP BY 1, 2
            ORDER BY uf, potencia_total_kw DESC
            """,
            [file],
        ).fetchall()

        distributor_by_state = engine.execute(
            f"""
            WITH normalized AS (
                SELECT
                    {_normalized("uf")} AS uf,
                    {_normalized("distribuidora_codigo")} AS codigo,
                    {_normalized("distribuidora_nome")} AS nome,
                    potencia_instalada_kw
                FROM read_parquet(?)
            ),
            identified AS (
                SELECT
                    uf,
                    CASE
                        WHEN codigo <> 'NAO_INFORMADO' THEN codigo
                        WHEN nome <> 'NAO_INFORMADO' THEN 'NOME:' || nome
                        ELSE 'NAO_INFORMADO'
                    END AS identity_key,
                    potencia_instalada_kw
                FROM normalized
            )
            SELECT
                uf,
                identity_key,
                COALESCE(SUM(potencia_instalada_kw), 0) AS potencia_total_kw
            FROM identified
            GROUP BY 1, 2
            ORDER BY uf, potencia_total_kw DESC
            """,
            [file],
        ).fetchall()

    shares = {
        "estados": _share_rows(state_rows, total_count, total_power),
        "modalidades": _share_rows(modality_rows, total_count, total_power),
        "distribuidoras": _share_rows(
            distributor_rows, total_count, total_power
        ),
    }

    modality_leaders = {}
    for uf, modality, power in modality_by_state:
        if uf not in modality_leaders:
            modality_leaders[uf] = {
                "modalidade": modality,
                "potencia_kw": float(power or 0),
            }

    distributor_power = {}
    for uf, identity, power in distributor_by_state:
        distributor_power.setdefault(uf, []).append(float(power or 0))

    profiles = []
    for row in profile_rows:
        (
            uf,
            count,
            power,
            average,
            municipalities,
            distributors,
            modalities,
        ) = row

        count = int(count or 0)
        power = float(power or 0)
        municipalities = int(municipalities or 0)
        state_leader = modality_leaders.get(uf, {})
        leader_power = float(state_leader.get("potencia_kw", 0))
        state_distributor_powers = distributor_power.get(uf, [])
        state_total = sum(state_distributor_powers)

        hhi = (
            sum((100.0 * value / state_total) ** 2
                for value in state_distributor_powers)
            if state_total > 0 else 0.0
        )

        profiles.append({
            "uf": uf,
            "total_empreendimentos": count,
            "potencia_total_mw": power / 1000,
            "potencia_media_kw": float(average or 0),
            "municipios_com_mmgd": municipalities,
            "distribuidoras": int(distributors or 0),
            "modalidades": int(modalities or 0),
            "empreendimentos_por_municipio": (
                count / municipalities if municipalities else 0.0
            ),
            "potencia_mw_por_municipio": (
                power / 1000 / municipalities if municipalities else 0.0
            ),
            "modalidade_lider": state_leader.get("modalidade"),
            "participacao_modalidade_lider_percentual": (
                100.0 * leader_power / power if power > 0 else 0.0
            ),
            "hhi_distribuidoras": hhi,
        })

    return {
        "universo": {
            "total_empreendimentos": total_count,
            "potencia_total_mw": total_power / 1000,
        },
        "market_shares": shares,
        "state_profiles": profiles,
        "interpretacao": {
            "escopo": (
                "Participa??es calculadas sobre o universo resultante dos "
                "filtros globais selecionados."
            ),
            "maturidade": (
                "Os perfis estaduais mostram amplitude territorial, "
                "intensidade media, diversidade de modalidades e "
                "concentracao. N?o s?o uma medida de penetra??o."
            ),
            "crescimento": (
                "N?o calculado: a base atual ? um retrato cadastral e n?o "
                "cont?m uma data confi?vel de entrada em opera??o nem "
                "hist?rico de snapshots."
            ),
        },
    }
