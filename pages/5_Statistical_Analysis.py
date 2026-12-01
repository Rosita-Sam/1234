import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from src.preprocessing import get_processed_data
from src.financial_metrics import inject_global_css, EFIH_COLOR, FWRY_COLOR
from src.ui_shared import render_sidebar_filters, render_unified_topbar

st.set_page_config(page_title="Statistical analysis | EFIH vs FWRY", page_icon="📐", layout="wide", initial_sidebar_state="collapsed")
inject_global_css()
bundle = get_processed_data()
q_df = render_sidebar_filters(bundle["quarterly_df"].copy(), bundle.get("notes", bundle.get("validation_notes", [])), "stat")

def pick_col(df, cands):
    low_map = {c.lower(): c for c in df.columns}
    for cand in cands:
        if cand.lower() in low_map:
            return low_map[cand.lower()]
    return None

c_rev = pick_col(q_df, ["revenue"])
c_gp = pick_col(q_df, ["gross_profit"])
c_ebitda = pick_col(q_df, ["ebitda"])
c_ni = pick_col(q_df, ["net_income"])
c_ocf = pick_col(q_df, ["operating_cash_flow"])
c_capex = pick_col(q_df, ["capital_expenditures", "capital_expenditure", "capex"])
c_fcf = pick_col(q_df, ["free_cash_flow"])
c_eps = pick_col(q_df, ["eps_basic", "eps_diluted", "eps", "basic_eps"])

def ols_fit(x_s, y_s):
    valid = pd.DataFrame({"x": x_s, "y": y_s}).dropna()
    if len(valid) < 2 or valid["x"].std() == 0:
        return 0.0, 0.0, 0.0
    slope, intercept = np.polyfit(valid["x"], valid["y"], 1)
    r = np.corrcoef(valid["x"], valid["y"])[0, 1]
    return float(slope), float(intercept), float(r ** 2)

def calc_cv(df, col):
    if not col or col not in df.columns or df.empty:
        return 0.0
    s = df[col].dropna()
    if len(s) < 2 or s.mean() == 0:
        return 0.0
    return float(abs(s.std() / s.mean()) * 100)

efih_df = q_df[q_df["company"] == "EFIH"].sort_values("period_dt").copy() if not q_df.empty else pd.DataFrame()
fwry_df = q_df[q_df["company"] == "FWRY"].sort_values("period_dt").copy() if not q_df.empty else pd.DataFrame()

if not c_fcf and c_ocf and not efih_df.empty:
    efih_df["calc_fcf"] = efih_df[c_ocf] - (efih_df[c_capex].abs() if c_capex else 0)
if not c_fcf and c_ocf and not fwry_df.empty:
    fwry_df["calc_fcf"] = fwry_df[c_ocf] - (fwry_df[c_capex].abs() if c_capex else 0)
if not c_fcf and c_ocf:
    c_fcf = "calc_fcf"

cv_fcf_ef, cv_fcf_fw = calc_cv(efih_df, c_fcf), calc_cv(fwry_df, c_fcf)
cv_ocf_ef, cv_ocf_fw = calc_cv(efih_df, c_ocf), calc_cv(fwry_df, c_ocf)

has_eps = bool(c_eps and (not efih_df[c_eps].dropna().empty or not fwry_df[c_eps].dropna().empty)) if c_eps else False
if has_eps:
    cv_3_ef, cv_3_fw = calc_cv(efih_df, c_eps), calc_cv(fwry_df, c_eps)
    cv_3_lbl = "EPS CV% (E vs F)"
else:
    cv_3_ef, cv_3_fw = calc_cv(efih_df, c_ni), calc_cv(fwry_df, c_ni)
    cv_3_lbl = "Net Income CV% (E vs F)"

kpis = [
    (f"{cv_fcf_ef:.1f}% vs {cv_fcf_fw:.1f}%", "FCF CV% (E vs F)"),
    (f"{cv_ocf_ef:.1f}% vs {cv_ocf_fw:.1f}%", "OCF CV% (E vs F)"),
    (f"{cv_3_ef:.1f}% vs {cv_3_fw:.1f}%", cv_3_lbl),
    (f"{efih_df[c_ni].mean():,.0f}M vs {fwry_df[c_ni].mean():,.0f}M" if c_ni and not efih_df.empty and not fwry_df.empty else "0M", "Mean NI (E vs F)"),
]
render_unified_topbar(q_df, "Statistical analysis", kpis)

def base_layout(title_text, height=188):
    return dict(
        title=dict(text=title_text, x=0.5, xanchor="center", font=dict(size=12.5, color="#F8FAFC", family="Inter")),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#E2E8F0", size=10),
        height=height,
        margin=dict(l=28, r=16, t=30, b=24),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="right", x=1, font=dict(size=9, color="#F8FAFC")),
    )

r1_c1, r1_c2 = st.columns(2)

with r1_c1:
    fig_ef = go.Figure()
    if c_rev and c_ni and not efih_df.empty:
        fig_ef.add_trace(go.Scatter(name="Observed", x=efih_df[c_rev], y=efih_df[c_ni], mode="markers", marker=dict(color=EFIH_COLOR, size=9, line=dict(color="#FFFFFF", width=1))))
        sl_e, in_e, r2_e = ols_fit(efih_df[c_rev], efih_df[c_ni])
        x_e = np.linspace(efih_df[c_rev].min(), efih_df[c_rev].max(), 25)
        fig_ef.add_trace(go.Scatter(name="OLS Fit", x=x_e, y=sl_e * x_e + in_e, mode="lines", line=dict(color="#FF8A8A", width=2.4, dash="dash")))
        sign_e = "+" if in_e >= 0 else "-"
        eq_e = f"NI = {sl_e:.3f}·Rev {sign_e} {abs(in_e):.1f}  |  R² = {r2_e:.3f}"
        fig_ef.add_annotation(xref="paper", yref="paper", x=0.04, y=0.95, text=eq_e, showarrow=False, font=dict(size=10.5, color="#FFFFFF", family="Inter"), bgcolor="rgba(180, 0, 0, 0.45)", bordercolor="#FF8A8A", borderwidth=1, borderpad=4)
    fig_ef.update_layout(**base_layout("E-Finance OLS Regression: Revenue → Net Income"))
    fig_ef.update_xaxes(showgrid=False, title_text="Revenue (EGP M)", title_font=dict(size=9))
    fig_ef.update_yaxes(showgrid=False, title_text="Net Income (EGP M)", title_font=dict(size=9))
    st.plotly_chart(fig_ef, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})

with r1_c2:
    fig_fw = go.Figure()
    if c_rev and c_ni and not fwry_df.empty:
        fig_fw.add_trace(go.Scatter(name="Observed", x=fwry_df[c_rev], y=fwry_df[c_ni], mode="markers", marker=dict(color=FWRY_COLOR, size=9, line=dict(color="#FFFFFF", width=1))))
        sl_f, in_f, r2_f = ols_fit(fwry_df[c_rev], fwry_df[c_ni])
        x_f = np.linspace(fwry_df[c_rev].min(), fwry_df[c_rev].max(), 25)
        fig_fw.add_trace(go.Scatter(name="OLS Fit", x=x_f, y=sl_f * x_f + in_f, mode="lines", line=dict(color="#90E0EF", width=2.4, dash="dash")))
        sign_f = "+" if in_f >= 0 else "-"
        eq_f = f"NI = {sl_f:.3f}·Rev {sign_f} {abs(in_f):.1f}  |  R² = {r2_f:.3f}"
        fig_fw.add_annotation(xref="paper", yref="paper", x=0.04, y=0.95, text=eq_f, showarrow=False, font=dict(size=10.5, color="#FFFFFF", family="Inter"), bgcolor="rgba(27, 75, 87, 0.65)", bordercolor="#90E0EF", borderwidth=1, borderpad=4)
    fig_fw.update_layout(**base_layout("Fawry OLS Regression: Revenue → Net Income"))
    fig_fw.update_xaxes(showgrid=False, title_text="Revenue (EGP M)", title_font=dict(size=9))
    fig_fw.update_yaxes(showgrid=False, title_text="Net Income (EGP M)", title_font=dict(size=9))
    st.plotly_chart(fig_fw, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})

r2_c1, r2_c2, r2_c3 = st.columns(3)

metrics = ["Revenue", "Gross Profit", "EBITDA", "Net Income"]
cols_m = [c_rev, c_gp, c_ebitda, c_ni]
corr_cols = [c for c in [c_rev, c_gp, c_ebitda, c_ni, c_ocf] if c]
corr_labels = ["Rev", "GP", "EBITDA", "NI", "OCF"][:len(corr_cols)]

with r2_c1:
    ef_cvs = [(efih_df[c].std() / efih_df[c].mean() * 100) if c and c in efih_df and not efih_df.empty and efih_df[c].mean() else 0 for c in cols_m]
    fw_cvs = [(fwry_df[c].std() / fwry_df[c].mean() * 100) if c and c in fwry_df and not fwry_df.empty and fwry_df[c].mean() else 0 for c in cols_m]
    fig = go.Figure()
    fig.add_trace(go.Bar(name="EFIH CV%", x=metrics, y=ef_cvs, marker_color=EFIH_COLOR, text=[f"{v:.1f}%" for v in ef_cvs], textposition="outside", textfont=dict(size=10)))
    fig.add_trace(go.Bar(name="FWRY CV%", x=metrics, y=fw_cvs, marker_color=FWRY_COLOR, text=[f"{v:.1f}%" for v in fw_cvs], textposition="outside", textfont=dict(size=10)))
    fig.update_layout(**base_layout("Volatility: Coefficient of Variation (CV%)"), barmode="group")
    fig.update_yaxes(showgrid=False, showticklabels=False, range=[0, max(ef_cvs + fw_cvs + [10]) * 1.25])
    fig.update_xaxes(showgrid=False)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})

with r2_c2:
    if len(corr_cols) >= 2 and not efih_df.empty:
        cm_ef = efih_df[corr_cols].corr().values
        fig = go.Figure(data=go.Heatmap(z=cm_ef, x=corr_labels, y=corr_labels, colorscale=[[0, "#1E293B"], [1, EFIH_COLOR]], zmin=0, zmax=1, text=np.round(cm_ef, 2), texttemplate="%{text}", showscale=False))
        fig.update_layout(**base_layout("E-Finance Correlation Matrix"))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})

with r2_c3:
    if len(corr_cols) >= 2 and not fwry_df.empty:
        cm_fw = fwry_df[corr_cols].corr().values
        fig = go.Figure(data=go.Heatmap(z=cm_fw, x=corr_labels, y=corr_labels, colorscale=[[0, "#1E293B"], [1, FWRY_COLOR]], zmin=0, zmax=1, text=np.round(cm_fw, 2), texttemplate="%{text}", showscale=False))
        fig.update_layout(**base_layout("Fawry Correlation Matrix"))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": "hover", "displaylogo": False, "scrollZoom": True})
