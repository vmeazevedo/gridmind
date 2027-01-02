from __future__ import annotations

import os
from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from gridmind.dashboard.client import GridMindAPIClient, GridMindAPIError


# ============================================================
# CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="GridMind | Energy Intelligence",
    page_icon="âš¡",
    layout="wide",
    initial_sidebar_state="expanded",
)

API_URL = os.getenv("GRIDMIND_API_URL", "http://127.0.0.1:8000")

BG = "#090d0b"
SURFACE = "#111915"
SURFACE_ALT = "#17211b"
BORDER = "#26352c"
TEXT = "#edf4ef"
MUTED = "#8d9c91"
GREEN = "#a6e36f"
GREEN_DARK = "#5f9f49"
CYAN = "#66c7bd"
AMBER = "#e5b567"
RED = "#e47d78"
PALETTE = [GREEN, CYAN, AMBER, "#9b91db", "#e28eae", "#79a9dc", "#b5c58a"]


# ============================================================
# VISUAL SYSTEM
# ============================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');

:root {
    color-scheme: dark;
    --gm-bg: #090d0b;
    --gm-surface: #111915;
    --gm-border: #26352c;
    --gm-text: #edf4ef;
    --gm-muted: #8d9c91;
    --gm-green: #a6e36f;
}

.stApp {
    background:
        radial-gradient(ellipse at 75% -15%, rgba(76,112,71,.13), transparent 42%),
        var(--gm-bg);
    color: var(--gm-text);
    font-family: 'Manrope', sans-serif;
}

.block-container {
    max-width: 1680px;
    padding: 2.2rem 3rem 4rem;
}

[data-testid="stSidebar"] {
    background: #0d130f;
    border-right: 1px solid var(--gm-border);
}

[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.5rem;
}

h1, h2, h3, h4, p, label {
    font-family: 'Manrope', sans-serif;
}

h1 {
    color: var(--gm-text) !important;
    font-weight: 800 !important;
    letter-spacing: -.055em !important;
    line-height: 1.12 !important;
}

h2, h3, h4 {
    color: var(--gm-text) !important;
    letter-spacing: -.035em;
}

[data-testid="stMetric"] {
    background: linear-gradient(145deg, #151f19, #101712);
    border: 1px solid var(--gm-border);
    border-radius: 13px;
    padding: 18px 20px;
    min-height: 118px;
}

[data-testid="stMetricLabel"] {
    color: var(--gm-muted) !important;
    font-size: .78rem !important;
    font-weight: 600 !important;
}

[data-testid="stMetricValue"] {
    color: var(--gm-text) !important;
    font-family: 'DM Mono', monospace !important;
    font-size: clamp(1.35rem, 2vw, 2rem) !important;
    letter-spacing: -.05em;
}

[data-testid="stMetricDelta"] {
    font-size: .72rem;
}

.stButton > button {
    border-radius: 9px;
    border: 1px solid var(--gm-border);
    background: #17231a;
    color: var(--gm-text);
    font-weight: 700;
    min-height: 42px;
    transition: all .15s ease;
}

.stButton > button:hover {
    border-color: var(--gm-green);
    color: var(--gm-green);
}

.stButton > button[kind="primary"] {
    background: var(--gm-green);
    color: #11180f;
    border-color: var(--gm-green);
}

.stTextInput input, .stMultiSelect [data-baseweb="select"] {
    background: #111a14;
}

[data-testid="stDataFrame"] {
    border: 1px solid var(--gm-border);
    border-radius: 10px;
    overflow: hidden;
}

[data-testid="stPlotlyChart"] {
    border: 1px solid rgba(67, 87, 72, .38);
    border-radius: 12px;
    background: rgba(17, 25, 21, .62);
    padding: 8px;
}

[data-testid="stExpander"] {
    border: 1px solid var(--gm-border);
    border-radius: 10px;
    background: rgba(17, 25, 21, .55);
}

hr {
    border-color: var(--gm-border);
    margin: 1.5rem 0;
}

.gm-brand {
    font-family: 'DM Mono', monospace;
    color: var(--gm-green);
    font-size: .78rem;
    letter-spacing: .2em;
    font-weight: 500;
}

.gm-eyebrow {
    color: var(--gm-green);
    font-family: 'DM Mono', monospace;
    font-size: .69rem;
    letter-spacing: .19em;
    margin-bottom: .75rem;
}

.gm-subtitle {
    color: var(--gm-muted);
    font-size: .94rem;
    margin-top: -.4rem;
    line-height: 1.65;
}

.gm-section {
    color: var(--gm-text);
    font-size: 1.05rem;
    font-weight: 750;
    letter-spacing: -.035em;
    margin: .4rem 0 .2rem;
}

.gm-section-sub {
    color: var(--gm-muted);
    font-size: .78rem;
    margin-bottom: .8rem;
}

.gm-tag {
    display: inline-block;
    color: var(--gm-green);
    background: rgba(166,227,111,.09);
    border: 1px solid rgba(166,227,111,.2);
    border-radius: 5px;
    padding: 4px 8px;
    font-family: 'DM Mono', monospace;
    font-size: .65rem;
    letter-spacing: .08em;
}

.gm-footer {
    border-top: 1px solid var(--gm-border);
    margin-top: 3rem;
    padding-top: 1.2rem;
    color: #68776d;
    font-family: 'DM Mono', monospace;
    font-size: .67rem;
    letter-spacing: .08em;
}

.gm-sidebar-caption {
    color: #78877d;
    font-family: 'DM Mono', monospace;
    font-size: .64rem;
    letter-spacing: .13em;
    text-transform: uppercase;
}

[data-testid="stRadio"] label {
    font-weight: 600;
}

.stCaption {
    color: var(--gm-muted);
}

@media (max-width: 900px) {
    .block-container {padding: 1.2rem 1rem 3rem;}
}
</style>
""", unsafe_allow_html=True)


# ============================================================
# DATA ACCESS
# ============================================================

@st.cache_data(ttl=300, show_spinner=False)
def cached_filter_options(base_url):
    return GridMindAPIClient(base_url).filter_options()


@st.cache_data(ttl=300, show_spinner=False)
def cached_common_data(base_url, filters):
    api = GridMindAPIClient(base_url)
    params = api.filter_params(filters)

    return {
        "national": api.national_summary(filters),
        "states": api.states(filters),
        "modalities": api.modalities(filters),
        "sources": api.energy_sources(filters),
        "distributors": api.distributors(filters),
        "concentration": api.market_concentration(filters),
        "market_intelligence": api.market_intelligence(filters),
    }


@st.cache_data(ttl=300, show_spinner=False)
def cached_consumption_data(base_url, filters):
    api = GridMindAPIClient(base_url)
    params = api.filter_params(filters)

    return {
        "classes": api.get("/api/v1/analytics/consumption-classes", params),
        "states_classes": api.get(
            "/api/v1/analytics/states/consumption-classes", params
        ),
        "classes_modalities": api.get(
            "/api/v1/analytics/consumption-classes/modalities", params
        ),
    }


@st.cache_data(ttl=300, show_spinner=False)
def cached_cross_data(base_url, filters):
    api = GridMindAPIClient(base_url)
    params = api.filter_params(filters)

    return {
        "states_modalities": api.get(
            "/api/v1/analytics/states/modalities", params
        ),
        "distributors_modalities": api.get(
            "/api/v1/analytics/distributors/modalities", params
        ),
    }


@st.cache_data(ttl=300, show_spinner=False)
def cached_outliers(base_url, filters, min_group_size, threshold):
    api = GridMindAPIClient(base_url)
    params = api.filter_params(filters)
    params.update({
        "min_group_size": min_group_size,
        "extreme_threshold_kw": threshold,
    })
    return api.get("/api/v1/analytics/power-outliers", params)


@st.cache_data(ttl=300, show_spinner=False)
def cached_temporal(base_url):
    return GridMindAPIClient(base_url).get("/api/v1/analytics/temporal")


@st.cache_data(ttl=300, show_spinner=False)
def cached_geography(base_url, filters):
    api = GridMindAPIClient(base_url)
    return api.get(
        "/api/v1/analytics/geography",
        api.filter_params(filters),
    )


# ============================================================
# FORMATTERS AND DATA HELPERS
# ============================================================

def number(value, digits=0):
    if value is None:
        return "â€”"
    try:
        value = float(value)
        if pd.isna(value):
            return "â€”"
        raw = f"{value:,.{digits}f}"
        return raw.replace(",", "X").replace(".", ",").replace("X", ".")
    except (TypeError, ValueError):
        return "â€”"


def integer(value):
    return number(value, 0)


def percent(value, digits=1):
    return f"{number(value, digits)}%"


def frame(data):
    if data is None:
        return pd.DataFrame()
    if isinstance(data, pd.DataFrame):
        return data.copy()
    return pd.DataFrame(data)


def clean_numeric(df, columns):
    for column in columns:
        if column in df.columns:
            df[column] = pd.to_numeric(df[column], errors="coerce")
    return df


def title_block(section, title, subtitle):
    st.markdown(
        f'<div class="gm-eyebrow">{section}</div>',
        unsafe_allow_html=True,
    )
    st.title(title)
    st.markdown(
        f'<div class="gm-subtitle">{subtitle}</div>',
        unsafe_allow_html=True,
    )


def section(title, subtitle=None):
    st.markdown(
        f'<div class="gm-section">{title}</div>',
        unsafe_allow_html=True,
    )
    if subtitle:
        st.markdown(
            f'<div class="gm-section-sub">{subtitle}</div>',
            unsafe_allow_html=True,
        )


def metric_row(items, columns=None):
    cols = st.columns(columns or len(items))
    for col, (label, value, help_text) in zip(cols, items):
        col.metric(label, value, help=help_text)


def empty_state(message="Nenhum registro encontrado para os filtros selecionados."):
    st.info(message)


def table(data, height=420, rename=None, column_config=None):
    df = frame(data)
    if df.empty:
        empty_state()
        return

    if rename:
        df = df.rename(columns=rename)

    st.dataframe(
        df,
        width="stretch",
        hide_index=True,
        height=height,
        column_config=column_config,
    )


def standard_rename(df):
    names = {
        "uf": "Estado",
        "modalidade": "Modalidade",
        "fonte_geracao": "Fonte de geraÃ§Ã£o",
        "classe_consumo": "Classe de consumo",
        "distribuidora_nome": "Distribuidora",
        "distribuidora_codigo": "CÃ³digo",
        "total_empreendimentos": "Empreendimentos",
        "potencia_total_mw": "PotÃªncia (MW)",
        "potencia_media_kw": "MÃ©dia (kW)",
        "participacao_percentual": "ParticipaÃ§Ã£o (%)",
        "posicao": "PosiÃ§Ã£o",
        "porte": "Porte",
        "total_outliers": "Outliers",
        "outliers_percentual": "Outliers (%)",
        "total_potencias_extremas": "PotÃªncias extremas",
        "limite_superior_kw": "Limite superior (kW)",
        "q1_kw": "Q1 (kW)",
        "q3_kw": "Q3 (kW)",
        "status": "Status",
        "rule_id": "Regra",
        "severity": "Severidade",
        "description": "DescriÃ§Ã£o",
        "observed": "Observado",
        "total": "Total",
        "passed": "Aprovado",
    }
    return df.rename(columns=names)


# ============================================================
# PLOTLY THEME
# ============================================================

def base_figure(fig, height=390, show_legend=False):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={
            "family": "Manrope, sans-serif",
            "color": TEXT,
            "size": 11,
        },
        height=height,
        margin={"l": 18, "r": 24, "t": 32, "b": 24},
        showlegend=show_legend,
        legend={
            "orientation": "h",
            "y": -0.2,
            "font": {"color": MUTED, "size": 10},
        },
        hoverlabel={
            "bgcolor": SURFACE_ALT,
            "bordercolor": GREEN,
            "font": {"color": TEXT},
        },
    )
    return fig


def bar_chart(data, label, value, height=420, limit=20, color=GREEN,
              horizontal=True, title=None):
    df = frame(data)
    if df.empty or label not in df or value not in df:
        empty_state()
        return

    df = clean_numeric(df, [value]).dropna(subset=[label, value])
    df = df.sort_values(value, ascending=False)

    if limit:
        df = df.head(limit)

    if df.empty:
        empty_state()
        return

    labels = df[label].astype(str).tolist()
    values = df[value].astype(float).tolist()

    fig = go.Figure()

    if horizontal:
        fig.add_trace(go.Bar(
            x=values[::-1],
            y=labels[::-1],
            orientation="h",
            marker={
                "color": values[::-1],
                "colorscale": [[0, "#344b39"], [1, color]],
                "line": {"width": 0},
            },
            text=[f"{number(v, 2)}" for v in values[::-1]],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>%{x:,.2f}<extra></extra>",
        ))
        fig.update_xaxes(
            showgrid=True,
            gridcolor="#26352c",
            zeroline=False,
            showticklabels=False,
            title=None,
        )
        fig.update_yaxes(
            showgrid=False,
            automargin=True,
            tickfont={"color": "#dce7df", "size": 11},
        )
        margin = {"l": 12, "r": 85, "t": 35, "b": 20}
    else:
        fig.add_trace(go.Bar(
            x=labels,
            y=values,
            marker_color=color,
            text=[number(v, 1) for v in values],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="<b>%{x}</b><br>%{y:,.2f}<extra></extra>",
        ))
        fig.update_xaxes(showgrid=False, tickangle=-35)
        fig.update_yaxes(showgrid=True, gridcolor="#26352c")
        margin = {"l": 12, "r": 20, "t": 35, "b": 75}

    base_figure(fig, height)
    fig.update_layout(margin=margin, title=title)
    st.plotly_chart(
        fig,
        width="stretch",
        config={"displayModeBar": False, "responsive": True},
    )


def donut_chart(data, label, value, height=390, hole=.68):
    df = frame(data)
    if df.empty or label not in df or value not in df:
        empty_state()
        return

    df = clean_numeric(df, [value]).dropna(subset=[label, value])
    df = df[df[value] > 0].sort_values(value, ascending=False)

    if df.empty:
        empty_state()
        return

    fig = go.Figure(go.Pie(
        labels=df[label].astype(str),
        values=df[value].astype(float),
        hole=hole,
        sort=False,
        marker={
            "colors": PALETTE,
            "line": {"color": BG, "width": 3},
        },
        textinfo="percent",
        textposition="inside",
        hovertemplate="<b>%{label}</b><br>%{value:,.2f}<br>%{percent}<extra></extra>",
    ))

    base_figure(fig, height, True)
    fig.update_layout(
        margin={"l": 8, "r": 8, "t": 20, "b": 45},
        uniformtext_minsize=10,
        uniformtext_mode="hide",
    )
    st.plotly_chart(
        fig,
        width="stretch",
        config={"displayModeBar": False, "responsive": True},
    )


def heatmap(data, row, column, value, height=560):
    df = frame(data)
    required = {row, column, value}
    if df.empty or not required.issubset(df.columns):
        empty_state()
        return

    df = clean_numeric(df, [value]).dropna(subset=[row, column, value])
    if df.empty:
        empty_state()
        return

    pivot = df.pivot_table(
        index=row,
        columns=column,
        values=value,
        aggfunc="sum",
        fill_value=0,
    )

    pivot = pivot.loc[pivot.sum(axis=1).sort_values(ascending=True).index]
    pivot = pivot[pivot.sum(axis=0).sort_values(ascending=False).index]

    fig = go.Figure(go.Heatmap(
        z=pivot.values,
        x=pivot.columns.astype(str),
        y=pivot.index.astype(str),
        colorscale=[
            [0, "#17221a"],
            [.35, "#426442"],
            [.7, "#80ad5b"],
            [1, "#d0ee91"],
        ],
        colorbar={"title": {"text": "MW", "font": {"color": MUTED}}},
        hovertemplate=(
            "<b>%{y}</b><br>%{x}<br>%{z:,.2f} MW<extra></extra>"
        ),
    ))

    base_figure(fig, height)
    fig.update_layout(
        margin={"l": 45, "r": 25, "t": 20, "b": 65},
        xaxis={"tickangle": -25},
        yaxis={"automargin": True},
    )
    st.plotly_chart(
        fig,
        width="stretch",
        config={"displayModeBar": False, "responsive": True},
    )


# ============================================================
# PAGE: EXECUTIVE OVERVIEW
# ============================================================

def page_overview(data):
    title_block(
        "GRIDMIND / 01 â€” INTELIGÃŠNCIA ENERGÃ‰TICA",
        "GeraÃ§Ã£o distribuÃ­da no Brasil",
        "VisÃ£o executiva do mercado de micro e minigeraÃ§Ã£o distribuÃ­da. "
        "Explore escala, distribuiÃ§Ã£o regional e estrutura competitiva.",
    )

    n = data["national"]
    m = data["concentration"]

    st.markdown("")
    metric_row([
        ("Empreendimentos", integer(n.get("total_empreendimentos")), None),
        ("PotÃªncia instalada", f'{number(n.get("potencia_total_mw"), 2)} MW', None),
        ("PotÃªncia mÃ©dia", f'{number(n.get("potencia_media_kw"), 2)} kW', None),
        ("MunicÃ­pios", integer(n.get("municipios")), None),
    ])

    st.markdown("")
    metric_row([
        ("Estados", integer(n.get("estados")), None),
        ("Distribuidoras", integer(n.get("distribuidoras")), None),
        ("CR4", percent(m.get("cr4_percentual"), 2), "ParticipaÃ§Ã£o das quatro maiores distribuidoras."),
        ("HHI", number(m.get("hhi"), 0), "Ãndice Herfindahl-Hirschman."),
    ])

    st.divider()

    left, right = st.columns([1.25, .85], gap="large")

    with left:
        section("PotÃªncia instalada por estado", "Ranking nacional â€” MW")
        bar_chart(
            data["states"],
            "uf",
            "potencia_total_mw",
            height=660,
            limit=27,
        )

    with right:
        section("ComposiÃ§Ã£o por modalidade", "ParticipaÃ§Ã£o na potÃªncia instalada")
        donut_chart(
            data["modalities"],
            "modalidade",
            "potencia_total_mw",
            height=340,
        )

        section("Fontes de geraÃ§Ã£o", "DistribuiÃ§Ã£o da capacidade instalada")
        donut_chart(
            data["sources"],
            "fonte_geracao",
            "potencia_total_mw",
            height=330,
        )

    st.divider()
    section("Panorama estadual", "Indicadores agregados por unidade federativa")
    states = frame(data["states"])
    if not states.empty:
        states = states.sort_values("potencia_total_mw", ascending=False)
    table(states, 540, standard_rename(states).columns if False else None)


# ============================================================
# PAGE: MARKET INTELLIGENCE
# ============================================================

def page_market(data, cross):
    title_block(
        "GRIDMIND / 02 â€” MARKET INTELLIGENCE",
        "Estrutura do mercado",
        "ConcentraÃ§Ã£o, participaÃ§Ã£o e posicionamento das distribuidoras "
        "no mercado brasileiro de geraÃ§Ã£o distribuÃ­da.",
    )

    concentration = data["concentration"]
    distributors = frame(data["distributors"])
    ranking = frame(concentration.get("ranking", []))
    intelligence = data.get("market_intelligence", {})
    shares = intelligence.get("market_shares", {})
    state_profiles = frame(intelligence.get("state_profiles", []))

    metric_row([
        ("Distribuidoras", integer(concentration.get("total_distribuidoras")), None),
        ("CR4", percent(concentration.get("cr4_percentual"), 2), None),
        ("CR10", percent(concentration.get("cr10_percentual"), 2), None),
        ("HHI", number(concentration.get("hhi"), 0), None),
    ])

    st.divider()

    section(
        "Market share",
        "Participacao por potencia instalada e quantidade de empreendimentos",
    )
    share_tabs = st.tabs(["Estados", "Modalidades", "Distribuidoras"])

    with share_tabs[0]:
        state_share = frame(shares.get("estados", []))
        bar_chart(
            state_share,
            "nome",
            "participacao_potencia_percentual",
            height=620,
            limit=27,
            title="Participacao estadual na potencia instalada (%)",
        )
        with st.expander("Dados completos - estados"):
            table(state_share, 520)

    with share_tabs[1]:
        modality_share = frame(shares.get("modalidades", []))
        bar_chart(
            modality_share,
            "nome",
            "participacao_potencia_percentual",
            height=480,
            limit=20,
            title="Participa??o por modalidade (%)",
        )
        with st.expander("Dados completos - modalidades"):
            table(modality_share, 520)

    with share_tabs[2]:
        distributor_share = frame(shares.get("distribuidoras", []))
        bar_chart(
            distributor_share,
            "nome",
            "participacao_potencia_percentual",
            height=720,
            limit=30,
            title="Participa??o por distribuidora (%)",
        )
        with st.expander("Dados completos - distribuidoras"):
            table(distributor_share, 600)

    if not state_profiles.empty:
        st.divider()
        section(
            "Perfis estaduais e maturidade observavel",
            "Amplitude territorial, intensidade de uso e estrutura competitiva",
        )
        profile_columns = [
            "uf",
            "total_empreendimentos",
            "potencia_total_mw",
            "municipios_com_mmgd",
            "empreendimentos_por_municipio",
            "potencia_mw_por_municipio",
            "potencia_media_kw",
            "modalidade_lider",
            "participacao_modalidade_lider_percentual",
            "hhi_distribuidoras",
        ]
        profile_view = state_profiles[
            [column for column in profile_columns if column in state_profiles]
        ]
        table(
            profile_view,
            620,
            rename={
                "uf": "Estado",
                "total_empreendimentos": "Empreendimentos",
                "potencia_total_mw": "Potencia (MW)",
                "municipios_com_mmgd": "Municipios com MMGD",
                "empreendimentos_por_municipio": "Empreendimentos / municipio",
                "potencia_mw_por_municipio": "MW / municipio",
                "potencia_media_kw": "Media por empreendimento (kW)",
                "modalidade_lider": "Modalidade lider",
                "participacao_modalidade_lider_percentual": "Modalidade lider (%)",
                "hhi_distribuidoras": "HHI distribuidoras",
            },
        )
        st.caption(
            "Esses indicadores descrevem a presenca observada na base MMGD. "
            "Nao representam penetra??o sobre o total de consumidores ou "
            "municipios, pois a base n?o cont?m esses denominadores."
        )

    left, right = st.columns([1.25, .75], gap="large")

    with left:
        section("Ranking de distribuidoras", "Top 25 por potÃªncia instalada (MW)")
        bar_chart(
            distributors,
            "distribuidora_nome",
            "potencia_total_mw",
            height=760,
            limit=25,
        )

    with right:
        section("ParticipaÃ§Ã£o das maiores", "ConcentraÃ§Ã£o da potÃªncia instalada")
        if not ranking.empty:
            top = ranking.head(8).copy()
            total_share = float(top["participacao_percentual"].sum())
            others = max(0, 100 - total_share)
            if others > 0:
                top.loc[len(top)] = {
                    "distribuidora_nome": "Demais distribuidoras",
                    "participacao_percentual": others,
                }
            donut_chart(
                top,
                "distribuidora_nome",
                "participacao_percentual",
                height=430,
            )

        section("Leitura de concentraÃ§Ã£o")
        st.markdown(
            f"""
            - **CR4:** {percent(concentration.get("cr4_percentual"), 2)}
            - **CR10:** {percent(concentration.get("cr10_percentual"), 2)}
            - **HHI:** {number(concentration.get("hhi"), 0)}
            """
        )
        st.caption(
            "CR4 e CR10 medem a participaÃ§Ã£o conjunta das maiores "
            "distribuidoras. HHI Ã© calculado pela soma dos quadrados "
            "das participaÃ§Ãµes percentuais."
        )

    st.divider()
    section("Distribuidoras Ã— modalidades", "Estrutura do portfÃ³lio por distribuidora")
    cross_df = frame(cross.get("distributors_modalities", []))
    if not cross_df.empty:
        top_codes = (
            distributors.head(15)["distribuidora_codigo"].astype(str).tolist()
            if not distributors.empty else []
        )
        if top_codes:
            cross_df = cross_df[
                cross_df["distribuidora_codigo"].astype(str).isin(top_codes)
            ]
        heatmap(
            cross_df,
            "distribuidora_nome",
            "modalidade",
            "potencia_total_mw",
            height=650,
        )

    with st.expander("Tabela completa de distribuidoras"):
        if not distributors.empty:
            table(
                distributors.sort_values("potencia_total_mw", ascending=False),
                620,
            )

    with st.expander("Ranking de participaÃ§Ã£o de mercado"):
        table(ranking, 560)


# ============================================================
# PAGE: GENERATION PROFILE
# ============================================================

def page_generation(data, cross):
    title_block(
        "GRIDMIND / 03 â€” GENERATION INTELLIGENCE",
        "Perfil da geraÃ§Ã£o",
        "ComposiÃ§Ã£o tecnolÃ³gica, modalidades de compensaÃ§Ã£o e "
        "distribuiÃ§Ã£o regional da potÃªncia instalada.",
    )

    modalities = frame(data["modalities"])
    sources = frame(data["sources"])
    states_modalities = frame(cross.get("states_modalities", []))

    total_power = data["national"].get("potencia_total_mw", 0)
    metric_row([
        ("PotÃªncia instalada", f"{number(total_power, 2)} MW", None),
        ("Modalidades", integer(len(modalities)), None),
        ("Fontes de geraÃ§Ã£o", integer(len(sources)), None),
        ("Estados", integer(data["national"].get("estados")), None),
    ])

    st.divider()

    left, right = st.columns(2, gap="large")
    with left:
        section("Modalidades", "ParticipaÃ§Ã£o na potÃªncia instalada")
        donut_chart(modalities, "modalidade", "potencia_total_mw", 390)
    with right:
        section("Fontes de geraÃ§Ã£o", "ComposiÃ§Ã£o tecnolÃ³gica")
        donut_chart(sources, "fonte_geracao", "potencia_total_mw", 390)

    st.divider()
    section("DistribuiÃ§Ã£o estadual por modalidade", "PotÃªncia instalada (MW)")
    heatmap(
        states_modalities,
        "uf",
        "modalidade",
        "potencia_total_mw",
        height=760,
    )

    left, right = st.columns(2, gap="large")
    with left:
        section("Ranking por modalidade")
        bar_chart(
            modalities,
            "modalidade",
            "potencia_total_mw",
            height=390,
            limit=15,
        )
    with right:
        section("Ranking por fonte")
        bar_chart(
            sources,
            "fonte_geracao",
            "potencia_total_mw",
            height=390,
            limit=15,
        )

    with st.expander("Detalhamento por modalidade"):
        table(modalities, 440)
    with st.expander("Detalhamento por fonte"):
        table(sources, 440)


# ============================================================
# PAGE: CONSUMPTION
# ============================================================

def page_consumption(data):
    title_block(
        "GRIDMIND / 04 â€” CONSUMPTION INTELLIGENCE",
        "Perfil de consumo",
        "DistribuiÃ§Ã£o da geraÃ§Ã£o distribuÃ­da entre classes de consumo "
        "e suas diferenÃ§as regionais.",
    )

    classes = frame(data["classes"])
    states_classes = frame(data["states_classes"])
    classes_modalities = frame(data["classes_modalities"])

    if classes.empty:
        empty_state()
        return

    total = classes["total_empreendimentos"].sum()
    power = classes["potencia_total_mw"].sum()

    metric_row([
        ("Classes identificadas", integer(len(classes)), None),
        ("Empreendimentos", integer(total), None),
        ("PotÃªncia instalada", f"{number(power, 2)} MW", None),
        ("Maior classe", str(classes.iloc[0]["classe_consumo"]), None),
    ])

    st.divider()

    left, right = st.columns([1.1, .9], gap="large")
    with left:
        section("PotÃªncia por classe de consumo", "MW")
        bar_chart(
            classes,
            "classe_consumo",
            "potencia_total_mw",
            height=480,
            limit=20,
        )
    with right:
        section("ParticipaÃ§Ã£o por classe", "ParticipaÃ§Ã£o na potÃªncia instalada")
        donut_chart(
            classes,
            "classe_consumo",
            "potencia_total_mw",
            height=480,
        )

    st.divider()
    section("Classes por estado", "Mapa de intensidade â€” potÃªncia instalada (MW)")
    heatmap(
        states_classes,
        "uf",
        "classe_consumo",
        "potencia_total_mw",
        height=700,
    )

    st.divider()
    section("Classe de consumo Ã— modalidade")
    heatmap(
        classes_modalities,
        "classe_consumo",
        "modalidade",
        "potencia_total_mw",
        height=520,
    )

    with st.expander("Tabela de classes de consumo"):
        table(classes, 480)
    with st.expander("Tabela de cruzamento por estado"):
        table(states_classes, 600)



# ============================================================
# PAGE: TEMPORAL INTELLIGENCE
# ============================================================

def page_temporal(report):
    title_block(
        "GRIDMIND / 05 ? EVOLUCAO TEMPORAL",
        "Evolucao do mercado",
        "Explore os snapshots mensais integrais da base ANEEL "
        "e compare os indicadores historicos por competencia.",
    )

    series = frame(report.get("serie", []))
    if series.empty:
        st.info(
            "Ainda nao existem snapshots historicos. A primeira captura "
            "sera o ponto inicial da serie temporal."
        )
        st.code("python scripts/snapshot_aneel.py")
        st.caption(
            "O historico comeca na primeira captura. O GridMind nao "
            "reconstroi snapshots anteriores que nao foram armazenados."
        )
        return

    series = series.sort_values("mes").reset_index(drop=True)
    series["ano"] = series["mes"].str[:4]
    series["mes_numero"] = series["mes"].str[5:7]

    month_names = {
        "01": "Janeiro", "02": "Fevereiro", "03": "Marco",
        "04": "Abril", "05": "Maio", "06": "Junho",
        "07": "Julho", "08": "Agosto", "09": "Setembro",
        "10": "Outubro", "11": "Novembro", "12": "Dezembro",
    }

    years = sorted(series["ano"].unique().tolist())
    latest_year = years[-1]

    st.divider()
    section(
        "Consultar competencia",
        "Selecione um ano e um mes com snapshot efetivamente armazenado.",
    )

    year_col, month_col, info_col = st.columns([1, 1, 2])

    with year_col:
        selected_year = st.selectbox(
            "Ano",
            options=years,
            index=years.index(latest_year),
            key="temporal_selected_year",
        )

    year_series = series[series["ano"] == selected_year].copy()
    available_months = sorted(year_series["mes_numero"].unique().tolist())
    month_options = {
        f"{month} ? {month_names.get(month, month)}": month
        for month in available_months
    }

    with month_col:
        selected_month_label = st.selectbox(
            "Mes",
            options=list(month_options.keys()),
            index=len(month_options) - 1,
            key=f"temporal_selected_month_{selected_year}",
        )

    selected_month = month_options[selected_month_label]
    selected_key = f"{selected_year}-{selected_month}"
    selected_position = int(
        series.index[series["mes"] == selected_key][0]
    )
    selected = series.iloc[selected_position]
    previous = (
        series.iloc[selected_position - 1]
        if selected_position > 0 else None
    )

    with info_col:
        st.markdown("")
        st.caption(
            f"Snapshot selecionado: **{selected_key}.parquet**"
        )
        st.caption(
            f"{len(year_series)} competencia(s) disponivel(is) em {selected_year}."
        )

    st.divider()
    section(
        f"Indicadores ? {month_names.get(selected_month, selected_month)} de {selected_year}",
        "Valores calculados diretamente sobre o Parquet integral da competencia.",
    )

    metric_row([
        (
            "Empreendimentos",
            integer(selected["total_empreendimentos"]),
            (
                f'{integer(selected["variacao_empreendimentos"])} vs. snapshot anterior'
                if previous is not None else "Primeiro snapshot armazenado"
            ),
        ),
        (
            "Potencia instalada",
            f'{number(selected["potencia_total_mw"], 2)} MW',
            (
                f'{number(selected["variacao_potencia_mw"], 2)} MW vs. anterior'
                if previous is not None else "Primeiro snapshot armazenado"
            ),
        ),
        ("Estados", integer(selected["estados"]), None),
        ("Municipios", integer(selected["municipios"]), None),
    ])

    metric_row([
        ("Distribuidoras", integer(selected["distribuidoras"]), None),
        ("Snapshots armazenados", integer(report.get("quantidade_snapshots")), None),
        ("Primeira competencia", str(report.get("primeiro_snapshot")), None),
        ("Ultima competencia", str(report.get("ultimo_snapshot")), None),
    ])

    if previous is None:
        st.info(
            "Esta e a primeira competencia armazenada. "
            "A variacao em relacao a um snapshot anterior ainda nao existe."
        )
    else:
        st.caption(
            f"Comparacao: {previous['mes']} ? {selected_key}. "
            "A variacao representa diferenca entre estoques cadastrais."
        )

    st.divider()
    section(
        "Evolucao historica",
        "Os graficos abaixo mantem todas as competencias disponiveis, "
        "independentemente do filtro selecionado.",
    )

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=series["mes"],
        y=series["total_empreendimentos"],
        mode="lines+markers",
        name="Empreendimentos",
        line={"color": GREEN, "width": 3},
        marker={"size": 8},
    ))
    base_figure(fig, 390)
    fig.update_layout(
        yaxis_title="Empreendimentos",
        xaxis_title="Mes da captura",
        hovermode="x unified",
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

    left, right = st.columns(2, gap="large")

    with left:
        section("Potencia instalada", "Estoque observado em MW")
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=series["mes"],
            y=series["potencia_total_mw"],
            mode="lines+markers",
            line={"color": CYAN, "width": 3},
            marker={"size": 8},
        ))
        base_figure(fig, 350)
        fig.update_layout(yaxis_title="MW", xaxis_title="Mes")
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

    with right:
        section("Variacao entre capturas", "Diferenca de potencia instalada (MW)")
        changes = series.dropna(subset=["variacao_potencia_mw"])
        if changes.empty:
            st.info("A variacao sera exibida a partir do segundo snapshot.")
        else:
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=changes["mes"],
                y=changes["variacao_potencia_mw"],
                marker_color=CYAN,
            ))
            base_figure(fig, 350)
            fig.update_layout(yaxis_title="Variacao (MW)", xaxis_title="Mes")
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

    st.divider()
    section("Historico completo", "Indicadores calculados sobre cada Parquet integral")
    table(
        series.drop(columns=["ano", "mes_numero"]),
        420,
        rename={
            "mes": "Mes",
            "total_empreendimentos": "Empreendimentos",
            "potencia_total_mw": "Potencia (MW)",
            "estados": "Estados",
            "municipios": "Municipios",
            "distribuidoras": "Distribuidoras",
            "variacao_empreendimentos": "Variacao de empreendimentos",
            "variacao_potencia_mw": "Variacao de potencia (MW)",
            "variacao_empreendimentos_percentual": "Variacao empreendimentos (%)",
            "variacao_potencia_percentual": "Variacao potencia (%)",
        },
    )

    with st.expander("Metodologia e limitacoes"):
        st.write(report.get("metodologia", {}))
        st.warning(
            "A variacao representa a diferenca entre dois estoques "
            "cadastrais. Nao equivale necessariamente a novas conexoes "
            "do mes: revisoes, exclusoes e correcoes cadastrais tambem "
            "podem alterar o estoque."
        )


# ============================================================
# PAGE: OUTLIER ANALYSIS
# ============================================================

def page_outliers(api_url, filters):
    title_block(
        "GRIDMIND / 05 â€” STATISTICAL DIAGNOSTICS",
        "Anomalias de potÃªncia",
        "IdentificaÃ§Ã£o estatÃ­stica de valores extremos por modalidade "
        "e porte, utilizando IQR sobre o logaritmo natural da potÃªncia.",
    )

    with st.expander("ParÃ¢metros da anÃ¡lise", expanded=True):
        a, b = st.columns(2)
        min_group = a.number_input(
            "Tamanho mÃ­nimo do grupo",
            min_value=1,
            max_value=100000,
            value=30,
            step=5,
        )
        threshold = b.number_input(
            "Limite de potÃªncia extrema (kW)",
            min_value=1.0,
            max_value=10000000.0,
            value=4000.0,
            step=100.0,
        )

    try:
        with st.spinner("Executando anÃ¡lise estatÃ­stica..."):
            report = cached_outliers(
                api_url,
                filters,
                int(min_group),
                float(threshold),
            )
    except GridMindAPIError as exc:
        st.error("NÃ£o foi possÃ­vel executar a anÃ¡lise de anomalias.")
        st.code(str(exc))
        return

    metric_row([
        ("Registros analisados", integer(report.get("total_registros")), None),
        ("Registros vÃ¡lidos", integer(report.get("registros_validos")), None),
        ("Registros invÃ¡lidos", integer(report.get("registros_invalidos")), None),
        ("PotÃªncias extremas", integer(report.get("total_potencias_extremas")), None),
    ])

    groups = frame(report.get("grupos", []))
    st.divider()

    if groups.empty:
        empty_state()
        return

    eligible = groups[groups["status"] == "ANALISADO"].copy()
    total_outliers = eligible["total_outliers"].sum() if not eligible.empty else 0

    metric_row([
        ("Grupos identificados", integer(len(groups)), None),
        ("Grupos elegÃ­veis", integer(len(eligible)), None),
        ("Outliers estatÃ­sticos", integer(total_outliers), None),
        ("Limite extremo", f"{number(threshold, 0)} kW", None),
    ])

    if not eligible.empty:
        st.divider()
        section("Outliers por grupo", "Quantidade de registros acima do limite IQR")
        eligible["grupo"] = (
            eligible["modalidade"].astype(str)
            + " / "
            + eligible["porte"].astype(str)
        )
        bar_chart(
            eligible,
            "grupo",
            "total_outliers",
            height=max(390, min(850, len(eligible) * 34 + 100)),
            limit=30,
            color=AMBER,
        )

    section("Resultado por modalidade e porte")
    table(groups, 620)

    st.warning(
        "Outlier estatÃ­stico nÃ£o representa, isoladamente, irregularidade "
        "regulatÃ³ria ou erro cadastral. A classificaÃ§Ã£o indica valores "
        "atÃ­picos em relaÃ§Ã£o ao grupo analisado."
    )

    st.caption(
        f"MÃ©todo: {report.get('metodo', 'N/D')} Â· "
        f"Tamanho mÃ­nimo: {report.get('min_group_size', min_group)}"
    )


# ============================================================
# PAGE: DATA QUALITY
# ============================================================

def page_quality(api):
    title_block(
        "GRIDMIND / 06 â€” DATA GOVERNANCE",
        "Qualidade e confiabilidade",
        "AvaliaÃ§Ã£o independente dos filtros analÃ­ticos. "
        "As regras sÃ£o executadas sobre a base integral.",
    )

    if st.button("Executar avaliaÃ§Ã£o completa", type="primary"):
        try:
            with st.spinner("Executando regras de qualidade sobre o dataset..."):
                st.session_state["quality_report"] = api.quality()
                st.session_state.pop("quality_error", None)
        except GridMindAPIError as exc:
            st.session_state["quality_error"] = str(exc)

    if st.session_state.get("quality_error"):
        st.error(st.session_state["quality_error"])

    report = st.session_state.get("quality_report")
    if not report:
        st.info("Execute a avaliaÃ§Ã£o para carregar o relatÃ³rio de qualidade.")
        return

    summary = report.get("summary", {})
    metadata = report.get("metadata", {})
    status = summary.get("status", "unknown")

    if status == "passed":
        st.success("BASE APROVADA â€” Nenhuma observaÃ§Ã£o de erro ou alerta.")
    elif status == "warning":
        st.warning("ATENÃ‡ÃƒO â€” Foram identificadas observaÃ§Ãµes que exigem revisÃ£o.")
    else:
        st.error("FALHAS IDENTIFICADAS â€” Existem observaÃ§Ãµes classificadas como erro.")

    metric_row([
        ("Registros", integer(metadata.get("total_records")), None),
        ("Regras avaliadas", integer(summary.get("total_checks")), None),
        ("Regras com erro", integer(summary.get("error_rules")), None),
        ("Regras com alerta", integer(summary.get("warning_rules")), None),
    ])

    metric_row([
        ("ObservaÃ§Ãµes de erro", integer(summary.get("error_observations")), None),
        ("ObservaÃ§Ãµes de alerta", integer(summary.get("warning_observations")), None),
        ("PerÃ­odos de referÃªncia", integer(metadata.get("reference_period_count")), None),
        ("Status", str(status).upper(), None),
    ])

    st.divider()
    checks = frame(report.get("checks", []))

    if not checks.empty:
        section("Resultado das regras", "ObservaÃ§Ãµes por regra de validaÃ§Ã£o")
        checks = checks.sort_values(
            ["severity", "observed"],
            ascending=[True, False],
        )
        chart_data = checks[checks["observed"] > 0].copy()

        if not chart_data.empty:
            chart_data["rule_label"] = (
                chart_data["rule_id"].astype(str)
                + " â€” "
                + chart_data["description"].astype(str)
            )
            bar_chart(
                chart_data,
                "rule_label",
                "observed",
                height=max(400, min(900, len(chart_data) * 34 + 100)),
                limit=30,
                color=RED,
            )
        else:
            st.success("Todas as regras foram aprovadas sem observaÃ§Ãµes.")

        table(checks, 650)

    coverage = report.get("coverage", {})
    if coverage:
        st.divider()
        section("Cobertura dos campos", "Disponibilidade de dados complementares")

        coverage_rows = []
        for name, values in coverage.items():
            coverage_rows.append({
                "Campo": name,
                "Presentes": values.get("present"),
                "Ausentes": values.get("missing"),
                "Cobertura (%)": values.get("coverage_pct"),
            })

        coverage_df = pd.DataFrame(coverage_rows)
        bar_chart(
            coverage_df,
            "Campo",
            "Cobertura (%)",
            height=340,
            limit=20,
            color=CYAN,
        )
        table(coverage_df, 260)

    with st.expander("Metadados do dataset"):
        st.json(metadata)

    with st.expander("ProveniÃªncia"):
        st.json(report.get("provenance", {}))

    st.caption(f"Processado em: {report.get('processed_at', 'N/D')}")


# ============================================================


# ============================================================
# PAGE: GEOGRAPHIC INTELLIGENCE
# ============================================================

def page_geography(report):
    title_block(
        "GRIDMIND / 06 — GEOGRAPHIC INTELLIGENCE",
        "Geografia da geração distribuída",
        "Distribuição territorial da potência instalada e concentração "
        "municipal observada no cadastro da ANEEL.",
    )

    states = frame(report.get("estados", []))
    municipalities = frame(report.get("municipios_top", []))

    if states.empty:
        empty_state("Não existem dados geográficos para os filtros selecionados.")
        return

    metric_row([
        ("Estados identificados", integer(report.get("total_estados")), None),
        ("Municípios com MMGD", integer(report.get("total_municipios_com_mmgd")), None),
        ("Potência instalada", f'{number(report.get("potencia_total_mw"), 2)} MW', None),
        ("Municípios no ranking", integer(len(municipalities)), None),
    ])

    st.divider()
    section(
        "Intensidade por estado",
        "Marcadores nos centroides aproximados das UFs. "
        "O tamanho representa a potência instalada.",
    )

    map_data = states.dropna(subset=["latitude", "longitude"]).copy()
    if not map_data.empty:
        map_data = clean_numeric(
            map_data,
            ["latitude", "longitude", "potencia_total_mw"],
        )
        max_power = max(float(map_data["potencia_total_mw"].max()), 0.001)
        marker_sizes = [
            8 + 25 * (max(float(value), 0) / max_power) ** 0.5
            for value in map_data["potencia_total_mw"]
        ]

        fig = go.Figure(go.Scattergeo(
            lat=map_data["latitude"],
            lon=map_data["longitude"],
            text=map_data["uf"],
            mode="markers+text",
            textposition="top center",
            marker={
                "size": marker_sizes,
                "color": map_data["potencia_total_mw"],
                "colorscale": "Viridis",
                "showscale": True,
                "colorbar": {"title": "MW"},
                "line": {"color": "#dce7df", "width": 0.7},
                "opacity": 0.88,
            },
            customdata=map_data[
                ["total_empreendimentos", "municipios", "participacao_percentual"]
            ],
            hovertemplate=(
                "<b>%{text}</b><br>"
                "Potência: %{marker.color:.2f} MW<br>"
                "Empreendimentos: %{customdata[0]:,.0f}<br>"
                "Municípios: %{customdata[1]:,.0f}<br>"
                "Participação nacional: %{customdata[2]:.2f}%"
                "<extra></extra>"
            ),
        ))
        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=620,
            margin={"l": 10, "r": 10, "t": 15, "b": 10},
            geo={
                "scope": "south america",
                "center": {"lat": -14, "lon": -53},
                "projection": {"type": "mercator", "scale": 2.6},
                "showland": True,
                "landcolor": "#17211b",
                "showocean": True,
                "oceancolor": "#090d0b",
                "showcountries": True,
                "countrycolor": "#53675a",
                "showsubunits": True,
                "subunitcolor": "#405347",
                "bgcolor": "rgba(0,0,0,0)",
                "lataxis": {"range": [-35, 7]},
                "lonaxis": {"range": [-75, -32]},
            },
        )
        st.plotly_chart(
            fig,
            width="stretch",
            config={"displayModeBar": False, "responsive": True},
        )
    else:
        st.warning("Não há UFs com coordenadas de referência disponíveis.")

    st.divider()
    left, right = st.columns(2, gap="large")

    with left:
        section("Ranking estadual", "Potência instalada (MW)")
        bar_chart(states, "uf", "potencia_total_mw", height=700, limit=27)

    with right:
        section("Participação estadual", "Participação na potência nacional (%)")
        bar_chart(
            states,
            "uf",
            "participacao_percentual",
            height=700,
            limit=27,
            color=CYAN,
        )

    st.divider()
    section(
        "Municípios com maior potência instalada",
        "Top 100 municípios identificados na base, respeitando os filtros globais.",
    )
    if not municipalities.empty:
        table(
            municipalities,
            620,
            rename={
                "uf": "UF",
                "municipio": "Município",
                "municipio_codigo": "Código IBGE",
                "total_empreendimentos": "Empreendimentos",
                "potencia_total_mw": "Potência (MW)",
            },
        )

    with st.expander("Metodologia e limitações geográficas"):
        st.json(report.get("metodologia", {}))
        st.caption(
            "O mapa utiliza centroides estaduais aproximados. "
            "Não representa a localização física dos empreendimentos. "
            "A base cadastral não fornece, nesta implementação, "
            "coordenadas geográficas validadas para cada instalação."
        )


# APPLICATION SHELL
# ============================================================

api = GridMindAPIClient(API_URL)

try:
    health = api.health()
    if health.get("status") != "ok":
        st.error("A API respondeu com estado inesperado.")
        st.stop()

    options = cached_filter_options(API_URL)

except GridMindAPIError as exc:
    st.error("NÃ£o foi possÃ­vel conectar Ã  GridMind API.")
    st.code(str(exc))
    st.info("Inicie a API antes do dashboard.")
    st.stop()


PAGES = [
    "VisÃ£o geral",
    "Mercado",
    "GeraÃ§Ã£o",
    "Consumo",
    "Geografia",
    "Evolucao temporal",
    "Anomalias",
    "Qualidade",
]

with st.sidebar:
    st.markdown(
        """
        <div style="padding:8px 0 15px;">
            <div class="gm-brand">âš¡ GRIDMIND</div>
            <div style="font-size:1.13rem;font-weight:800;line-height:1.25;margin-top:9px;">
                Energy<br>Intelligence
            </div>
            <div class="gm-sidebar-caption" style="margin-top:9px;">
                Brazil Â· Distributed Generation
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()
    st.markdown('<div class="gm-sidebar-caption">Workspace</div>', unsafe_allow_html=True)

    page = st.radio(
        "NavegaÃ§Ã£o",
        PAGES,
        label_visibility="collapsed",
    )

    st.divider()
    st.markdown('<div class="gm-sidebar-caption">Filtros globais</div>', unsafe_allow_html=True)

    selected_filters = {
        "ufs": st.multiselect(
            "Estado",
            options.get("ufs", []),
            placeholder="Todos os estados",
        ),
        "modalidades": st.multiselect(
            "Modalidade",
            options.get("modalidades", []),
            placeholder="Todas as modalidades",
        ),
        "classes_consumo": st.multiselect(
            "Classe de consumo",
            options.get("classes_consumo", []),
            placeholder="Todas as classes",
        ),
        "distribuidoras": st.multiselect(
            "Distribuidora",
            options.get("distribuidoras", []),
            placeholder="Todas as distribuidoras",
        ),
    }

    active_filters = sum(bool(values) for values in selected_filters.values())
    st.caption(f"{active_filters} dimensÃµes com filtros ativos")

    if st.button("Limpar filtros", use_container_width=True):
        for key in ("ufs", "modalidades", "classes_consumo", "distribuidoras"):
            st.session_state.pop(f"{key}", None)
        st.rerun()

    st.divider()
    st.markdown('<div class="gm-sidebar-caption">Fonte</div>', unsafe_allow_html=True)
    st.caption("ANEEL Â· Micro e MinigeraÃ§Ã£o DistribuÃ­da")
    st.caption("API")
    st.code(API_URL, language=None)

    if st.button("Atualizar dados", use_container_width=True):
        cached_filter_options.clear()
        cached_common_data.clear()
        cached_consumption_data.clear()
        cached_cross_data.clear()
        cached_outliers.clear()
        cached_geography.clear()
        st.session_state.pop("quality_report", None)
        st.rerun()

    st.divider()
    st.caption("Cache analÃ­tico Â· 5 minutos")
    st.caption("GridMind Â· Data platform")


# ============================================================
# ROUTING AND DATA LOADING
# ============================================================

if page == "Qualidade":
    page_quality(api)

elif page == "Geografia":
    try:
        with st.spinner("Consultando distribuição geográfica..."):
            geography = cached_geography(API_URL, selected_filters)
        page_geography(geography)
    except GridMindAPIError as exc:
        st.error("Falha ao carregar a análise geográfica.")
        st.code(str(exc))

elif page == "Evolucao temporal":
    try:
        with st.spinner("Consultando snapshots historicos..."):
            temporal = cached_temporal(API_URL)
        page_temporal(temporal)
    except GridMindAPIError as exc:
        st.error("Falha ao carregar a serie temporal.")
        st.code(str(exc))

elif page == "Anomalias":
    page_outliers(API_URL, selected_filters)

else:
    try:
        with st.spinner("Consultando indicadores analÃ­ticos..."):
            data = cached_common_data(API_URL, selected_filters)

        if page == "VisÃ£o geral":
            page_overview(data)

        elif page == "Mercado":
            cross = cached_cross_data(API_URL, selected_filters)
            page_market(data, cross)

        elif page == "GeraÃ§Ã£o":
            cross = cached_cross_data(API_URL, selected_filters)
            page_generation(data, cross)

        elif page == "Consumo":
            consumption = cached_consumption_data(API_URL, selected_filters)
            page_consumption(consumption)

    except GridMindAPIError as exc:
        st.error("Falha ao carregar os dados analÃ­ticos.")
        st.code(str(exc))
        st.info(
            "Verifique se a API estÃ¡ ativa e se o dataset Parquet "
            "foi processado."
        )


st.markdown(
    """
    <div class="gm-footer">
        GRIDMIND Â· ENERGY INTELLIGENCE Â· PUBLIC ANEEL DATA Â· BRAZIL
    </div>
    """,
    unsafe_allow_html=True,
)
