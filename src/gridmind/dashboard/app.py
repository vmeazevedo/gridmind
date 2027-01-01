from __future__ import annotations

import os

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from gridmind.dashboard.client import GridMindAPIClient, GridMindAPIError


st.set_page_config(
    page_title="GridMind | Energy Intelligence",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

API_URL = os.getenv("GRIDMIND_API_URL", "http://127.0.0.1:8000")
GREEN = "#00ff41"
TEXT = "#edf5ef"


st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');

.stApp {
    background: radial-gradient(ellipse at 15% 0%, #102016 0%, #090c0a 38%);
    color: #edf5ef;
}
.block-container {max-width: 1600px; padding-top: 2rem; padding-bottom: 4rem;}
[data-testid="stSidebar"] {background: #0c110e; border-right: 1px solid #253329;}
h1,h2,h3 {font-family: Manrope,sans-serif; letter-spacing: -0.04em;}
.stApp h1 {
    color: #f1f8f2 !important;
    font-weight: 800 !important;
    line-height: 1.2 !important;
    overflow: visible !important;
}
[data-testid="stMetric"] {
    background: linear-gradient(145deg,#151d17,#101511);
    border: 1px solid #29382d;
    border-radius: 12px;
    padding: 18px;
    min-height: 115px;
}
[data-testid="stMetricLabel"] p {color:#a2b0a5 !important;}
[data-testid="stMetricValue"] {
    color:#f1f8f2 !important;
    font-family:'DM Mono',monospace;
}
.gm-eyebrow {
    color:#00ff41; font-family:'DM Mono',monospace;
    font-size:.72rem; letter-spacing:.16em; margin-bottom:.4rem;
}
.gm-subtitle {color:#a1afa5; font-size:.95rem; margin-top:-.5rem;}
.gm-footer {
    color:#66746a; font-family:'DM Mono',monospace;
    font-size:.72rem; border-top:1px solid #253329;
    padding-top:1.2rem; margin-top:3rem;
}
hr {border-color:#253329;}
</style>
""", unsafe_allow_html=True)


@st.cache_data(ttl=300, show_spinner=False)
def load_data(base_url, filters):
    api = GridMindAPIClient(base_url)
    return {
        "national": api.national_summary(filters),
        "states": api.states(filters),
        "modalities": api.modalities(filters),
        "sources": api.energy_sources(filters),
        "distributors": api.distributors(filters),
        "concentration": api.market_concentration(filters),
    }


def fmt_int(value):
    return f"{int(value):,}".replace(",", ".")


def fmt_num(value, digits=2):
    result = f"{float(value):,.{digits}f}"
    return result.replace(",", "X").replace(".", ",").replace("X", ".")


def frame(data):
    if data is None:
        return pd.DataFrame()
    if isinstance(data, pd.DataFrame):
        return data.copy()
    return pd.DataFrame(data)


def bar_chart(data, label, value, title, height=None, limit=None):
    df = frame(data)
    if df.empty:
        st.info("Sem dados disponíveis.")
        return

    df[value] = pd.to_numeric(df[value], errors="coerce")
    df = df.dropna(subset=[label, value])
    df = df.sort_values(value, ascending=False)

    if limit:
        df = df.head(limit)

    df = df.iloc[::-1]
    labels = df[label].astype(str).tolist()
    values = df[value].astype(float).tolist()
    texts = [f"{fmt_num(v)} MW" for v in values]

    fig = go.Figure(go.Bar(
        x=values,
        y=labels,
        orientation="h",
        marker_color=GREEN,
        text=texts,
        textposition="outside",
        textfont={"size": 11, "color": TEXT},
        cliponaxis=False,
        customdata=texts,
        hovertemplate="<b>%{y}</b><br>%{customdata}<extra></extra>",
    ))

    fig.update_layout(
        template="plotly_dark",
        title={"text": title, "font": {"size": 17, "color": TEXT}},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=height or max(350, len(df) * 38 + 100),
        margin={"l": 12, "r": 115, "t": 65, "b": 35},
        font={"family": "Manrope,sans-serif", "color": TEXT},
        showlegend=False,
        bargap=0.36,
        xaxis={
            "showgrid": True,
            "gridcolor": "#26332a",
            "showticklabels": False,
            "title": "Potência instalada (MW)",
        },
        yaxis={
            "showgrid": False,
            "automargin": True,
            "tickfont": {"size": 11, "color": "#d8e3da"},
        },
        hoverlabel={"bgcolor": "#17231a", "bordercolor": GREEN},
    )

    st.plotly_chart(
        fig,
        width="stretch",
        config={"displayModeBar": False, "responsive": True},
    )


def show_table(data, height=440):
    df = frame(data)
    if df.empty:
        st.info("Sem registros.")
        return

    config = {
        "uf": st.column_config.TextColumn("Estado"),
        "modalidade": st.column_config.TextColumn("Modalidade"),
        "fonte_geracao": st.column_config.TextColumn("Fonte de geração"),
        "distribuidora_nome": st.column_config.TextColumn("Distribuidora"),
        "distribuidora_codigo": st.column_config.TextColumn("Código"),
        "total_empreendimentos": st.column_config.NumberColumn(
            "Empreendimentos", format="%d"
        ),
        "potencia_total_mw": st.column_config.NumberColumn(
            "Potência (MW)", format="%.2f"
        ),
        "potencia_media_kw": st.column_config.NumberColumn(
            "Média (kW)", format="%.2f"
        ),
        "participacao_percentual": st.column_config.NumberColumn(
            "Participação (%)", format="%.2f"
        ),
    }
    st.dataframe(
        df,
        column_config=config,
        hide_index=True,
        width="stretch",
        height=height,
    )


def page_overview(data):
    st.markdown('<div class="gm-eyebrow">ENERGY INTELLIGENCE / 01</div>', unsafe_allow_html=True)
    st.title("Panorama da Gera\u00e7\u00e3o Distribu\u00edda no Brasil")
    st.markdown('<div class="gm-subtitle">Panorama da micro e minigeração distribuída no Brasil.</div>', unsafe_allow_html=True)

    n = data["national"]
    st.markdown("#### Indicadores nacionais")

    a, b, c = st.columns(3)
    a.metric("Empreendimentos", fmt_int(n["total_empreendimentos"]))
    b.metric("Potência instalada", f'{fmt_num(n["potencia_total_mw"])} MW')
    c.metric("Potência média", f'{fmt_num(n["potencia_media_kw"])} kW')

    a, b, c = st.columns(3)
    a.metric("Municípios", fmt_int(n["municipios"]))
    b.metric("Estados", fmt_int(n["estados"]))
    c.metric("Distribuidoras", fmt_int(n["distribuidoras"]))

    st.divider()

    left, right = st.columns([1.2, 1])
    with left:
        bar_chart(data["states"], "uf", "potencia_total_mw",
                  "Potência instalada por estado", height=720, limit=27)
    with right:
        bar_chart(data["modalities"], "modalidade", "potencia_total_mw",
                  "Potência por modalidade", height=480)

        m = data["concentration"]
        st.markdown("#### Concentração de mercado")
        x, y, z = st.columns(3)
        x.metric("CR4", f'{fmt_num(m["cr4_percentual"])}%')
        y.metric("CR10", f'{fmt_num(m["cr10_percentual"])}%')
        z.metric("HHI", fmt_num(m["hhi"], 0))

    st.divider()
    st.markdown("#### Dados por estado")
    states = frame(data["states"]).sort_values("potencia_total_mw", ascending=False)
    show_table(states)


def page_market(data):
    st.markdown('<div class="gm-eyebrow">MARKET INTELLIGENCE / 02</div>', unsafe_allow_html=True)
    st.title("Mercado e distribuidoras")
    st.markdown('<div class="gm-subtitle">Estrutura competitiva e concentração do mercado.</div>', unsafe_allow_html=True)

    m = data["concentration"]
    a, b, c = st.columns(3)
    a.metric("CR4", f'{fmt_num(m["cr4_percentual"])}%')
    b.metric("CR10", f'{fmt_num(m["cr10_percentual"])}%')
    c.metric("HHI", fmt_num(m["hhi"], 0))

    st.caption("CR4 e CR10 representam a participação conjunta das maiores distribuidoras. HHI mede a concentração do mercado.")
    st.divider()

    distributors = frame(data["distributors"])
    bar_chart(distributors, "distribuidora_nome", "potencia_total_mw",
              "Ranking de distribuidoras por potência instalada",
              height=1050, limit=30)

    st.markdown("#### Base completa de distribuidoras")
    if not distributors.empty:
        show_table(distributors.sort_values("potencia_total_mw", ascending=False), 600)

    ranking = frame(m.get("ranking", []))
    if not ranking.empty:
        st.markdown("#### Participação das maiores distribuidoras")
        show_table(ranking)


def page_generation(data):
    st.markdown('<div class="gm-eyebrow">GENERATION INTELLIGENCE / 03</div>', unsafe_allow_html=True)
    st.title("Perfil da geração")
    st.markdown('<div class="gm-subtitle">Composição tecnológica da geração distribuída.</div>', unsafe_allow_html=True)

    modalities = frame(data["modalities"])
    sources = frame(data["sources"])

    bar_chart(modalities, "modalidade", "potencia_total_mw",
              "Potência instalada por modalidade", height=500)

    st.markdown("#### Detalhamento por modalidade")
    show_table(modalities.sort_values("potencia_total_mw", ascending=False))

    st.divider()
    bar_chart(sources, "fonte_geracao", "potencia_total_mw",
              "Potência instalada por fonte de geração", height=900)

    st.markdown("#### Detalhamento por fonte")
    show_table(sources.sort_values("potencia_total_mw", ascending=False))


def page_quality(api):
    st.markdown('<div class="gm-eyebrow">DATA QUALITY / 04</div>', unsafe_allow_html=True)
    st.title("Qualidade dos dados")
    st.markdown('<div class="gm-subtitle">Confiabilidade, consistência e cobertura da base.</div>', unsafe_allow_html=True)

    st.info("A avaliação executa verificações diretamente sobre o dataset e é acionada manualmente.")

    if st.button("Executar avaliação de qualidade", type="primary"):
        try:
            with st.spinner("Executando verificações..."):
                st.session_state["quality_report"] = api.quality()
                st.session_state.pop("quality_error", None)
        except GridMindAPIError as exc:
            st.session_state["quality_error"] = str(exc)

    if st.session_state.get("quality_error"):
        st.error(st.session_state["quality_error"])

    report = st.session_state.get("quality_report")
    if not report:
        st.caption("Nenhuma avaliação executada nesta sessão.")
        return

    summary = report.get("summary", {})
    status = summary.get("status", "unknown")
    labels = {
        "passed": "APROVADO",
        "warning": "ATENÇÃO",
        "failed": "FALHAS ENCONTRADAS",
    }

    if status == "passed":
        st.success(labels[status])
    elif status == "warning":
        st.warning(labels[status])
    else:
        st.error(labels.get(status, status))

    a, b, c, d = st.columns(4)
    a.metric("Regras avaliadas", fmt_int(summary.get("total_checks", 0)))
    b.metric("Regras com erro", fmt_int(summary.get("error_rules", 0)))
    c.metric("Regras com alerta", fmt_int(summary.get("warning_rules", 0)))
    d.metric("Observações com erro", fmt_int(summary.get("error_observations", 0)))

    st.divider()
    st.markdown("#### Resultado por regra")
    show_table(report.get("checks", []), 600)

    with st.expander("Cobertura do dataset"):
        st.json(report.get("coverage", {}))

    with st.expander("Proveniência e metadados"):
        st.json(report.get("provenance", {}))

    st.caption(f'Processado em: {report.get("processed_at", "N/D")}')


# Navegação
api = GridMindAPIClient(API_URL)

try:
    filter_options = api.filter_options()
except GridMindAPIError as exc:
    st.error("N?o foi poss?vel carregar as op??es dos filtros.")
    st.code(str(exc))
    st.stop()


with st.sidebar:
    st.markdown("""
    <div style="padding:12px 0;">
      <div style="font-family:'DM Mono',monospace;color:#00ff41;letter-spacing:.16em;">⚡ GRIDMIND</div>
      <div style="font-size:1.15rem;font-weight:800;">BRAZILIAN DISTRIBUTED GENERATION INTELLIGENCE</div>
      <div style="font-size:.7rem;color:#89968d;">BRAZILIAN GD / MMGD DATA PLATFORM</div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()
    page = st.radio(
        "NAVEGAÇÃO",
        ["Visão geral", "Mercado", "Geração", "Qualidade"],
    )
    st.divider()
    st.markdown("**FILTROS GLOBAIS**")
    selected_filters = {
        "ufs": st.multiselect("Estado (UF)", filter_options.get("ufs", [])),
        "modalidades": st.multiselect(
            "Modalidade", filter_options.get("modalidades", [])
        ),
        "classes_consumo": st.multiselect(
            "Classe de consumo", filter_options.get("classes_consumo", [])
        ),
        "distribuidoras": st.multiselect(
            "Distribuidora", filter_options.get("distribuidoras", [])
        ),
    }

    st.divider()
    st.caption("FONTE DE DADOS")
    st.caption("ANEEL · Micro e Minigeração Distribuída")
    st.caption("API")
    st.code(API_URL, language=None)

    if st.button("Atualizar dados", use_container_width=True):
        load_data.clear()
        st.session_state.pop("quality_report", None)
        st.rerun()

    st.divider()
    st.caption("Cache analítico: 5 minutos")


api = GridMindAPIClient(API_URL)

try:
    health = api.health()
    if health.get("status") != "ok":
        st.error("A API respondeu com estado inesperado.")
        st.stop()
    data = load_data(API_URL, selected_filters)
except GridMindAPIError as exc:
    st.error("Não foi possível conectar à GridMind API.")
    st.code(str(exc))
    st.info("Inicie a API com: python -m uvicorn gridmind.api.app:app --reload")
    st.stop()


if page == "Visão geral":
    page_overview(data)
elif page == "Mercado":
    page_market(data)
elif page == "Geração":
    page_generation(data)
elif page == "Qualidade":
    page_quality(api)


st.markdown("""
<div class="gm-footer">
GRIDMIND · OPEN SOURCE ENERGY INTELLIGENCE · DADOS PÚBLICOS ANEEL · BRASIL
</div>
""", unsafe_allow_html=True)
