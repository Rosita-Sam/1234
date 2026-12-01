import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from src.preprocessing import get_processed_data
from src.financial_metrics import inject_global_css, EFIH_COLOR, FWRY_COLOR
from src.ui_shared import render_sidebar_filters, render_unified_topbar

st.set_page_config(page_title="profitability & revenue | EFIH vs FWRY", page_icon="📈", layout="wide", initial_sidebar_state="collapsed")
inject_global_css()
bundle = get_processed_data()
q_df = render_sidebar_filters(bundle["quarterly_df"].copy(), bundle.get("notes", bundle.get("validation_notes", [])), "rev")

def pick_col(df, cands):
    low_map = {c.lower(): c for c in df.columns}
    for cand in cands:
        if cand.lower() in low_map:
            return low_map[cand.lower()]
    return None

c_rev = pick_col(q_df, ["revenue"])
c_gp = pick_col(q_df, ["gross_profit"])
c_op = pick_col(q_df, ["operating_income", "ebit"])
c_ebitda = pick_col(q_df, ["ebitda"])
c_ni = pick_col(q_df, ["net_income"])

def s_val(df, c):
    return float(df[c].sum()) if c and c in df.columns else 0.0

efih_df = q_df[q_df["company"] == "EFIH"].sort_values("period_dt").copy() if not q_df.empty else pd.DataFrame()
fwry_df = q_df[q_df["company"] == "FWRY"].sort_values("period_dt").copy() if not q_df.empty else pd.DataFrame()

ef_gm = (s_val(efih_df, c_gp) / s_val(efih_df, c_rev) * 100) if s_val(efih_df, c_rev) else 0
fw_gm = (s_val(fwry_df, c_gp) / s_val(fwry_df, c_rev) * 100) if s_val(fwry_df, c_rev) else 0
ef_nm = (s_val(efih_df, c_ni) / s_val(efih_df, c_rev) * 100) if s_val(efih_df, c_rev) else 0
fw_nm = (s_val(fwry_df, c_ni) / s_val(fwry_df, c_rev) * 100) if s_val(fwry_df, c_rev) else 0

kpis = [
    (f"{s_val(efih_df, c_rev):,.1f}M", "EFIH Total Revenue"),
    (f"{s_val(fwry_df, c_rev):,.1f}M", "FWRY Total Revenue"),
    (f"{ef_gm:.1f}% vs {fw_gm:.1f}%", "Gross Margin (E vs F)"),
    (f"{ef_nm:.1f}% vs {fw_nm:.1f}%", "Net Margin (E vs F)"),
]
render_unified_topbar(q_df, "profitability & revenue", kpis)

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
    if c_rev and not efih_df.empty:
        fig.add_trace(go.Bar(name="EFIH", x=efih_df["year_quarter"], y=efih_df[c_rev], marker_color=EFIH_COLOR, text=[f"{v:,.0f}" for v in efih_df[c_rev]], textposition="outside", textfont=dict(size=9.5)))
    if c_rev and not fwry_df.empty:
        fig.add_trace(go.Bar(name="FWRY", x=fwry_df["year_quarter"], y=fwry_df[c_rev], marker_color=FWRY_COLOR, text=[f"{v:,.0f}" for v in fwry_df[c_rev]], textposition="outside", textfont=dict(size=9.5)))
    fig.update_layout(**base_layout("Quarterly Revenue (EGP M)"), barmode="group")
    fig.update_yaxes(showgrid=False, showticklabels=False)
    fig.update_xaxes(showgrid=False, tickangle=-35, tickfont=dict(size=8))
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})

with r1_c2:
    fig = go.Figure()
    if c_ebitda and not efih_df.empty:
        fig.add_trace(go.Scatter(name="EFIH", x=efih_df["year_quarter"], y=efih_df[c_ebitda], mode="lines+markers+text", line=dict(color=EFIH_COLOR, width=2.5), text=[f"{v:,.0f}" for v in efih_df[c_ebitda]], textposition="top center", textfont=dict(size=9.5, color="#FF9999")))
    if c_ebitda and not fwry_df.empty:
        fig.add_trace(go.Scatter(name="FWRY", x=fwry_df["year_quarter"], y=fwry_df[c_ebitda], mode="lines+markers+text", line=dict(color=FWRY_COLOR, width=2.5), text=[f"{v:,.0f}" for v in fwry_df[c_ebitda]], textposition="bottom center", textfont=dict(size=9.5, color="#90E0EF")))
    fig.update_layout(**base_layout("Quarterly EBITDA Trend (EGP M)"))
    fig.update_yaxes(showgrid=False, showticklabels=False)
    fig.update_xaxes(showgrid=False, tickangle=-35, tickfont=dict(size=8))
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})

with r1_c3:
    cats = ["Gross Profit", "Operating Income", "EBITDA", "Net Income"]
    ef_vals = [s_val(efih_df, c_gp), s_val(efih_df, c_op), s_val(efih_df, c_ebitda), s_val(efih_df, c_ni)]
    fw_vals = [s_val(fwry_df, c_gp), s_val(fwry_df, c_op), s_val(fwry_df, c_ebitda), s_val(fwry_df, c_ni)]
    fig = go.Figure()
    fig.add_trace(go.Bar(name="EFIH", x=cats, y=ef_vals, marker_color=EFIH_COLOR, text=[f"{v:,.0f}M" for v in ef_vals], textposition="outside", textfont=dict(size=10)))
    fig.add_trace(go.Bar(name="FWRY", x=cats, y=fw_vals, marker_color=FWRY_COLOR, text=[f"{v:,.0f}M" for v in fw_vals], textposition="outside", textfont=dict(size=10)))
    fig.update_layout(**base_layout("Profitability Stages Comparison"), barmode="group")
    fig.update_yaxes(showgrid=False, showticklabels=False, range=[0, max(ef_vals + fw_vals + [1]) * 1.25])
    fig.update_xaxes(showgrid=False)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})

r2_c1, r2_c2 = st.columns(2)

with r2_c1:
    fig = go.Figure()
    if c_rev and c_gp and not efih_df.empty:
        ef_gm_s = (efih_df[c_gp] / efih_df[c_rev].replace(0, np.nan)) * 100
        fig.add_trace(go.Scatter(name="EFIH", x=efih_df["year_quarter"], y=ef_gm_s, mode="lines+markers+text", line=dict(color=EFIH_COLOR, width=2.5), text=[f"{v:.0f}%" for v in ef_gm_s.fillna(0)], textposition="top center", textfont=dict(size=10, color="#FF9999")))
    if c_rev and c_gp and not fwry_df.empty:
        fw_gm_s = (fwry_df[c_gp] / fwry_df[c_rev].replace(0, np.nan)) * 100
        fig.add_trace(go.Scatter(name="FWRY", x=fwry_df["year_quarter"], y=fw_gm_s, mode="lines+markers+text", line=dict(color=FWRY_COLOR, width=2.5), text=[f"{v:.0f}%" for v in fw_gm_s.fillna(0)], textposition="top center", textfont=dict(size=10, color="#90E0EF")))
    fig.update_layout(**base_layout("Gross Profit Margin (%) Trend"))
    fig.update_yaxes(showgrid=False, showticklabels=False)
    fig.update_xaxes(showgrid=False, tickangle=-25, tickfont=dict(size=8.5))
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})

with r2_c2:
    fig = go.Figure()
    if c_rev and c_ni and not efih_df.empty:
        ef_nm_s = (efih_df[c_ni] / efih_df[c_rev].replace(0, np.nan)) * 100
        fig.add_trace(go.Scatter(name="EFIH", x=efih_df["year_quarter"], y=ef_nm_s, mode="lines+markers+text", line=dict(color=EFIH_COLOR, width=2.5), text=[f"{v:.0f}%" for v in ef_nm_s.fillna(0)], textposition="top center", textfont=dict(size=10, color="#FF9999")))
    if c_rev and c_ni and not fwry_df.empty:
        fw_nm_s = (fwry_df[c_ni] / fwry_df[c_rev].replace(0, np.nan)) * 100
        fig.add_trace(go.Scatter(name="FWRY", x=fwry_df["year_quarter"], y=fw_nm_s, mode="lines+markers+text", line=dict(color=FWRY_COLOR, width=2.5), text=[f"{v:.0f}%" for v in fw_nm_s.fillna(0)], textposition="bottom center", textfont=dict(size=10, color="#90E0EF")))
    fig.update_layout(**base_layout("Net Profit Margin (%) Trend"))
    fig.update_yaxes(showgrid=False, showticklabels=False)
    fig.update_xaxes(showgrid=False, tickangle=-25, tickfont=dict(size=8.5))
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})
