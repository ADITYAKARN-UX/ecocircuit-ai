"""
Shared UI theme, CSS styling, KPI cards, plain-English page headers,
insight callouts, Plotly chart styling, and CSV export helpers
for the EcoCircuit AI Sustainability Analytics Platform.
"""
import html
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

FOREST_PALETTE = [
    "#1B4332",
    "#2D6A4F",
    "#40916C",
    "#52B788",
    "#74C69D",
    "#95D5B2",
    "#B7E4C7",
    "#D8F3DC",
    "#4A6FA5",
]


def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #F7F9F6;
            color: #1F2933;
        }
        [data-testid="stSidebar"] {
            background-color: #1B4332;
            color: #F8F9F5;
        }
        [data-testid="stSidebar"] * {
            color: #F0F4F0 !important;
        }
        [data-testid="stSidebar"] .stSelectbox label,
        [data-testid="stSidebar"] .stMultiSelect label {
            color: #D8F3DC !important;
        }
        .eco-hero {
            background: #FFFFFF;
            border: 1px solid #DCE5DC;
            border-left: 5px solid #2D6A4F;
            border-radius: 12px;
            padding: 18px 22px;
            margin-bottom: 18px;
            box-shadow: 0 2px 6px rgba(27, 67, 50, 0.05);
        }
        .eco-hero-title {
            font-size: 1.75rem;
            font-weight: 700;
            color: #1B4332;
            margin: 0 0 4px 0;
        }
        .eco-hero-sub {
            font-size: 0.96rem;
            color: #4A5568;
            margin: 0;
            line-height: 1.45;
        }
        .eco-step-card {
            background: #FFFFFF;
            border: 1px solid #E2E8E2;
            border-radius: 10px;
            padding: 14px 16px;
            height: 100%;
            box-shadow: 0 1px 3px rgba(27, 67, 50, 0.04);
        }
        .eco-step-num {
            display: inline-block;
            background: #D8F3DC;
            color: #1B4332;
            font-weight: 700;
            font-size: 0.78rem;
            padding: 2px 9px;
            border-radius: 999px;
            margin-bottom: 6px;
        }
        .eco-step-title {
            font-weight: 700;
            color: #1B4332;
            font-size: 0.98rem;
            margin-bottom: 4px;
        }
        .eco-step-desc {
            font-size: 0.86rem;
            color: #52606D;
            line-height: 1.4;
        }
        .eco-card {
            background-color: #FFFFFF;
            border: 1px solid #E2E8E2;
            border-radius: 12px;
            padding: 16px 20px;
            box-shadow: 0 1px 4px rgba(27, 67, 50, 0.05);
            margin-bottom: 12px;
        }
        .eco-kpi-label {
            font-size: 0.78rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #52606D;
            margin-bottom: 4px;
        }
        .eco-kpi-value {
            font-size: 1.65rem;
            font-weight: 700;
            color: #1B4332;
            line-height: 1.2;
        }
        .eco-kpi-sub {
            font-size: 0.82rem;
            color: #2D6A4F;
            margin-top: 5px;
        }
        .eco-insight {
            background: #EFF7F1;
            border: 1px solid #CBE4D3;
            border-radius: 10px;
            padding: 14px 18px;
            margin: 10px 0 16px 0;
            color: #1B4332;
            font-size: 0.93rem;
            line-height: 1.5;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, plain_summary: str) -> None:
    """Render a clean, plain-English header card explaining what the page shows."""
    st.markdown(
        f"""
        <div class="eco-hero">
            <div class="eco-hero-title">{html.escape(title)}</div>
            <p class="eco-hero-sub">{html.escape(plain_summary)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_insight_box(title: str, body: str) -> None:
    """Render a human-readable takeaway callout box."""
    st.markdown(
        f"""
        <div class="eco-insight">
            <strong>{html.escape(title)}:</strong> {html.escape(body)}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, subtitle: str = "") -> None:
    sub_html = f'<div class="eco-kpi-sub">{html.escape(subtitle)}</div>' if subtitle else ""
    st.markdown(
        f"""
        <div class="eco-card">
            <div class="eco-kpi-label">{html.escape(label)}</div>
            <div class="eco-kpi-value">{html.escape(value)}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def style_plotly(fig: go.Figure, title: str = "") -> go.Figure:
    fig.update_layout(
        title=dict(text=title, font=dict(size=15, color="#1F2933")),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(color="#1F2933", family="sans-serif"),
        margin=dict(l=20, r=20, t=48, b=30),
        legend=dict(orientation="h", yanchor="bottom", y=-0.24, xanchor="left", x=0),
    )
    fig.update_xaxes(showgrid=False, linecolor="#D5DDD5")
    fig.update_yaxes(gridcolor="#EEF2EE", linecolor="#D5DDD5")
    return fig


def render_csv_download(df: pd.DataFrame, filename: str, label: str = "Download CSV Report") -> None:
    if df is not None and not df.empty:
        csv_bytes = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label=label,
            data=csv_bytes,
            file_name=filename,
            mime="text/csv",
        )


def render_empty_state(message: str = "No records found in PostgreSQL for the selected filters.") -> None:
    st.info(f"No data to display: {message}")
