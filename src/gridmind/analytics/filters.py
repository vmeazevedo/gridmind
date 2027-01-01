FILTER_COLUMNS = {
    "ufs": "uf",
    "modalidades": "modalidade",
    "classes_consumo": "classe_consumo",
    "distribuidoras": "distribuidora_codigo",
}


def build_filter_clause(
    *,
    ufs: list[str] | None = None,
    modalidades: list[str] | None = None,
    classes_consumo: list[str] | None = None,
    distribuidoras: list[str] | None = None,
) -> tuple[str, list[str]]:
    filters = {
        "ufs": ufs,
        "modalidades": modalidades,
        "classes_consumo": classes_consumo,
        "distribuidoras": distribuidoras,
    }

    conditions = []
    parameters = []

    for filter_name, values in filters.items():
        if not values:
            continue

        column = FILTER_COLUMNS[filter_name]

        normalized = (
            f"COALESCE(NULLIF(TRIM(CAST({column} AS VARCHAR)), ''), "
            "'NAO_INFORMADO')"
        )

        placeholders = ", ".join("?" for _ in values)
        conditions.append(f"{normalized} IN ({placeholders})")
        parameters.extend(values)

    if not conditions:
        return "", []

    return " AND ".join(conditions), parameters
