from pathlib import Path

import duckdb
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from config.settings import settings

st.set_page_config(
    page_title="Argentina Macro | ELT Warehouse",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Dark-mode financial UI palette
INDIGO = "#7C6FF7"
TEAL = "#38BDF8"
MINT = "#34D399"
CORAL = "#F87171"
TEXT_PRIMARY = "#F1F5F9"
TEXT_MUTED = "#94A3B8"
GRID_DARK = "#1E293B"


def inject_dark_css() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        html, body, [class*="css"] {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            color: #F1F5F9;
        }

        .stApp {
            background-color: #0B0F19;
        }

        header[data-testid="stHeader"] {
            background-color: #0B0F19;
        }

        .block-container {
            padding-top: 2.4rem;
            padding-bottom: 2rem;
            max-width: 1440px;
        }

        /* Card containers */
        .q-card {
            background: #131826;
            border: 1px solid #1E293B;
            border-radius: 16px;
            padding: 1.25rem 1.4rem;
            box-shadow: 0 4px 18px rgba(0, 0, 0, 0.25);
            margin-bottom: 1rem;
        }

        .q-card-title {
            font-size: 1.05rem;
            font-weight: 600;
            color: #F8FAFC;
            margin: 0;
        }

        .q-card-sub {
            font-size: 0.8rem;
            color: #94A3B8;
            margin-top: 0.15rem;
            margin-bottom: 0.9rem;
        }

        /* Left panel (Accounts style) */
        .q-section-label {
            font-size: 0.72rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: #64748B;
            margin-top: 1rem;
            margin-bottom: 0.45rem;
            padding-top: 0.75rem;
            border-top: 1px solid #1E293B;
        }

        .q-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0.38rem 0;
            font-size: 0.88rem;
        }

        .q-row-label {
            color: #CBD5E1;
            font-weight: 400;
        }

        .q-row-val {
            color: #F8FAFC;
            font-weight: 600;
            font-variant-numeric: tabular-nums;
        }

        .q-hero-row {
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            padding: 0.65rem 0 0.2rem 0;
        }

        .q-hero-label {
            font-size: 0.92rem;
            font-weight: 600;
            color: #E2E8F0;
        }

        .q-hero-val {
            font-size: 1.3rem;
            font-weight: 700;
            color: #7C6FF7;
            font-variant-numeric: tabular-nums;
        }

        /* Mini tiles (Brecha cards) */
        .q-tile {
            background: #0F1422;
            border: 1px solid #1E293B;
            border-radius: 12px;
            padding: 0.8rem 0.95rem;
            margin-bottom: 0.65rem;
        }

        .q-tile-title {
            font-size: 0.78rem;
            font-weight: 500;
            color: #94A3B8;
            margin-bottom: 0.2rem;
        }

        .q-tile-val {
            font-size: 1.2rem;
            font-weight: 700;
            color: #F8FAFC;
            margin-bottom: 0.5rem;
        }

        .q-bar-bg {
            width: 100%;
            height: 7px;
            background: #1E293B;
            border-radius: 999px;
            overflow: hidden;
        }

        .q-bar-fill {
            height: 100%;
            border-radius: 999px;
        }

        .q-badge {
            display: inline-block;
            background: rgba(124, 111, 247, 0.16);
            color: #A5B4FC;
            font-size: 0.74rem;
            font-weight: 600;
            padding: 0.2rem 0.6rem;
            border-radius: 999px;
            border: 1px solid rgba(124, 111, 247, 0.3);
        }

        /* Streamlit bordered containers styled as dark cards */
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background-color: #131826;
            border: 1px solid #1E293B !important;
            border-radius: 16px !important;
            padding: 0.85rem 1.1rem !important;
            box-shadow: 0 4px 18px rgba(0, 0, 0, 0.25);
        }

        /* Radio buttons & widget labels in dark mode */
        div[data-testid="stRadio"] label p {
            color: #CBD5E1 !important;
            font-size: 0.85rem !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(ttl=300)
def load_gold_tables(db_path: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    with duckdb.connect(db_path, read_only=True) as conn:
        macro_daily = conn.execute("SELECT * FROM gold.fct_macro_daily ORDER BY date_day").df()
        macro_monthly = conn.execute(
            "SELECT * FROM gold.mart_macro_monthly ORDER BY month_start"
        ).df()
        fx_daily = conn.execute(
            """
            SELECT f.*, d.display_name, d.market_category
            FROM gold.fct_fx_daily f
            JOIN gold.dim_fx_type d ON f.fx_type = d.fx_type
            ORDER BY f.date_day
            """
        ).df()
    return macro_daily, macro_monthly, fx_daily


def latest_non_null(series: pd.Series) -> float | None:
    clean = series.dropna()
    return float(clean.iloc[-1]) if not clean.empty else None


def fmt_ars(val: float | None) -> str:
    return f"${val:,.2f}" if val is not None else "N/A"


def fmt_pct(val: float | None) -> str:
    return f"{val:.1f}%" if val is not None else "N/A"


def style_plotly(fig: go.Figure, height: int = 280) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=24, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color=TEXT_PRIMARY, size=12),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            bgcolor="rgba(0,0,0,0)",
            font=dict(color=TEXT_MUTED, size=11),
        ),
        xaxis=dict(showgrid=False, linecolor=GRID_DARK, tickfont=dict(color=TEXT_MUTED)),
        yaxis=dict(
            gridcolor=GRID_DARK,
            zerolinecolor="#334155",
            tickfont=dict(color=TEXT_MUTED),
        ),
        hovermode="x unified",
        hoverlabel=dict(bgcolor="#1E293B", bordercolor="#334155", font_color=TEXT_PRIMARY),
    )
    return fig


def render_accounts_panel(
    macro_daily: pd.DataFrame,
    macro_monthly: pd.DataFrame,
) -> None:
    latest_date = pd.to_datetime(macro_daily["date_day"]).max().strftime("%d %b %Y")
    oficial = latest_non_null(macro_daily["usd_oficial"])
    blue = latest_non_null(macro_daily["usd_blue"])
    mep = latest_non_null(macro_daily["usd_mep"])
    ccl = latest_non_null(macro_daily["usd_ccl"])
    reservas = latest_non_null(macro_daily["reservas_internacionales_musd"])
    base_mon = latest_non_null(macro_daily["base_monetaria_mars"])
    badlar = latest_non_null(macro_daily["tasa_badlar_tna"])
    risk = latest_non_null(macro_daily["country_risk_bps"])
    infl_mom = latest_non_null(macro_monthly["inflation_mom_pct"])
    infl_yoy = latest_non_null(macro_monthly["inflation_yoy_pct"])

    res_str = f"US$ {reservas:,.0f}M" if reservas is not None else "N/A"
    base_str = f"$ {base_mon / 1_000_000:,.2f}B" if base_mon is not None else "N/A"
    risk_str = f"{risk:,.0f} bps" if risk is not None else "N/A"

    def _row(label: str, val: str) -> str:
        return (
            f'<div class="q-row">'
            f'<span class="q-row-label">{label}</span>'
            f'<span class="q-row-val">{val}</span>'
            f"</div>"
        )

    html = "".join(
        [
            '<div class="q-card">',
            '<div style="display:flex;justify-content:space-between;align-items:center;">',
            '<p class="q-card-title">Indicadores</p>',
            f'<span class="q-badge">{latest_date}</span>',
            "</div>",
            '<div class="q-hero-row">',
            '<span class="q-hero-label">Dólar Blue</span>',
            f'<span class="q-hero-val">{fmt_ars(blue)}</span>',
            "</div>",
            '<div class="q-section-label">Mercado Cambiario</div>',
            _row("Dólar Oficial", fmt_ars(oficial)),
            _row("Dólar MEP (Bolsa)", fmt_ars(mep)),
            _row("Dólar CCL", fmt_ars(ccl)),
            '<div class="q-section-label">BCRA &amp; Monetario</div>',
            _row("Reservas Brutas", res_str),
            _row("Base Monetaria", base_str),
            _row("Tasa BADLAR TNA", fmt_pct(badlar)),
            '<div class="q-section-label">Precios &amp; Riesgo</div>',
            _row("Inflación Mensual", fmt_pct(infl_mom)),
            _row("Inflación Interanual", fmt_pct(infl_yoy)),
            _row("Riesgo País (EMBI+)", risk_str),
            "</div>",
        ]
    )
    st.markdown(html, unsafe_allow_html=True)


def render_gap_tile(title: str, value: float | None, color: str) -> None:
    pct = max(0.0, min(100.0, value if value is not None else 0.0))
    val_str = fmt_pct(value)
    html = "".join(
        [
            '<div class="q-tile">',
            f'<div class="q-tile-title">{title}</div>',
            f'<div class="q-tile-val">{val_str}</div>',
            '<div class="q-bar-bg">',
            f'<div class="q-bar-fill" style="width:{pct:.0f}%;background:{color};"></div>',
            "</div>",
            "</div>",
        ]
    )
    st.markdown(html, unsafe_allow_html=True)


def main() -> None:
    inject_dark_css()

    db_path = settings.resolved_duckdb_path
    if not Path(db_path).exists():
        st.error(
            f"Warehouse not found at `{db_path}`. "
            "Run `python -m src.pipeline` first to populate it."
        )
        st.stop()

    macro_daily, macro_monthly, fx_daily = load_gold_tables(str(db_path))

    # Top bar: title + year filter
    min_year = int(pd.to_datetime(macro_daily["date_day"]).dt.year.min())
    max_year = int(pd.to_datetime(macro_daily["date_day"]).dt.year.max())

    h_left, h_right = st.columns([2.2, 1.2], vertical_alignment="center")
    with h_left:
        st.markdown(
            '<h2 style="margin:0;font-weight:700;color:#F8FAFC;letter-spacing:-0.02em;">'
            "Argentina Macro Overview</h2>"
            '<p style="margin:0.2rem 0 0 0;font-size:0.84rem;color:#94A3B8;">'
            "BCRA API v4.0 · INDEC · ArgentinaDatos → Bronze Parquet → DuckDB → dbt Gold</p>",
            unsafe_allow_html=True,
        )
    with h_right:
        year_range = st.slider(
            "Período",
            min_value=min_year,
            max_value=max_year,
            value=(max(min_year, max_year - 3), max_year),
            label_visibility="collapsed",
        )

    daily_f = macro_daily[
        pd.to_datetime(macro_daily["date_day"]).dt.year.between(year_range[0], year_range[1])
    ]
    monthly_f = macro_monthly[macro_monthly["year"].between(year_range[0], year_range[1])]
    fx_f = fx_daily[
        pd.to_datetime(fx_daily["date_day"]).dt.year.between(year_range[0], year_range[1])
    ]

    # 2-column layout: Left Accounts Panel + Right Analytics Workspace
    col_nav, col_main = st.columns([1.0, 2.7], gap="medium")

    with col_nav:
        render_accounts_panel(macro_daily, macro_monthly)

    with col_main:
        # 1. Top Hero Card: Mercado Cambiario & Brechas
        with st.container(border=True):
            top_l, top_r = st.columns([2.2, 1.0], gap="medium")
            with top_l:
                st.markdown(
                    '<p class="q-card-title">Mercado Cambiario &amp; Brecha</p>'
                    f'<p class="q-card-sub">Cotización diaria de venta (ARS / USD) · '
                    f"{year_range[0]}–{year_range[1]}</p>",
                    unsafe_allow_html=True,
                )
                default_fx = [
                    x
                    for x in ["Dólar Oficial", "Dólar Blue", "Dólar MEP (Bolsa)", "Dólar CCL"]
                    if x in fx_f["display_name"].unique()
                ]
                selected_types = st.multiselect(
                    "Mercados",
                    options=sorted(fx_f["display_name"].unique().tolist()),
                    default=default_fx,
                    label_visibility="collapsed",
                )
                color_map = {
                    "Dólar Oficial": TEAL,
                    "Dólar Blue": INDIGO,
                    "Dólar MEP (Bolsa)": MINT,
                    "Dólar CCL": "#94A3B8",
                }
                fig_fx = go.Figure()
                for fx_name in selected_types:
                    sub = fx_f[fx_f["display_name"] == fx_name]
                    fig_fx.add_trace(
                        go.Scatter(
                            x=sub["date_day"],
                            y=sub["sell_rate"],
                            name=fx_name,
                            mode="lines",
                            line=dict(width=2.2, color=color_map.get(fx_name)),
                        )
                    )
                st.plotly_chart(style_plotly(fig_fx, height=270), use_container_width=True)

            with top_r:
                st.markdown(
                    '<p class="q-card-title" style="margin-bottom:0.75rem;">Brecha vs Oficial</p>',
                    unsafe_allow_html=True,
                )
                render_gap_tile(
                    "Brecha Blue",
                    latest_non_null(macro_daily["brecha_blue_pct"]),
                    INDIGO,
                )
                render_gap_tile(
                    "Brecha MEP",
                    latest_non_null(macro_daily["brecha_mep_pct"]),
                    TEAL,
                )
                render_gap_tile(
                    "Brecha CCL",
                    latest_non_null(macro_daily["brecha_ccl_pct"]),
                    MINT,
                )

        # 2. Bottom 2-column cards
        bot_l, bot_r = st.columns(2, gap="medium")

        with bot_l:
            with st.container(border=True):
                st.markdown(
                    '<p class="q-card-title">Inflación vs Devaluación</p>'
                    '<p class="q-card-sub">Variación mensual (%) — IPC INDEC vs Dólar Oficial</p>',
                    unsafe_allow_html=True,
                )
                view_infl = st.radio(
                    "Vista inflación",
                    ["IPC vs Devaluación", "Tasa Real Mensual"],
                    horizontal=True,
                    label_visibility="collapsed",
                )
                if view_infl == "IPC vs Devaluación":
                    fig_inf = go.Figure()
                    fig_inf.add_trace(
                        go.Bar(
                            x=monthly_f["month_start"],
                            y=monthly_f["inflation_mom_pct"],
                            name="Inflación (%)",
                            marker_color=INDIGO,
                            opacity=0.88,
                        )
                    )
                    fig_inf.add_trace(
                        go.Scatter(
                            x=monthly_f["month_start"],
                            y=monthly_f["devaluation_oficial_mom_pct"],
                            name="Devaluación Oficial (%)",
                            mode="lines+markers",
                            line=dict(color=TEAL, width=2.2),
                            marker=dict(size=5),
                        )
                    )
                    st.plotly_chart(style_plotly(fig_inf, height=260), use_container_width=True)
                else:
                    real_df = monthly_f.dropna(subset=["real_monthly_rate_pct"])
                    bar_colors = [
                        MINT if v >= 0 else CORAL for v in real_df["real_monthly_rate_pct"]
                    ]
                    fig_real = go.Figure(
                        go.Bar(
                            x=real_df["month_start"],
                            y=real_df["real_monthly_rate_pct"],
                            name="Tasa Real (%)",
                            marker_color=bar_colors,
                        )
                    )
                    st.plotly_chart(style_plotly(fig_real, height=260), use_container_width=True)

        with bot_r:
            with st.container(border=True):
                st.markdown(
                    '<p class="q-card-title">BCRA &amp; Riesgo País</p>'
                    '<p class="q-card-sub">Reservas Internacionales (M USD) y EMBI+ (bps)</p>',
                    unsafe_allow_html=True,
                )
                view_bcra = st.radio(
                    "Vista BCRA",
                    ["Reservas BCRA", "Riesgo País (EMBI+)"],
                    horizontal=True,
                    label_visibility="collapsed",
                )
                if view_bcra == "Reservas BCRA":
                    res_df = daily_f.dropna(subset=["reservas_internacionales_musd"])
                    fig_res = go.Figure(
                        go.Scatter(
                            x=res_df["date_day"],
                            y=res_df["reservas_internacionales_musd"],
                            name="Reservas (M USD)",
                            mode="lines",
                            fill="tozeroy",
                            line=dict(color=MINT, width=2.2),
                            fillcolor="rgba(52, 211, 153, 0.18)",
                        )
                    )
                    st.plotly_chart(style_plotly(fig_res, height=260), use_container_width=True)
                else:
                    risk_df = daily_f.dropna(subset=["country_risk_bps"])
                    fig_risk = go.Figure(
                        go.Scatter(
                            x=risk_df["date_day"],
                            y=risk_df["country_risk_bps"],
                            name="Riesgo País (bps)",
                            mode="lines",
                            line=dict(color=INDIGO, width=2.2),
                        )
                    )
                    st.plotly_chart(style_plotly(fig_risk, height=260), use_container_width=True)

    with st.expander("🔍 Explorar tabla Gold (`gold.mart_macro_monthly`)"):
        st.dataframe(
            monthly_f.sort_values("month_start", ascending=False),
            use_container_width=True,
        )


if __name__ == "__main__":
    main()
