import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from src.preprocessing import get_processed_data
from src.financial_metrics import inject_global_css, EFIH_COLOR, FWRY_COLOR
from src.ui_shared import render_sidebar_filters, render_unified_topbar

st.set_page_config(page_title="Balance sheet | EFIH vs FWRY", page_icon="🏛️", layout="wide", initial_sidebar_state="collapsed")
inject_global_css()
bundle = get_processed_data()
q_df = render_sidebar_filters(bundle["quarterly_df"].copy(), bundle.get("notes", bundle.get("validation_notes", [])), "bs")

def pick_col(df, cands):
    low_map = {c.lower(): c for c in df.columns}
    for cand in cands:
        if cand.lower() in low_map:
            return low_map[cand.lower()]
    return None

c_assets = pick_col(q_df, ["total_assets"])
c_liab = pick_col(q_df, ["total_liabilities"])
c_eq = pick_col(q_df, ["total_equity", "shareholders_equity", "total_common_equity"])
c_ca = pick_col(q_df, ["total_current_assets", "current_assets"])
c_cl = pick_col(q_df, ["total_current_liabilities", "current_liabilities"])
c_cash = pick_col(q_df, ["cash_and_equivalents", "cash_and_st_investments", "cash"])

def last_val(df, c):
    return float(df[c].dropna().iloc[-1]) if c and c in df.columns and not df[c].dropna().empty else 0.0

efih_df = q_df[q_df["company"] == "EFIH"].sort_values("period_dt").copy() if not q_df.empty else pd.DataFrame()
fwry_df = q_df[q_df["company"] == "FWRY"].sort_values("period_dt").copy() if not q_df.empty else pd.DataFrame()

kpis = [
    (f"{last_val(efih_df, c_assets):,.1f}M", "EFIH Total Assets"),
    (f"{last_val(fwry_df, c_assets):,.1f}M", "FWRY Total Assets"),
    (f"{last_val(efih_df, c_eq):,.1f}M", "EFIH Total Equity"),
    (f"{last_val(fwry_df, c_eq):,.1f}M", "FWRY Total Equity"),
]
render_unified_topbar(q_df, "Balance sheet", kpis)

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

r1_c1, r1_c2, r1_c3 = st.columns(3)

with r1_c1:
    fig = go.Figure()
    if c_assets and not efih_df.empty:
        fig.add_trace(go.Scatter(name="EFIH", x=efih_df["year_quarter"], y=efih_df[c_assets], mode="lines+markers", line=dict(color=EFIH_COLOR, width=2.5), marker=dict(size=5.5, color=EFIH_COLOR)))
    if c_assets and not fwry_df.empty:
        fig.add_trace(go.Scatter(name="FWRY", x=fwry_df["year_quarter"], y=fwry_df[c_assets], mode="lines+markers", line=dict(color=FWRY_COLOR, width=2.5), marker=dict(size=5.5, color=FWRY_COLOR)))
    fig.update_layout(**base_layout("Total Assets Trajectory (EGP M)"))
    fig.update_layout(margin=dict(l=44, r=16, t=30, b=24))
    fig.update_yaxes(showgrid=True, gridcolor="rgba(255,255,255,0.08)", showticklabels=True, tickfont=dict(size=9, color="#CBD5E1"))
    fig.update_xaxes(showgrid=False, tickangle=-35, tickfont=dict(size=8))
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})

with r1_c2:
    cats = ["Total Assets", "Total Liabilities", "Shareholders Equity", "Cash & Equivalents"]
    ef_v = [last_val(efih_df, c_assets), last_val(efih_df, c_liab), last_val(efih_df, c_eq), last_val(efih_df, c_cash)]
    fw_v = [last_val(fwry_df, c_assets), last_val(fwry_df, c_liab), last_val(fwry_df, c_eq), last_val(fwry_df, c_cash)]
    fig = go.Figure()
    fig.add_trace(go.Bar(name="EFIH", x=cats, y=ef_v, marker_color=EFIH_COLOR, text=[f"{v:,.0f}" for v in ef_v], textposition="outside", textfont=dict(size=10)))
    fig.add_trace(go.Bar(name="FWRY", x=cats, y=fw_v, marker_color=FWRY_COLOR, text=[f"{v:,.0f}" for v in fw_v], textposition="outside", textfont=dict(size=10)))
    fig.update_layout(**base_layout("Latest Balance Sheet Snapshot"), barmode="group")
    fig.update_yaxes(showgrid=False, showticklabels=False, range=[0, max(ef_v + fw_v + [1]) * 1.25])
    fig.update_xaxes(showgrid=False, tickangle=-12)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})

with r1_c3:
    fig = go.Figure()
    if c_eq and not efih_df.empty:
        fig.add_trace(go.Bar(name="EFIH", x=efih_df["year_quarter"], y=efih_df[c_eq], marker_color=EFIH_COLOR))
    if c_eq and not fwry_df.empty:
        fig.add_trace(go.Bar(name="FWRY", x=fwry_df["year_quarter"], y=fwry_df[c_eq], marker_color=FWRY_COLOR))
    fig.update_layout(**base_layout("Shareholders Equity Growth (EGP M)"), barmode="group")
    fig.update_layout(margin=dict(l=44, r=16, t=30, b=24))
    fig.update_yaxes(showgrid=True, gridcolor="rgba(255,255,255,0.08)", showticklabels=True, tickfont=dict(size=9, color="#CBD5E1"))
    fig.update_xaxes(showgrid=False, tickangle=-35, tickfont=dict(size=8))
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})

r2_c1, r2_c2 = st.columns(2)

with r2_c1:
    fig = go.Figure()
    if c_ca and c_cl and not efih_df.empty:
        ef_cr_s = efih_df[c_ca] / efih_df[c_cl].replace(0, np.nan)
        fig.add_trace(go.Scatter(name="EFIH", x=efih_df["year_quarter"], y=ef_cr_s, mode="lines+markers+text", line=dict(color=EFIH_COLOR, width=2.5), text=[f"{v:.2f}" for v in ef_cr_s.fillna(0)], textposition="top center", textfont=dict(size=10, color="#FF9999")))
    if c_ca and c_cl and not fwry_df.empty:
        fw_cr_s = fwry_df[c_ca] / fwry_df[c_cl].replace(0, np.nan)
        fig.add_trace(go.Scatter(name="FWRY", x=fwry_df["year_quarter"], y=fw_cr_s, mode="lines+markers+text", line=dict(color=FWRY_COLOR, width=2.5), text=[f"{v:.2f}" for v in fw_cr_s.fillna(0)], textposition="bottom center", textfont=dict(size=10, color="#90E0EF")))
    fig.update_layout(**base_layout("Current Ratio (Liquidity)"))
    fig.update_yaxes(showgrid=False, showticklabels=False)
    fig.update_xaxes(showgrid=False, tickangle=-25, tickfont=dict(size=8.5))
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})

with r2_c2:
    fig = go.Figure()
    if c_liab and c_eq and not efih_df.empty:
        ef_de_s = efih_df[c_liab] / efih_df[c_eq].replace(0, np.nan)
        fig.add_trace(go.Bar(name="EFIH", x=efih_df["year_quarter"], y=ef_de_s, marker_color=EFIH_COLOR, text=[f"{v:.2f}" for v in ef_de_s.fillna(0)], textposition="outside", textfont=dict(size=10)))
    if c_liab and c_eq and not fwry_df.empty:
        fw_de_s = fwry_df[c_liab] / fwry_df[c_eq].replace(0, np.nan)
        fig.add_trace(go.Bar(name="FWRY", x=fwry_df["year_quarter"], y=fw_de_s, marker_color=FWRY_COLOR, text=[f"{v:.2f}" for v in fw_de_s.fillna(0)], textposition="outside", textfont=dict(size=10)))
    fig.update_layout(**base_layout("Liabilities-to-Equity Ratio"), barmode="group")
    fig.update_yaxes(showgrid=False, showticklabels=False)
    fig.update_xaxes(showgrid=False, tickangle=-25, tickfont=dict(size=8.5))
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})
