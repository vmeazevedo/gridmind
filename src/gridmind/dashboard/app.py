from __future__ import annotations

import os
import secrets
import time
from typing import Any, Callable

import pandas as pd
import plotly.graph_objects as go
from fastapi import HTTPException
from nicegui import app, ui

from gridmind.dashboard.client import GridMindAPIClient, GridMindAPIError


API_URL = os.getenv("GRIDMIND_API_URL", "http://127.0.0.1:8000").rstrip("/")
HOST = os.getenv("GRIDMIND_DASHBOARD_HOST", "127.0.0.1")
PORT = int(os.getenv("GRIDMIND_DASHBOARD_PORT", "8501"))
CACHE_TTL = 300
JOB_COMMAND = os.getenv("GRIDMIND_JOB_COMMAND", "python -m")

BG = "#090d0b"
SURFACE = "#111915"
SURFACE_ALT = "#17211b"
BORDER = "#26352c"
TEXT = "#edf4ef"
MUTED = "#8d9c91"
GREEN = "#a6e36f"
CYAN = "#66c7bd"
AMBER = "#e5b567"
RED = "#e47d78"
PALETTE = [GREEN, CYAN, AMBER, "#9b91db", "#e28eae", "#79a9dc", "#b5c58a"]

PAGES = {
    "Visão geral": ("01", "Panorama executivo", "Escala, distribuição regional e estrutura do mercado de geração distribuída."),
    "Mercado": ("02", "Inteligência de mercado", "Participação, concentração e posicionamento competitivo das distribuidoras."),
    "Geração": ("03", "Perfil da geração", "Modalidades, fontes de energia e distribuição regional da potência instalada."),
    "Consumo": ("04", "Perfil de consumo", "Classes de consumo e suas relações com modalidades e distribuição territorial."),
    "Geografia": ("05", "Inteligência geográfica", "Distribuição territorial da geração distribuída no Brasil."),
    "Evolução temporal": ("06", "Evolução do mercado", "Comparação entre snapshots mensais efetivamente armazenados."),
    "Anomalias": ("07", "Diagnóstico estatístico", "Identificação de valores extremos por modalidade e porte."),
    "Qualidade": ("08", "Governança de dados", "Avaliação das séries da EPE e da base integral de MMGD da ANEEL."),
    "Fontes públicas": ("09", "Indicadores do setor", "Cada fonte usa seu próprio período e recorte. Os filtros de MMGD não se aplicam aqui."),
    "Mercado livre": ("10", "Abertura do mercado de energia", "EPE · Consumo e consumidores por ambiente de contratação. Use os filtros desta página."),
}

api = GridMindAPIClient(API_URL)
_cache: dict[str, tuple[float, Any]] = {}


def cached(key: str, loader: Callable[[], Any]) -> Any:
    now = time.monotonic()
    item = _cache.get(key)
    if item and now - item[0] < CACHE_TTL:
        return item[1]
    value = loader()
    _cache[key] = (now, value)
    return value


def as_frame(value: Any) -> pd.DataFrame:
    if isinstance(value, pd.DataFrame):
        return value.copy()
    if value is None:
        return pd.DataFrame()
    if isinstance(value, dict):
        if isinstance(value.get("items"), list):
            value = value["items"]
        elif isinstance(value.get("data"), list):
            value = value["data"]
        else:
            return pd.DataFrame([value])
    try:
        return pd.DataFrame(value)
    except (TypeError, ValueError):
        return pd.DataFrame()


def fmt(value: Any, digits: int = 0) -> str:
    try:
        if value is None or pd.isna(value):
            return "—"
        return f"{float(value):,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except (TypeError, ValueError):
        return str(value)


def options_list(raw: Any) -> list[str]:
    if not isinstance(raw, list):
        return []
    result = []
    for item in raw:
        if isinstance(item, dict):
            value = item.get("value", item.get("codigo", item.get("nome", item.get("label"))))
            label = item.get("label", item.get("nome", value))
            if value is not None:
                result.append(str(value))
        elif item is not None:
            result.append(str(item))
    return sorted(set(result))


def params(filters: dict[str, list[str]]) -> dict[str, list[str]]:
    return {key: value for key, value in filters.items() if value}


def decimal_places(series: pd.Series) -> int:
    # A missing first delta makes pandas promote this count to float.
    if series.name == "variacao_empreendimentos":
        return 0
    return 2 if pd.api.types.is_float_dtype(series) else 0


def chart_frame(data: Any, label: str | None = None, value: str | None = None,
                title: str = "", height: int = 390, color: str = GREEN) -> None:
    df = as_frame(data)
    if df.empty:
        ui.label("Sem dados para os filtros selecionados.").classes("gm-muted")
        return
    numeric = df.select_dtypes(include="number").columns.tolist()
    if not numeric:
        for col in df.columns:
            converted = pd.to_numeric(df[col], errors="coerce")
            if converted.notna().sum() > 0:
                df[col] = converted
                numeric.append(col)
    if label not in df.columns if label else True:
        candidates = [c for c in df.columns if c not in numeric]
        label = candidates[0] if candidates else None
    if value not in numeric if value else True:
        value = numeric[0] if numeric else None
    if not label or not value:
        ui.label("Não há dimensões numéricas suficientes para gerar o gráfico.").classes("gm-muted")
        return
    view = df[[label, value]].copy().dropna()
    view[value] = pd.to_numeric(view[value], errors="coerce")
    view = view.dropna().sort_values(value, ascending=True).tail(25)
    number_format = f",.{decimal_places(view[value])}f"
    fig = go.Figure(go.Bar(
        x=view[value], y=view[label].astype(str), orientation="h",
        marker={"color": view[value], "colorscale": [[0, "#344b39"], [1, color]], "line": {"width": 0}},
        hovertemplate="<b>%{y}</b><br>%{x:" + number_format + "}<extra></extra>",
    ))
    fig.update_layout(
        title={"text": title, "x": 0.02, "font": {"size": 14, "color": TEXT}},
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", height=height,
        margin={"l": 12, "r": 24, "t": 48, "b": 24},
        font={"family": "Manrope, sans-serif", "color": TEXT, "size": 11},
        separators=",.",
        xaxis={"showgrid": True, "gridcolor": BORDER, "zeroline": False, "tickformat": number_format},
        yaxis={"showgrid": False, "automargin": True},
    )
    ui.plotly(fig).classes("w-full")


def table(data: Any, limit: int = 100, *, pagination: int | None = None) -> None:
    df = as_frame(data)
    if df.empty:
        ui.label("Nenhum registro encontrado.").classes("gm-muted")
        return
    df = df.head(limit)
    columns = []
    for name, series in df.items():
        label = str(name).replace("_", " ").title() if str(name).islower() else str(name)
        column = {"name": str(name), "label": label,
                  "field": str(name), "sortable": True, "align": "left"}
        if pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(series):
            # Format only the rendered cell so sorting uses the original number.
            digits = decimal_places(series)
            if name in {"Consumidores", "Consumidores livres", "Consumidores cativos", "Saldo mensal", "Saldo anual"}:
                # Preserve the fractional counts flagged by EPE quality checks.
                digits = "Number.isInteger(value) ? 0 : 2"
            column[":format"] = (
                "value => value == null ? '—' : value.toLocaleString('pt-BR', "
                f"{{minimumFractionDigits: {digits}, maximumFractionDigits: {digits}}})"
            )
        columns.append(column)
    rows = df.astype(object).where(df.notna(), None).to_dict(orient="records")
    for index, row in enumerate(rows):
        row["_row_id"] = index
    ui.table(columns=columns, rows=rows, row_key="_row_id", pagination=pagination).classes("w-full gm-table")


def panel(title: str, subtitle: str | None = None):
    card = ui.card().classes("gm-panel w-full")
    with card:
        ui.label(title).classes("gm-panel-title")
        if subtitle:
            ui.label(subtitle).classes("gm-muted text-xs")
    return card


def metric_grid(items: list[tuple[str, Any, str | None]]) -> None:
    with ui.grid(columns=4).classes("w-full gap-3"):
        for label, value, hint in items:
            with ui.card().classes("gm-metric"):
                ui.label(label.upper()).classes("gm-metric-label")
                ui.label(str(value)).classes("gm-metric-value")
                if hint:
                    ui.label(hint).classes("gm-muted text-xs")


def load_common(filters: dict[str, list[str]]) -> dict[str, Any]:
    f = params(filters)
    return cached("common:" + repr(f), lambda: {
        "national": api.national_summary(f),
        "states": api.states(f),
        "modalities": api.modalities(f),
        "sources": api.energy_sources(f),
        "distributors": api.distributors(f),
        "concentration": api.market_concentration(f),
        "market_intelligence": api.market_intelligence(f),
    })


def load_cross(filters: dict[str, list[str]]) -> dict[str, Any]:
    f = params(filters)
    return cached("cross:" + repr(f), lambda: {
        "states_modalities": api.get("/api/v1/analytics/states/modalities", f),
        "distributors_modalities": api.get("/api/v1/analytics/distributors/modalities", f),
    })


def render_overview(data: dict[str, Any]) -> None:
    n, c = data["national"], data["concentration"]
    metric_grid([
        ("Empreendimentos", fmt(n.get("total_empreendimentos")), None),
        ("Potência instalada", f'{fmt(n.get("potencia_total_mw"), 2)} MW', None),
        ("Potência média", f'{fmt(n.get("potencia_media_kw"), 2)} kW', None),
        ("Municípios", fmt(n.get("municipios")), None),
        ("Estados", fmt(n.get("estados")), None),
        ("Distribuidoras", fmt(n.get("distribuidoras")), None),
        ("CR4", f'{fmt(c.get("cr4_percentual"), 2)}%', "Participação das quatro maiores"),
        ("HHI", fmt(c.get("hhi"), 2), "Índice de concentração"),
    ])
    with ui.grid(columns=2).classes("w-full gap-4"):
        with panel("Potência instalada por estado", "Ranking nacional · MW"):
            chart_frame(data["states"], "uf", "potencia_total_mw", height=620)
        with panel("Composição por modalidade"):
            chart_frame(data["modalities"], "modalidade", "potencia_total_mw")
        with panel("Fontes de geração"):
            chart_frame(data["sources"], "fonte_geracao", "potencia_total_mw", color=CYAN)
        with panel("Panorama estadual"):
            table(data["states"], 27)


def render_market(data: dict[str, Any], cross: dict[str, Any]) -> None:
    c = data["concentration"]
    intelligence = data.get("market_intelligence", {})
    shares = intelligence.get("market_shares", {})
    metric_grid([
        ("Distribuidoras", fmt(c.get("total_distribuidoras")), None),
        ("CR4", f'{fmt(c.get("cr4_percentual"), 2)}%', None),
        ("CR10", f'{fmt(c.get("cr10_percentual"), 2)}%', None),
        ("HHI", fmt(c.get("hhi"), 2), None),
    ])
    with ui.grid(columns=2).classes("w-full gap-4"):
        with panel("Market share · Estados"):
            chart_frame(shares.get("estados", []), "nome", "participacao_potencia_percentual")
        with panel("Market share · Modalidades"):
            chart_frame(shares.get("modalidades", []), "nome", "participacao_potencia_percentual", color=CYAN)
        with panel("Market share · Distribuidoras"):
            chart_frame(shares.get("distribuidoras", []), "nome", "participacao_potencia_percentual", height=560, color=AMBER)
        with panel("Ranking de distribuidoras · MW"):
            chart_frame(data["distributors"], "distribuidora_nome", "potencia_total_mw", height=560)
    profiles = intelligence.get("state_profiles", [])
    with panel("Perfis estaduais"):
        table(profiles)
    with panel("Distribuidoras × modalidades"):
        chart_frame(cross.get("distributors_modalities", []), "distribuidora_nome", "potencia_total_mw", height=520)
    with panel("Ranking de concentração"):
        table(c.get("ranking", []))


def render_generation(data: dict[str, Any], cross: dict[str, Any]) -> None:
    n = data["national"]
    metric_grid([
        ("Potência instalada", f'{fmt(n.get("potencia_total_mw"), 2)} MW', None),
        ("Modalidades", str(len(as_frame(data["modalities"]))), None),
        ("Fontes de geração", str(len(as_frame(data["sources"]))), None),
        ("Estados", fmt(n.get("estados")), None),
    ])
    with ui.grid(columns=2).classes("w-full gap-4"):
        with panel("Potência por modalidade"):
            chart_frame(data["modalities"], "modalidade", "potencia_total_mw")
        with panel("Potência por fonte"):
            chart_frame(data["sources"], "fonte_geracao", "potencia_total_mw", color=CYAN)
        with panel("Estados × modalidades"):
            chart_frame(cross.get("states_modalities", []), "uf", "potencia_total_mw", height=560)
        with panel("Detalhamento por modalidade"):
            table(data["modalities"])
    with panel("Detalhamento por fonte de geração"):
        table(data["sources"])


def render_consumption(filters: dict[str, list[str]]) -> None:
    f = params(filters)
    payload = cached("consumption:" + repr(f), lambda: {
        "classes": api.get("/api/v1/analytics/consumption-classes", f),
        "states": api.get("/api/v1/analytics/states/consumption-classes", f),
        "modalities": api.get("/api/v1/analytics/consumption-classes/modalities", f),
    })
    classes = as_frame(payload["classes"])
    if not classes.empty:
        metric_grid([
            ("Classes identificadas", str(len(classes)), None),
            ("Empreendimentos", fmt(classes.get("total_empreendimentos", pd.Series(dtype=float)).sum()), None),
            ("Potência instalada", f'{fmt(classes.get("potencia_total_mw", pd.Series(dtype=float)).sum(), 2)} MW', None),
            ("Maior classe", str(classes.iloc[0].get("classe_consumo", "—")), None),
        ])
    with ui.grid(columns=2).classes("w-full gap-4"):
        with panel("Potência por classe de consumo"):
            chart_frame(payload["classes"], "classe_consumo", "potencia_total_mw")
        with panel("Classes por estado"):
            chart_frame(payload["states"], "uf", "potencia_total_mw", height=520)
        with panel("Classe de consumo × modalidade"):
            chart_frame(payload["modalities"], "classe_consumo", "potencia_total_mw", height=520, color=CYAN)
        with panel("Tabela de classes"):
            table(payload["classes"])


def render_geography(filters: dict[str, list[str]]) -> None:
    f = params(filters)
    report = cached("geography:" + repr(f), lambda: api.get("/api/v1/analytics/geography", f))
    states = as_frame(report.get("estados", []))
    municipalities = report.get("municipios_top", [])
    metric_grid([
        ("Estados", fmt(report.get("total_estados")), None),
        ("Municípios com MMGD", fmt(report.get("total_municipios_com_mmgd")), None),
        ("Potência instalada", f"{fmt(report.get('potencia_total_mw'), 2)} MW", None),
        ("Municípios no ranking", str(len(as_frame(municipalities))), None),
    ])
    geo = states.dropna(subset=["latitude", "longitude"]) if not states.empty and {"latitude", "longitude"}.issubset(states.columns) else pd.DataFrame()
    if not geo.empty:
        fig = go.Figure(go.Scattergeo(
            lat=geo["latitude"], lon=geo["longitude"], text=geo.get("uf"),
            mode="markers+text", textposition="top center",
            marker={"size": 10, "color": geo.get("potencia_total_mw"), "colorscale": [[0, "#344b39"], [1, GREEN]],
                    "showscale": True, "colorbar": {"tickformat": ",.2f"}},
            hovertemplate="<b>%{text}</b><extra></extra>",
        ))
        fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                          separators=",.", height=560, geo={"scope": "south america", "showland": True, "landcolor": SURFACE_ALT,
                          "showocean": True, "oceancolor": BG, "showcountries": True, "countrycolor": BORDER})
        with panel("Mapa de intensidade estadual", "Centroides aproximados; não representam a localização dos empreendimentos"):
            ui.plotly(fig).classes("w-full")
    with ui.grid(columns=2).classes("w-full gap-4"):
        with panel("Ranking estadual · MW"):
            chart_frame(states, "uf", "potencia_total_mw", height=620)
        with panel("Participação estadual"):
            chart_frame(states, "uf", "participacao_percentual", height=620, color=CYAN)
    with panel("Municípios com maior potência instalada"):
        table(municipalities, 100)
    with panel("Metodologia e limitações"):
        ui.json_editor({"content": report.get("metodologia", {})}, on_change=lambda _: None).classes("w-full")


def render_temporal() -> None:
    report = cached("temporal", lambda: api.get("/api/v1/analytics/temporal"))
    series = as_frame(report.get("serie", []))
    if series.empty:
        ui.label("Ainda não existem snapshots históricos. A série começa na primeira captura efetivamente armazenada.").classes("gm-muted")
        ui.code(f"{JOB_COMMAND} scripts.snapshot_aneel")
        return
    with panel("Evolução histórica", "Estoque observado nos snapshots mensais armazenados"):
        chart_frame(series, "mes", "potencia_total_mw", height=520)
        table(series)


def render_outliers(filters: dict[str, list[str]], min_group: int, threshold: float) -> None:
    f = params(filters)
    f.update({"min_group_size": min_group, "extreme_threshold_kw": threshold})
    report = cached("outliers:" + repr(f), lambda: api.get("/api/v1/analytics/power-outliers", f))
    metric_grid([
        ("Registros analisados", fmt(report.get("total_registros")), None),
        ("Registros válidos", fmt(report.get("registros_validos")), None),
        ("Registros inválidos", fmt(report.get("registros_invalidos")), None),
        ("Potências extremas", fmt(report.get("total_potencias_extremas")), None),
    ])
    groups = as_frame(report.get("grupos", []))
    with panel("Outliers por modalidade e porte"):
        chart_frame(groups, "modalidade", "total_outliers", height=480, color=AMBER)
    with panel("Resultado por grupo"):
        table(groups)
    ui.label("Outlier estatístico não representa, isoladamente, irregularidade regulatória ou erro cadastral.").classes("gm-muted")
    ui.label(f"Método: {report.get('metodo', 'N/D')} · Grupo mínimo: {report.get('min_group_size', min_group)}").classes("gm-muted text-xs")


def render_quality(report: dict[str, Any]) -> None:
    summary, metadata = report.get("summary", {}), report.get("metadata", {})
    status = str(summary.get("status", "unknown")).upper()
    metric_grid([
        ("Registros", fmt(metadata.get("total_records")), None),
        ("Regras avaliadas", fmt(summary.get("total_checks")), None),
        ("Regras com erro", fmt(summary.get("error_rules")), None),
        ("Regras com alerta", fmt(summary.get("warning_rules")), None),
    ])
    color = GREEN if status == "PASSED" else AMBER if status == "WARNING" else RED
    ui.label(f"STATUS DA BASE · {status}").style(f"color:{color};font-weight:800;letter-spacing:.12em")
    checks = as_frame(report.get("checks", []))
    with panel("Resultado das regras de validação"):
        chart_frame(checks, "rule_id", "observed", height=520, color=RED)
        table(checks)
    coverage = report.get("coverage", {})
    if coverage:
        rows = [{"campo": name, **values} for name, values in coverage.items()]
        with panel("Cobertura dos campos"):
            table(rows)
    with panel("Metadados e proveniência"):
        ui.json_editor({"content": {"metadata": metadata, "provenance": report.get("provenance", {})}},
                       on_change=lambda _: None).classes("w-full")
    ui.label(f"Processado em: {report.get('processed_at', 'N/D')}").classes("gm-muted text-xs")


def render_sources() -> None:
    for source in api.sources():
        key = source["id"]
        with panel(source["title"], f'{source["dimension"]} · {source["unit"]}'):
            ui.link("Consultar publicação oficial", source["page"], new_tab=True).classes("text-xs")
            if not source["available"]:
                ui.label("Aguardando importação").classes("gm-muted")
                ui.code(f"{JOB_COMMAND} scripts.ingest_sector {key}")
                continue
            frame = as_frame(api.indicators(key))
            ui.label(f'Importado em {frame.iloc[0]["imported_at"]}').classes("gm-muted text-xs")
            if key == "aneel_siga":
                ui.label(f'Data da base · {frame.iloc[0]["period"]}')
                chart_frame(frame, "category", "value", "25 maiores potências por UF (kW)", height=620)
            else:
                figure = go.Figure()
                for category, group in frame.sort_values("period").groupby("category"):
                    figure.add_scatter(x=group["period"], y=group["value"], name=category,
                                       mode="lines+markers", connectgaps=False,
                                       hovertemplate="%{x}<br>%{y:,.2f}<extra>%{fullData.name}</extra>")
                figure.update_layout(template="plotly_dark", paper_bgcolor=BG, plot_bgcolor=BG,
                                     separators=",.", yaxis_tickformat=",.2f",
                                     yaxis_title=source["unit"], height=380, colorway=PALETTE)
                ui.plotly(figure).classes("w-full")
            if frame["provisional"].any():
                ui.label("* Dados preliminares da EPE").classes("gm-muted text-xs")
            with ui.expansion("Ver valores").classes("w-full"):
                rows = frame[["period", "category", "value"]].copy()
                rows["period"] = rows["period"] + frame["provisional"].map({True: "*", False: ""})
                rows.columns = ["Referência", source["dimension"], source["unit"]]
                table(rows, pagination=12)


def render_free_market(selection: dict, refresh: Callable) -> None:
    try:
        report = api.free_market(**selection)
    except GridMindAPIError as exc:
        ui.label(str(exc)).classes("gm-muted")
        ui.label("Para importar a série da EPE, execute na raiz do projeto e atualize o painel.")
        ui.code(f"{JOB_COMMAND} scripts.ingest_sector epe_market")
        return

    def select(key, value):
        selection[key] = value
        refresh()

    current = report["series"][0]
    states = report["states"]
    areas = {"BR": "Brasil", **{uf: uf for uf in sorted(row["uf"] for row in states)}}
    periods = {p: f"{p[5:]}/{p[:4]}" for p in report["periods"]}
    period = current["period"][:7]
    with ui.row().classes("items-center w-full gap-4"):
        ui.select(areas, label="Território", value=selection["uf"],
                  on_change=lambda e: select("uf", e.value)).classes("w-36")
        ui.select(periods, label="Referência", value=period,
                  on_change=lambda e: select("period", e.value)).classes("w-44")
        ui.select([12, 24, 36, 60, 120], label="Meses", value=selection["months"],
                  on_change=lambda e: select("months", e.value)).classes("w-28")
        ui.link("EPE · Planilha oficial", report["source"], new_tab=True).classes("text-sm")
        if current["provisional"]:
            ui.badge("Referência preliminar", color="orange").props("outline")

    def measure(key, unit):
        value = current[key]
        return f"{fmt(value, 2)} {unit}" if value is not None else "—"

    def count(key):
        value = current[key]
        return fmt(value, 2 if value and value % 1 else 0)

    metric_grid([
        ("Consumo livre", measure("consumo_livre_mwh", "MWh"), areas[selection["uf"]]),
        ("Participação no consumo", measure("participacao_livre_pct", "%"), "Livre / total da rede"),
        ("Consumidores livres", count("consumidores_livres"), "Estoque no mês"),
        ("Saldo mensal de livres", count("saldo_livres_mes"), "Variação líquida do estoque"),
        ("Variação do consumo livre", measure("variacao_consumo_livre_ano_pct", "%"), "Frente ao mesmo mês do ano anterior"),
        ("Variação da participação", measure("variacao_participacao_ano_pp", "p.p."), "Em 12 meses"),
        ("Saldo anual de livres", count("saldo_livres_ano"), "Em 12 meses"),
        ("Consumo médio livre", measure("mwh_por_consumidor_livre", "MWh"), "Por consumidor no mês"),
    ])
    ui.label("O saldo inclui entradas e saídas. A EPE informa o estoque de consumidores, sem identificar cada migração.").classes("gm-muted text-xs")
    with ui.expansion("Comparar mercado livre e cativo", icon="compare_arrows").classes("w-full"):
        table([
            {"Ambiente": name, "Consumo (MWh)": current[f"consumo_{segment}_mwh"],
             "Consumidores": current[f"consumidores_{segment}s"],
             "MWh por consumidor": current[f"mwh_por_consumidor_{segment}"]}
            for name, segment in [("Livre", "livre"), ("Cativo", "cativo")]
        ])
        ui.label(f'Participação dos livres no total de consumidores · {measure("participacao_consumidores_livres_pct", "%")}')
    if any(current[key] is None for key in ("consumo_livre_mwh", "consumidores_livres")):
        ui.label("A EPE não publicou todos os valores para este recorte.").style(f"color:{AMBER}")

    series = as_frame(report["series"]).sort_values("period")
    timeline = series.set_index(pd.to_datetime(series["period"])).asfreq("MS")
    with ui.grid(columns=2).classes("w-full gap-4"):
        for title, field, unit in [
            ("Participação do mercado livre no consumo", "participacao_livre_pct", "%"),
            ("Consumidores livres", "consumidores_livres", "Consumidores"),
        ]:
            with panel(title, areas[selection["uf"]]):
                figure = go.Figure(go.Scatter(
                    x=timeline.index, y=timeline[field], mode="lines+markers",
                    line={"color": GREEN}, connectgaps=False,
                    hovertemplate="%{x|%m/%Y}<br>%{y:,.2f}<extra></extra>",
                ))
                figure.update_layout(template="plotly_dark", paper_bgcolor=BG, plot_bgcolor=BG,
                                     separators=",.", yaxis_tickformat=",.2f" if unit == "%" else ",.0f",
                                     yaxis_title=unit, height=330, margin={"l": 10, "r": 15, "t": 20, "b": 30})
                ui.plotly(figure).classes("w-full")
    with panel("Comparativo das 27 UFs", f"Participação do mercado livre · {periods[period]}"):
        ranking = as_frame(states)
        regions = ["Todas", *sorted(ranking["regiao"].unique())]

        @ui.refreshable
        def show_states(region):
            view = ranking if region == "Todas" else ranking[ranking["regiao"] == region]
            labels = {
                "uf": "UF", "regiao": "Região", "participacao_livre_pct": "Livre (%)",
                "variacao_participacao_ano_pp": "Δ anual (p.p.)", "consumo_livre_mwh": "Livre (MWh)",
                "consumidores_livres": "Consumidores livres", "saldo_livres_mes": "Saldo mensal",
            }
            table(view[list(labels)].rename(columns=labels), pagination=10)

        ui.select(regions, label="Região", value="Todas",
                  on_change=lambda e: show_states.refresh(e.value)).classes("w-48")
        show_states("Todas")
    with ui.expansion("Série mensal · mercados livre e cativo").classes("w-full"):
        labels = {
            "period": "Referência", "provisional": "Preliminar",
            "consumo_livre_mwh": "Livre (MWh)", "consumo_cativo_mwh": "Cativo (MWh)",
            "consumo_total_mwh": "Total (MWh)", "participacao_livre_pct": "Livre (%)",
            "consumidores_livres": "Consumidores livres", "consumidores_cativos": "Consumidores cativos",
            "participacao_consumidores_livres_pct": "Consumidores livres (%)",
            "saldo_livres_mes": "Saldo mensal", "saldo_livres_ano": "Saldo anual",
            "variacao_participacao_ano_pp": "Δ anual (p.p.)",
            "variacao_consumo_livre_ano_pct": "Variação anual do consumo livre (%)",
            "mwh_por_consumidor_livre": "MWh por consumidor livre",
            "mwh_por_consumidor_cativo": "MWh por consumidor cativo",
        }
        monthly = series[list(labels)].rename(columns=labels)
        monthly["Preliminar"] = monthly["Preliminar"].map({True: "Sim", False: "Não"})
        table(monthly.iloc[::-1], limit=120, pagination=12)


def render_market_quality() -> None:
    with panel("Qualidade · Mercado livre e cativo", "EPE · Série completa do Brasil e das UFs"):
        try:
            report = api.market_quality()
        except GridMindAPIError as exc:
            ui.label(str(exc)).classes("gm-muted")
            ui.code(f"{JOB_COMMAND} scripts.ingest_sector epe_market")
            return
        ui.label(f'{fmt(report["records"])} registros · {report["periods"]} meses')
        table([{"Regra": item["description"], "Ocorrências": item["observed"],
                "Exemplos": ", ".join(item["examples"])} for item in report["checks"]])
        ui.label("Campos vazios permanecem ausentes. As contagens fracionárias seguem a publicação da EPE.").classes("gm-muted text-xs")


def build_dashboard() -> None:
    try:
        health = api.health()
        if health.get("status") != "ok":
            raise GridMindAPIError(f"API respondeu com status inesperado: {health}")
    except GridMindAPIError as exc:
        with ui.column().classes("absolute-center items-center"):
            ui.label("GRIDMIND").classes("gm-brand")
            ui.label("API indisponível").classes("text-3xl font-bold")
            ui.label(str(exc)).classes("gm-muted")
            ui.button("Tentar novamente", on_click=lambda: ui.navigate.reload()).props("outline")
        return

    try:
        filter_options = cached("filter-options", api.filter_options)
        initial_page = "Visão geral"
    except GridMindAPIError:
        filter_options = {}
        initial_page = "Fontes públicas"

    state = {"page": initial_page, "filters": {"ufs": [], "modalidades": [], "classes_consumo": [], "distribuidoras": []},
             "min_group": 30, "threshold": 4000.0}

    market_selection = {"uf": "BR", "period": None, "months": 24}
    filter_controls = {}

    ui.add_head_html("""
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap" rel="stylesheet">
    <style>
    :root{color-scheme:dark;--gm-bg:#090d0b;--gm-surface:#111915;--gm-alt:#17211b;--gm-border:#26352c;--gm-text:#edf4ef;--gm-muted:#8d9c91;--gm-green:#a6e36f}
    body,.q-page{background:var(--gm-bg)!important;color:var(--gm-text)!important;font-family:Manrope,sans-serif}
    .q-header,.q-drawer{background:#0d130f!important;border-color:var(--gm-border)!important}
    .gm-brand{font:500 13px 'DM Mono',monospace;color:var(--gm-green);letter-spacing:.2em}
    .gm-muted{color:var(--gm-muted)!important}
    .gm-panel{background:linear-gradient(145deg,#131c16,#101712)!important;border:1px solid var(--gm-border);border-radius:15px;box-shadow:0 8px 28px #0002}
    .gm-panel-title{font-size:15px;font-weight:800;letter-spacing:-.025em;color:var(--gm-text)}
    .gm-metric{background:linear-gradient(145deg,#151f19,#101712)!important;border:1px solid var(--gm-border);border-radius:13px;min-height:116px;justify-content:center}
    .gm-metric-label{font:500 10px 'DM Mono',monospace;color:var(--gm-muted);letter-spacing:.12em}
    .gm-metric-value{font:500 clamp(20px,2vw,28px) 'DM Mono',monospace;color:var(--gm-text);letter-spacing:-.05em}
    .gm-table{background:transparent!important;border:1px solid var(--gm-border);border-radius:10px}
    .q-table thead tr{background:#17211b!important;color:#a6e36f!important}
    .q-table tbody tr{background:#101712!important;color:#edf4ef!important}
    .q-field__control{background:#111a14!important;border-radius:9px!important}
    .q-btn{border-radius:9px;text-transform:none;font-weight:700}
    .q-btn--standard{background:#17231a;color:var(--gm-text)}
    .q-separator{background:var(--gm-border)!important}
    .q-drawer .q-item{border-radius:9px;margin:3px 8px}
    .q-drawer .q-item--active{background:#1b2b1d;color:var(--gm-green)}
    </style>
    """)

    def set_filter(key: str, value: list[str]) -> None:
        state["filters"][key] = value or []
        render_content.refresh()

    def clear_filters() -> None:
        state["filters"] = {"ufs": [], "modalidades": [], "classes_consumo": [], "distribuidoras": []}
        for control in filter_controls.values():
            control.set_value([])
        render_content.refresh()

    def change_page(page: str) -> None:
        state["page"] = page
        render_content.refresh()

    with ui.header().classes("items-center justify-between px-6"):
        with ui.row().classes("items-center gap-3"):
            ui.label("⚡ GRIDMIND").classes("gm-brand")
            ui.label("ENERGY INTELLIGENCE").classes("text-xs gm-muted tracking-widest")
        with ui.row().classes("items-center gap-2"):
            ui.label("Setor elétrico").classes("text-xs gm-muted")
            ui.badge("API ONLINE", color="positive").props("outline")
            ui.button(icon="refresh", on_click=lambda: (_cache.clear(), render_content.refresh())).props("flat round dense").tooltip("Atualizar dados")

    with ui.left_drawer(value=True).classes("q-pa-md"):
        ui.label("WORKSPACE").classes("gm-muted text-xs tracking-widest q-mb-sm")
        nav = ui.column().classes("w-full gap-1")
        with nav:
            for name, (number, _, _) in PAGES.items():
                ui.button(f"{number}   {name}", on_click=lambda p=name: change_page(p)).props("flat align=left no-caps").classes("w-full")
        ui.separator().classes("q-my-md")
        ui.label("FILTROS DE MMGD").classes("gm-muted text-xs tracking-widest")
        filter_specs = [
            ("ufs", "Estado", "ufs"),
            ("modalidades", "Modalidade", "modalidades"),
            ("classes_consumo", "Classe de consumo", "classes_consumo"),
            ("distribuidoras", "Distribuidora", "distribuidoras"),
        ]
        for key, label, option_key in filter_specs:
            control = ui.select(options_list(filter_options.get(option_key, [])), label=label, multiple=True,
                                value=[], on_change=lambda e, k=key: set_filter(k, e.value)).classes("w-full")
            filter_controls[key] = control
        ui.button("Limpar filtros", on_click=clear_filters).props("outline no-caps").classes("w-full q-mt-sm")
        ui.separator().classes("q-my-md")
        ui.label("FONTE DOS FILTROS").classes("gm-muted text-xs tracking-widest")
        ui.label("ANEEL · Micro e Minigeração Distribuída").classes("text-xs")
        ui.label(API_URL).classes("gm-muted text-xs")

    with ui.column().classes("w-full max-w-[1680px] mx-auto px-6 py-7 gap-5"):
        content = ui.column().classes("w-full gap-5")

    @ui.refreshable
    def render_content() -> None:
        page = state["page"]
        number, title, subtitle = PAGES[page]
        with ui.row().classes("w-full items-end justify-between"):
            with ui.column().classes("gap-1"):
                ui.label(f"GRIDMIND / {number} — INTELIGÊNCIA ENERGÉTICA").classes("gm-brand")
                ui.label(title).classes("text-3xl md:text-4xl font-extrabold tracking-tight")
                ui.label(subtitle).classes("gm-muted")
            ui.label("DADOS PÚBLICOS · BRASIL").classes("gm-muted text-xs")
        ui.separator()
        try:
            if page == "Mercado livre":
                render_free_market(market_selection, render_content.refresh)
            elif page == "Fontes públicas":
                render_sources()
            elif page == "Qualidade":
                render_market_quality()
                with ui.row().classes("items-center"):
                    ui.button("Avaliar MMGD · ANEEL", icon="fact_check",
                              on_click=lambda: run_quality()).props("color=positive no-caps")
                    ui.label("A avaliação considera a base integral, sem filtros.").classes("gm-muted text-xs")
                if state.get("quality_report"):
                    render_quality(state["quality_report"])
                else:
                    ui.label("Execute a avaliação para carregar o relatório.").classes("gm-muted")
            elif page == "Geografia":
                render_geography(state["filters"])
            elif page == "Evolução temporal":
                render_temporal()
            elif page == "Anomalias":
                with ui.row().classes("w-full items-end gap-4"):
                    ui.number("Tamanho mínimo do grupo", value=state["min_group"], min=1, max=100000,
                              on_change=lambda e: update_outlier("min_group", int(e.value or 30))).classes("w-56")
                    ui.number("Potência extrema (kW)", value=state["threshold"], min=1,
                              on_change=lambda e: update_outlier("threshold", float(e.value or 4000))).classes("w-56")
                render_outliers(state["filters"], state["min_group"], state["threshold"])
            else:
                common = load_common(state["filters"])
                if page == "Visão geral":
                    render_overview(common)
                elif page == "Mercado":
                    render_market(common, load_cross(state["filters"]))
                elif page == "Geração":
                    render_generation(common, load_cross(state["filters"]))
                elif page == "Consumo":
                    render_consumption(state["filters"])
        except GridMindAPIError as exc:
            with ui.card().classes("gm-panel w-full"):
                ui.label("Falha ao consultar a API").classes("text-lg font-bold")
                ui.label(str(exc)).classes("gm-muted")
                ui.button("Tentar novamente", on_click=lambda: render_content.refresh()).props("outline no-caps")

    def run_quality() -> None:
        try:
            state["quality_report"] = api.quality()
            render_content.refresh()
        except GridMindAPIError as exc:
            ui.notify(f"Falha na avaliação: {exc}", type="negative")

    def update_outlier(key: str, value: Any) -> None:
        state[key] = value
        _cache.pop("outliers:" + repr({**params(state["filters"]), "min_group_size": state["min_group"], "extreme_threshold_kw": state["threshold"]}), None)
        render_content.refresh()

    with content:
        render_content()


@app.get("/health")
def dashboard_health():
    """Check the API from the dashboard without creating a UI session."""
    try:
        if api.health().get("status") == "ok":
            return {"status": "ok", "service": "gridmind-dashboard"}
    except GridMindAPIError:
        pass
    raise HTTPException(status_code=503, detail="API indisponível")


@ui.page("/")
def index() -> None:
    build_dashboard()


def main() -> None:
    ui.run(title="GridMind | Energy Intelligence", favicon="⚡", host=HOST, port=PORT,
           dark=True, reload=False, show=False,
           storage_secret=os.getenv("GRIDMIND_STORAGE_SECRET") or secrets.token_urlsafe(32))


if __name__ in {"__main__", "__mp_main__"}:
    main()
