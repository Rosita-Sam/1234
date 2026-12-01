import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from src.preprocessing import get_processed_data
from src.financial_metrics import inject_global_css, EFIH_COLOR, FWRY_COLOR
from src.ui_shared import render_sidebar_filters, render_unified_topbar

st.set_page_config(page_title="Executive overview | EFIH vs FWRY", page_icon="📊", layout="wide", initial_sidebar_state="collapsed")
inject_global_css()
bundle = get_processed_data()
q_df = render_sidebar_filters(bundle["quarterly_df"].copy(), bundle.get("notes", bundle.get("validation_notes", [])), "ov")

def pick_col(df, cands):
    low_map = {c.lower(): c for c in df.columns}
    for cand in cands:
        if cand.lower() in low_map:
            return low_map[cand.lower()]
    return None

c_rev = pick_col(q_df, ["revenue"])
c_gp = pick_col(q_df, ["gross_profit"])
c_ni = pick_col(q_df, ["net_income"])
c_assets = pick_col(q_df, ["total_assets"])

def s_val(df, c):
    return float(df[c].sum()) if c and c in df.columns else 0.0

efih_df = q_df[q_df["company"] == "EFIH"].sort_values("period_dt").copy() if not q_df.empty else pd.DataFrame()
fwry_df = q_df[q_df["company"] == "FWRY"].sort_values("period_dt").copy() if not q_df.empty else pd.DataFrame()

kpis = [
    (f"{s_val(efih_df, c_rev):,.1f}M", "EFIH Total Revenue"),
    (f"{s_val(efih_df, c_ni):,.1f}M", "EFIH Net Income"),
    (f"{s_val(fwry_df, c_rev):,.1f}M", "FWRY Total Revenue"),
    (f"{s_val(fwry_df, c_ni):,.1f}M", "FWRY Net Income"),
]
render_unified_topbar(q_df, "Executive overview", kpis)

def base_layout(title_text, height=188):
    return dict(
        title=dict(text=title_text, x=0.5, xanchor="center", font=dict(size=12.5, color="#F8FAFC", family="Inter")),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#E2E8F0", size=10),
        height=height,
        margin=dict(l=26, r=16, t=30, b=24),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="right", x=1, font=dict(size=9, color="#F8FAFC")),
    )

r1_c1, r1_c2 = st.columns(2)

with r1_c1:
    fig = go.Figure()
    if c_rev and not efih_df.empty:
        ef_g = efih_df[c_rev].pct_change() * 100
        fig.add_trace(go.Bar(name="EFIH", x=efih_df["year_quarter"], y=ef_g, marker_color=EFIH_COLOR, text=[f"{v:.1f}%" if pd.notna(v) else "" for v in ef_g], textposition="outside", textfont=dict(size=10)))
    if c_rev and not fwry_df.empty:
        fw_g = fwry_df[c_rev].pct_change() * 100
        fig.add_trace(go.Bar(name="FWRY", x=fwry_df["year_quarter"], y=fw_g, marker_color=FWRY_COLOR, text=[f"{v:.1f}%" if pd.notna(v) else "" for v in fw_g], textposition="outside", textfont=dict(size=10)))
    fig.update_layout(**base_layout("Revenue Growth Comparison (QoQ %)"), barmode="group")
    fig.update_yaxes(showgrid=False, showticklabels=False)
    fig.update_xaxes(showgrid=False, tickangle=-25, tickfont=dict(size=8.5))
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})

with r1_c2:
    fig = go.Figure()
    if c_ni and c_assets and not efih_df.empty:
        ef_roa = (efih_df[c_ni] / efih_df[c_assets].replace(0, np.nan)) * 100
        fig.add_trace(go.Scatter(name="EFIH", x=efih_df["year_quarter"], y=ef_roa, mode="lines+markers+text", line=dict(color=EFIH_COLOR, width=2.6), marker=dict(size=5.5, color=EFIH_COLOR), text=[f"{v:.2f}%" for v in ef_roa.fillna(0)], textposition="top center", textfont=dict(size=10, color="#FF9999")))
    if c_ni and c_assets and not fwry_df.empty:
        fw_roa = (fwry_df[c_ni] / fwry_df[c_assets].replace(0, np.nan)) * 100
        fig.add_trace(go.Scatter(name="FWRY", x=fwry_df["year_quarter"], y=fw_roa, mode="lines+markers+text", line=dict(color=FWRY_COLOR, width=2.6), marker=dict(size=5.5, color=FWRY_COLOR), text=[f"{v:.2f}%" for v in fw_roa.fillna(0)], textposition="bottom center", textfont=dict(size=10, color="#90E0EF")))
    fig.update_layout(**base_layout("Return on Assets (ROA %) Trend"))
    fig.update_yaxes(showgrid=False, showticklabels=False)
    fig.update_xaxes(showgrid=False, tickangle=-25, tickfont=dict(size=8.5))
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})

r2_c1, r2_c2 = st.columns(2)

with r2_c1:
    fig = go.Figure()
    if c_ni and not efih_df.empty:
        fig.add_trace(go.Bar(name="EFIH", x=efih_df["year_quarter"], y=efih_df[c_ni], marker_color=EFIH_COLOR, text=[f"{v:,.0f}" for v in efih_df[c_ni].fillna(0)], textposition="outside", textfont=dict(size=10)))
    if c_ni and not fwry_df.empty:
        fig.add_trace(go.Bar(name="FWRY", x=fwry_df["year_quarter"], y=fwry_df[c_ni], marker_color=FWRY_COLOR, text=[f"{v:,.0f}" for v in fwry_df[c_ni].fillna(0)], textposition="outside", textfont=dict(size=10)))
    fig.update_layout(**base_layout("Net Income Comparison (EGP M)"), barmode="group")
    fig.update_yaxes(showgrid=False, showticklabels=False)
    fig.update_xaxes(showgrid=False, tickangle=-25, tickfont=dict(size=8.5))
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})

with r2_c2:
    fig = go.Figure()
    if c_gp and not efih_df.empty:
        fig.add_trace(go.Bar(name="EFIH", x=efih_df["year_quarter"], y=efih_df[c_gp], marker_color=EFIH_COLOR, text=[f"{v:,.0f}" for v in efih_df[c_gp].fillna(0)], textposition="outside", textfont=dict(size=10)))
    if c_gp and not fwry_df.empty:
        fig.add_trace(go.Bar(name="FWRY", x=fwry_df["year_quarter"], y=fwry_df[c_gp], marker_color=FWRY_COLOR, text=[f"{v:,.0f}" for v in fwry_df[c_gp].fillna(0)], textposition="outside", textfont=dict(size=10)))
    fig.update_layout(**base_layout("Gross Profit Comparison (EGP M)"), barmode="group")
    fig.update_yaxes(showgrid=False, showticklabels=False)
    fig.update_xaxes(showgrid=False, tickangle=-25, tickfont=dict(size=8.5))
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})
