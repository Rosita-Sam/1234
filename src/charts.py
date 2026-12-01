
"""

Standardized Plotly Visualization Builders for EFIH vs. FWRY Financial Analytics.
Transparent inner canvas (revealing the 62% light-gray rounded cards), 3D-styled rounded bars,
Combo Charts, Area Charts, Donut/Pie Charts, and Interactive 3D Trajectory Plots.
"""
from typing import Dict
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.financial_metrics import COMPANY_COLORS

FONT_FAMILY = "Inter, -apple-system, BlinkMacSystemFont, sans-serif"
# Fully transparent inner backgrounds so the 62% translucent light-gray card shows directly behind charts
PLOT_BG = "rgba(0, 0, 0, 0)"
PAPER_BG = "rgba(0, 0, 0, 0)"
NAVY_TEXT = "#0B192C"


def apply_standard_layout(fig: go.Figure, title: str, yaxis_title: str = "", height: int = 400) -> go.Figure:
    """Apply fully transparent inner background and crisp dark navy typography."""
    fig.update_layout(
        title=dict(
            text=f"<b>{title}</b>",
            font=dict(size=15, family=FONT_FAMILY, color=NAVY_TEXT),
            x=0.02,
            xanchor="left",
        ),
        font=dict(family=FONT_FAMILY, size=12, color=NAVY_TEXT),
        plot_bgcolor=PLOT_BG,
        paper_bgcolor=PAPER_BG,
        height=height,
        margin=dict(l=48, r=28, t=58, b=44),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            bgcolor="rgba(255, 255, 255, 0.45)",
            bordercolor="rgba(11, 25, 44, 0.15)",
            borderwidth=1,
            font=dict(color=NAVY_TEXT, size=11),
        ),
        hovermode="x unified",
        transition=dict(duration=750, easing="cubic-in-out"),
    )
    fig.update_xaxes(
        showgrid=False,
        linecolor="#475569",
        tickfont=dict(color=NAVY_TEXT),
        title_font=dict(color=NAVY_TEXT),
    )
    fig.update_yaxes(
        title_text=yaxis_title,
        showgrid=True,
        gridcolor="rgba(11, 25, 44, 0.14)",
        zeroline=True,
        zerolinecolor="#475569",
        tickfont=dict(color=NAVY_TEXT),
        title_font=dict(color=NAVY_TEXT),
    )
    return fig


def grouped_bar_comparison(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    title: str,
    yaxis_title: str,
    value_format: str = ",.1f",
    height: int = 400,
) -> go.Figure:
    """3D-styled rounded grouped bar chart comparing EFIH (Red) vs. FWRY (Yellow)."""
    fig = go.Figure()
    for comp in ["EFIH", "FWRY"]:
        sub = df[df["company"] == comp]
        if sub.empty:
            continue
        fig.add_trace(
            go.Bar(
                x=sub[x_col].astype(str),
                y=sub[y_col],
                name=comp,
                text=sub[y_col].apply(lambda v: f"{v:,.1f}" if pd.notna(v) else ""),
                textposition="outside",
                textfont=dict(size=10, color=NAVY_TEXT),
                marker=dict(
                    color=COMPANY_COLORS[comp],
                    line=dict(color="#0B192C", width=1.4),
                    opacity=0.94,
                    cornerradius=8,
                ),
                hovertemplate=f"<b>{comp}</b><br>{x_col}: %{{x}}<br>{yaxis_title}: %{{y:{value_format}}}<extra></extra>",
            )
        )
    fig.update_layout(barmode="group", bargap=0.24, bargroupgap=0.10)
    return apply_standard_layout(fig, title=title, yaxis_title=yaxis_title, height=height)


def area_trend_comparison(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    title: str,
    yaxis_title: str,
    value_format: str = ",.2f",
    height: int = 400,
) -> go.Figure:
    """Filled Area Chart comparing EFIH (Red) vs. FWRY (Yellow) trajectories."""
    fig = go.Figure()
    fill_colors = {
        "EFIH": "rgba(215, 25, 32, 0.24)",
        "FWRY": "rgba(253, 185, 19, 0.28)",
    }
    for comp in ["EFIH", "FWRY"]:
        sub = df[df["company"] == comp]
        if sub.empty:
            continue
        fig.add_trace(
            go.Scatter(
                x=sub[x_col].astype(str),
                y=sub[y_col],
                mode="lines+markers",
                name=comp,
                fill="tozeroy",
                fillcolor=fill_colors[comp],
                line=dict(color=COMPANY_COLORS[comp], width=3.0),
                marker=dict(size=7, color=COMPANY_COLORS[comp], line=dict(color="#0B192C", width=1)),
                hovertemplate=f"<b>{comp}</b><br>Period: %{{x}}<br>{yaxis_title}: %{{y:{value_format}}}<extra></extra>",
            )
        )
    return apply_standard_layout(fig, title=title, yaxis_title=yaxis_title, height=height)


def multi_line_trend(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    title: str,
    yaxis_title: str,
    value_format: str = ",.2f",
    height: int = 400,
) -> go.Figure:
    """Line + marker trend chart comparing EFIH (Red) vs. FWRY (Yellow)."""
    fig = go.Figure()
    for comp in ["EFIH", "FWRY"]:
        sub = df[df["company"] == comp]
        if sub.empty:
            continue
        fig.add_trace(
            go.Scatter(
                x=sub[x_col].astype(str),
                y=sub[y_col],
                mode="lines+markers",
                name=comp,
                line=dict(color=COMPANY_COLORS[comp], width=3.0),
                marker=dict(size=8, color=COMPANY_COLORS[comp], line=dict(color="#0B192C", width=1)),
                hovertemplate=f"<b>{comp}</b><br>Period: %{{x}}<br>{yaxis_title}: %{{y:{value_format}}}<extra></extra>",
            )
        )
    return apply_standard_layout(fig, title=title, yaxis_title=yaxis_title, height=height)


def market_share_pie_chart(
    df: pd.DataFrame,
    value_col: str,
    title: str,
    height: int = 400,
) -> go.Figure:
    """3D-styled Exploded Donut/Pie Chart comparing EFIH vs. FWRY total share."""
    agg = df.groupby("company", as_index=False)[value_col].sum()
    colors = [COMPANY_COLORS.get(c, "#0B192C") for c in agg["company"]]

    fig = go.Figure(
        data=[
            go.Pie(
                labels=agg["company"],
                values=agg[value_col],
                hole=0.38,
                pull=[0.05, 0.05],
                marker=dict(colors=colors, line=dict(color="#0B192C", width=1.8)),
                textinfo="label+percent",
                textfont=dict(size=13, color=NAVY_TEXT, family=FONT_FAMILY),
                hovertemplate="<b>%{label}</b><br>Total: EGP %{value:,.1f}M<br>Share: %{percent}<extra></extra>",
            )
        ]
    )
    fig = apply_standard_layout(fig, title=title, height=height)
    fig.update_layout(hovermode="closest")
    return fig


def balance_sheet_pie_chart(
    row_series: pd.Series,
    company: str,
    year: int,
    height: int = 390,
) -> go.Figure:
    """Donut/Pie chart showing Capital Structure: Total Liabilities vs. Shareholders' Equity."""
    labels = ["Total Liabilities", "Shareholders' Equity"]
    values = [float(row_series["Total_Liabilities"]), float(row_series["Shareholders_Equity"])]
    comp_color = COMPANY_COLORS.get(company, "#B40000")

    fig = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=values,
                hole=0.42,
                pull=[0.04, 0.04],
                marker=dict(colors=["#334155", comp_color], line=dict(color="#0B192C", width=1.5)),
                textinfo="label+percent",
                textfont=dict(size=12, color=NAVY_TEXT, family=FONT_FAMILY),
                hovertemplate="<b>%{label}</b><br>Amount: EGP %{value:,.1f}M<br>Share: %{percent}<extra></extra>",
            )
        ]
    )
    fig = apply_standard_layout(fig, title=f"{company} — {year} Capital Structure (Liabilities vs. Equity)", height=height)
    fig.update_layout(hovermode="closest")
    return fig


def combo_revenue_margin_chart(
    df: pd.DataFrame,
    x_col: str,
    company: str,
    title: str,
    height: int = 400,
) -> go.Figure:
    """Combo Chart: Revenue (Rounded Bars) + Net Profit Margin % (Navy Line on secondary axis)."""
    sub = df[df["company"] == company]
    comp_color = COMPANY_COLORS.get(company, "#B40000")

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=sub[x_col].astype(str),
            y=sub["Revenue"],
            name="Revenue (EGP M)",
            marker=dict(color=comp_color, line=dict(color="#0B192C", width=1.2), opacity=0.90, cornerradius=8),
            hovertemplate="Period: %{x}<br>Revenue: EGP %{y:,.1f}M<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=sub[x_col].astype(str),
            y=sub["Net_Margin_Pct"],
            name="Net Profit Margin (%)",
            mode="lines+markers",
            line=dict(color="#0B192C", width=3.0),
            marker=dict(size=8, color="#0B192C"),
            hovertemplate="Period: %{x}<br>Net Margin: %{y:.2f}%<extra></extra>",
        ),
        secondary_y=True,
    )
    fig = apply_standard_layout(fig, title=title, yaxis_title="Revenue (EGP M)", height=height)
    fig.update_yaxes(title_text="Net Margin (%)", secondary_y=True, showgrid=False, tickfont=dict(color=NAVY_TEXT), title_font=dict(color=NAVY_TEXT))
    return fig


def cash_flow_comparison_chart(
    df: pd.DataFrame,
    x_col: str,
    company: str,
    title: str,
    height: int = 390,
) -> go.Figure:
    """Combo Chart: Operating Cash Flow (Rounded Bars) vs. Free Cash Flow (Navy Line)."""
    sub = df[df["company"] == company]
    fig = go.Figure()
    base_color = COMPANY_COLORS.get(company, "#B40000")

    fig.add_trace(
        go.Bar(
            x=sub[x_col].astype(str),
            y=sub["Operating_Cash_Flow"],
            name="Operating Cash Flow (OCF)",
            marker=dict(color=base_color, line=dict(color="#0B192C", width=1.2), opacity=0.90, cornerradius=7),
            hovertemplate="Period: %{x}<br>Operating CF: EGP %{y:,.1f}M<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=sub[x_col].astype(str),
            y=sub["Free_Cash_Flow"],
            name="Free Cash Flow (FCF)",
            mode="lines+markers",
            line=dict(color="#0B192C", width=2.8, dash="solid"),
            marker=dict(size=7, color="#0B192C"),
            hovertemplate="Period: %{x}<br>Free CF: EGP %{y:,.1f}M<extra></extra>",
        )
    )
    return apply_standard_layout(fig, title=title, yaxis_title="EGP (Millions)", height=height)


def balance_sheet_composition_chart(
    df: pd.DataFrame,
    x_col: str,
    company: str,
    title: str,
    height: int = 390,
) -> go.Figure:
    """Combo Chart: Total Assets & Liabilities (Rounded Bars) + Shareholders' Equity (Line)."""
    sub = df[df["company"] == company]
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=sub[x_col].astype(str),
            y=sub["Total_Assets"],
            name="Total Assets",
            marker=dict(color=COMPANY_COLORS.get(company, "#B40000"), line=dict(color="#0B192C", width=1.2), cornerradius=7),
            hovertemplate="Period: %{x}<br>Total Assets: EGP %{y:,.1f}M<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=sub[x_col].astype(str),
            y=sub["Total_Liabilities"],
            name="Total Liabilities",
            marker=dict(color="#475569", cornerradius=7),
            hovertemplate="Period: %{x}<br>Total Liabilities: EGP %{y:,.1f}M<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=sub[x_col].astype(str),
            y=sub["Shareholders_Equity"],
            name="Shareholders' Equity",
            mode="lines+markers",
            line=dict(color="#0B192C", width=2.8),
            marker=dict(size=7, color="#0B192C"),
            hovertemplate="Period: %{x}<br>Equity: EGP %{y:,.1f}M<extra></extra>",
        )
    )
    fig.update_layout(barmode="group")
    return apply_standard_layout(fig, title=title, yaxis_title="EGP (Millions)", height=height)


def financial_3d_trajectory_chart(df: pd.DataFrame, title: str, height: int = 470) -> go.Figure:
    """Interactive 3D Scatter & Trajectory Plot: Revenue (X) vs. Net Income (Y) vs. Total Assets (Z)."""
    fig = go.Figure()
    for comp in ["EFIH", "FWRY"]:
        sub = df[df["company"] == comp].sort_values(["year", "quarter_num"])
        if sub.empty:
            continue
        fig.add_trace(
            go.Scatter3d(
                x=sub["Revenue"],
                y=sub["Net_Income"],
                z=sub["Total_Assets"],
                mode="lines+markers+text",
                name=comp,
                text=sub["year_quarter"],
                textfont=dict(size=9, color=NAVY_TEXT),
                line=dict(color=COMPANY_COLORS[comp], width=5),
                marker=dict(
                    size=6,
                    color=COMPANY_COLORS[comp],
                    line=dict(color="#0B192C", width=1),
                ),
                hovertemplate=(
                    f"<b>{comp} (%{{text}})</b><br>"
                    "Revenue: EGP %{x:,.1f}M<br>"
                    "Net Income: EGP %{y:,.1f}M<br>"
                    "Total Assets: EGP %{z:,.1f}M<extra></extra>"
                ),
            )
        )

    fig.update_layout(
        title=dict(text=f"<b>{title}</b>", font=dict(size=15, family=FONT_FAMILY, color=NAVY_TEXT), x=0.02),
        paper_bgcolor=PAPER_BG,
        font=dict(family=FONT_FAMILY, color=NAVY_TEXT),
        height=height,
        margin=dict(l=10, r=10, t=55, b=10),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=0.98,
            xanchor="right",
            x=0.98,
            bgcolor="rgba(255,255,255,0.45)",
            font=dict(color=NAVY_TEXT),
        ),
        scene=dict(
            xaxis=dict(title="Revenue (EGP M)", backgroundcolor="rgba(255,255,255,0.12)", gridcolor="#64748B", color=NAVY_TEXT),
            yaxis=dict(title="Net Income (EGP M)", backgroundcolor="rgba(255,255,255,0.12)", gridcolor="#64748B", color=NAVY_TEXT),
            zaxis=dict(title="Total Assets (EGP M)", backgroundcolor="rgba(255,255,255,0.12)", gridcolor="#64748B", color=NAVY_TEXT),
        ),
    )
    return fig


def correlation_heatmap(corr_df: pd.DataFrame, title: str, height: int = 440) -> go.Figure:
    """Annotated Pearson correlation heatmap."""
    z_vals = corr_df.values
    text_vals = np.round(z_vals, 2).astype(str)

    fig = go.Figure(
        data=go.Heatmap(
            z=z_vals,
            x=corr_df.columns.tolist(),
            y=corr_df.index.tolist(),
            zmin=-1,
            zmax=1,
            colorscale="RdBu",
            reversescale=False,
            text=text_vals,
            texttemplate="%{text}",
            textfont=dict(size=11),
            hovertemplate="X: %{x}<br>Y: %{y}<br>Pearson r: %{z:.3f}<extra></extra>",
        )
    )
    fig = apply_standard_layout(fig, title=title, yaxis_title="", height=height)
    fig.update_layout(hovermode="closest")
    fig.update_yaxes(autorange="reversed", showgrid=False)
    return fig


def regression_scatter_plot(reg_df: pd.DataFrame, summary: Dict, height: int = 410) -> go.Figure:
    """Scatter plot of Revenue vs. Net Income with OLS regression line and equation."""
    company = summary["company"]
    color = COMPANY_COLORS.get(company, "#B40000")

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=reg_df["Revenue"],
            y=reg_df["Net_Income"],
            mode="markers+text",
            text=reg_df["year_quarter"],
            textposition="top center",
            textfont=dict(size=9, color=NAVY_TEXT),
            name="Quarterly Observation",
            marker=dict(size=10, color=color, line=dict(color="#0B192C", width=1)),
            hovertemplate="<b>%{text}</b><br>Revenue: EGP %{x:,.1f}M<br>Net Income: EGP %{y:,.1f}M<extra></extra>",
        )
    )

    x_sorted = np.sort(reg_df["Revenue"].values)
    y_line = summary["slope"] * x_sorted + summary["intercept"]
    fig.add_trace(
        go.Scatter(
            x=x_sorted,
            y=y_line,
            mode="lines",
            name=f"OLS Fit (R² = {summary['r_squared']:.3f})",
            line=dict(color="#0B192C", width=2.4, dash="dash"),
            hovertemplate="Revenue: EGP %{x:,.1f}M<br>Fitted Net Income: EGP %{y:,.1f}M<extra></extra>",
        )
    )

    fig.update_xaxes(title_text="Quarterly Revenue (EGP Millions)")
    return apply_standard_layout(
        fig,
        title=f"{company} — Revenue vs. Net Income ({summary['equation']} | R² = {summary['r_squared']:.3f})",
        yaxis_title="Quarterly Net Income (EGP Millions)",
        height=height,
    )