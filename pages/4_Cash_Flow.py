import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from src.preprocessing import get_processed_data
from src.financial_metrics import inject_global_css, EFIH_COLOR, FWRY_COLOR
from src.ui_shared import render_sidebar_filters, render_unified_topbar

st.set_page_config(page_title="Cash Flow | EFIH vs FWRY", page_icon="💸", layout="wide", initial_sidebar_state="collapsed")
inject_global_css()
bundle = get_processed_data()
q_df = render_sidebar_filters(bundle["quarterly_df"].copy(), bundle.get("notes", bundle.get("validation_notes", [])), "cf")

def pick_col(df, cands):
    low_map = {c.lower(): c for c in df.columns}
    for cand in cands:
        if cand.lower() in low_map:
            return low_map[cand.lower()]
    return None

c_ocf = pick_col(q_df, ["operating_cash_flow"])
c_icf = pick_col(q_df, ["investing_cash_flow"])
c_fincf = pick_col(q_df, ["financing_cash_flow"])
c_capex = pick_col(q_df, ["capital_expenditures", "capital_expenditure", "capex"])
c_fcf = pick_col(q_df, ["free_cash_flow"])

def s_val(df, c):
    return float(df[c].sum()) if c and c in df.columns else 0.0

efih_df = q_df[q_df["company"] == "EFIH"].sort_values("period_dt").copy() if not q_df.empty else pd.DataFrame()
fwry_df = q_df[q_df["company"] == "FWRY"].sort_values("period_dt").copy() if not q_df.empty else pd.DataFrame()

if not c_fcf and c_ocf and not efih_df.empty:
    efih_df["calc_fcf"] = efih_df[c_ocf] - (efih_df[c_capex].abs() if c_capex else 0)
if not c_fcf and c_ocf and not fwry_df.empty:
    fwry_df["calc_fcf"] = fwry_df[c_ocf] - (fwry_df[c_capex].abs() if c_capex else 0)
if not c_fcf and c_ocf:
    c_fcf = "calc_fcf"

kpis = [
    (f"{s_val(efih_df, c_ocf):,.1f}M", "EFIH Operating CF"),
    (f"{s_val(fwry_df, c_ocf):,.1f}M", "FWRY Operating CF"),
    (f"{s_val(efih_df, c_fcf):,.1f}M", "EFIH Free Cash Flow"),
    (f"{s_val(fwry_df, c_fcf):,.1f}M", "FWRY Free Cash Flow"),
]
render_unified_topbar(q_df, "Cash Flow", kpis)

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
    fig_ocf = go.Figure()
    if c_ocf and not efih_df.empty:
        fig_ocf.add_trace(go.Bar(name="EFIH", x=efih_df["year_quarter"], y=efih_df[c_ocf], marker_color=EFIH_COLOR, text=[f"{v:,.0f}M" for v in efih_df[c_ocf].fillna(0)], textposition="outside", textfont=dict(size=10)))
    if c_ocf and not fwry_df.empty:
        fig_ocf.add_trace(go.Bar(name="FWRY", x=fwry_df["year_quarter"], y=fwry_df[c_ocf], marker_color=FWRY_COLOR, text=[f"{v:,.0f}M" for v in fwry_df[c_ocf].fillna(0)], textposition="outside", textfont=dict(size=10)))
    fig_ocf.update_layout(**base_layout("Operating Cash Flow (OCF - EGP M)"), barmode="group")
    fig_ocf.update_yaxes(showgrid=False, showticklabels=False)
    fig_ocf.update_xaxes(showgrid=False, tickangle=-25, tickfont=dict(size=8.5))
    st.plotly_chart(fig_ocf, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})

with r1_c2:
    fig_fcf = go.Figure()
    if c_fcf and not efih_df.empty:
        fig_fcf.add_trace(go.Scatter(name="EFIH", x=efih_df["year_quarter"], y=efih_df[c_fcf], mode="lines+markers", line=dict(color=EFIH_COLOR, width=2.6), marker=dict(size=5.5, color=EFIH_COLOR)))
    if c_fcf and not fwry_df.empty:
        fig_fcf.add_trace(go.Scatter(name="FWRY", x=fwry_df["year_quarter"], y=fwry_df[c_fcf], mode="lines+markers", line=dict(color=FWRY_COLOR, width=2.6), marker=dict(size=5.5, color=FWRY_COLOR)))
    fig_fcf.update_layout(**base_layout("Free Cash Flow (FCF - EGP M)"))
    fig_fcf.update_layout(margin=dict(l=44, r=16, t=30, b=24))
    fig_fcf.update_yaxes(showgrid=True, gridcolor="rgba(255,255,255,0.08)", showticklabels=True, tickfont=dict(size=9, color="#CBD5E1"))
    fig_fcf.update_xaxes(showgrid=False, tickangle=-25, tickfont=dict(size=8.5))
    st.plotly_chart(fig_fcf, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})

r2_c1, r2_c2 = st.columns(2)

with r2_c1:
    fig_icf = go.Figure()
    if c_icf and not efih_df.empty:
        fig_icf.add_trace(go.Bar(name="EFIH", x=efih_df["year_quarter"], y=efih_df[c_icf], marker_color=EFIH_COLOR, text=[f"{v:,.0f}M" for v in efih_df[c_icf].fillna(0)], textposition="outside", textfont=dict(size=10)))
    if c_icf and not fwry_df.empty:
        fig_icf.add_trace(go.Bar(name="FWRY", x=fwry_df["year_quarter"], y=fwry_df[c_icf], marker_color=FWRY_COLOR, text=[f"{v:,.0f}M" for v in fwry_df[c_icf].fillna(0)], textposition="outside", textfont=dict(size=10)))
    fig_icf.update_layout(**base_layout("Investing Cash Flow (EGP M)"), barmode="group")
    fig_icf.update_yaxes(showgrid=False, showticklabels=False)
    fig_icf.update_xaxes(showgrid=False, tickangle=-25, tickfont=dict(size=8.5))
    st.plotly_chart(fig_icf, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})

with r2_c2:
    fig_fincf = go.Figure()
    if c_fincf and not efih_df.empty:
        fig_fincf.add_trace(go.Bar(name="EFIH", x=efih_df["year_quarter"], y=efih_df[c_fincf], marker_color=EFIH_COLOR, text=[f"{v:,.0f}M" for v in efih_df[c_fincf].fillna(0)], textposition="outside", textfont=dict(size=10)))
    if c_fincf and not fwry_df.empty:
        fig_fincf.add_trace(go.Bar(name="FWRY", x=fwry_df["year_quarter"], y=fwry_df[c_fincf], marker_color=FWRY_COLOR, text=[f"{v:,.0f}M" for v in fwry_df[c_fincf].fillna(0)], textposition="outside", textfont=dict(size=10)))
    fig_fincf.update_layout(**base_layout("Financing Cash Flow (EGP M)"), barmode="group")
    fig_fincf.update_yaxes(showgrid=False, showticklabels=False)
    fig_fincf.update_xaxes(showgrid=False, tickangle=-25, tickfont=dict(size=8.5))
    st.plotly_chart(fig_fincf, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})
