import base64
from pathlib import Path
import pandas as pd
import streamlit as st
from src.financial_metrics import EFIH_COLOR, FWRY_COLOR

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"

def _logo_tag(exact_names, keywords, fallback_label):
    if ASSETS_DIR.exists():
        for name in exact_names:
            p = ASSETS_DIR / name
            if p.exists():
                mime = "image/webp" if p.suffix.lower() == ".webp" else "image/png"
                b64 = base64.b64encode(p.read_bytes()).decode("utf-8")
                return f'<img src="data:{mime};base64,{b64}" alt="{fallback_label}" />'
        for p in sorted(ASSETS_DIR.iterdir()):
            if p.suffix.lower() in (".webp", ".png", ".jpg", ".jpeg") and "bg" not in p.name.lower() and "exchange" not in p.name.lower():
                if any(k in p.name.lower() for k in keywords):
                    mime = "image/webp" if p.suffix.lower() == ".webp" else "image/png"
                    b64 = base64.b64encode(p.read_bytes()).decode("utf-8")
                    return f'<img src="data:{mime};base64,{b64}" alt="{fallback_label}" />'
    color = EFIH_COLOR if "finance" in fallback_label.lower() else FWRY_COLOR
    return f'<span style="font-weight:800; font-size:0.82rem; color:{color};">{fallback_label}</span>'

def render_sidebar_filters(q_df: pd.DataFrame, notes: list, key_prefix: str) -> pd.DataFrame:
    with st.sidebar:
        st.markdown("### Dashboard Filters")
        st.caption("Filter across Years, Quarters & Companies")

        all_years = sorted(q_df["year"].dropna().unique().astype(int).tolist()) if "year" in q_df.columns else [2022, 2023, 2024, 2025]
        sel_years = st.multiselect("Years", options=all_years, default=all_years, key=f"{key_prefix}_sb_years")

        all_quarters = ["Q1", "Q2", "Q3", "Q4"]
        avail_q = [q for q in all_quarters if "quarter" in q_df.columns and q in q_df["quarter"].dropna().unique().tolist()]
        sel_quarters = st.multiselect("Quarters", options=avail_q if avail_q else all_quarters, default=avail_q if avail_q else all_quarters, key=f"{key_prefix}_sb_quarters")

        comp_map = {"E-Finance (EFIH)": "EFIH", "Fawry (FWRY)": "FWRY"}
        sel_comp_labels = st.multiselect("Companies", options=list(comp_map.keys()), default=list(comp_map.keys()), key=f"{key_prefix}_sb_companies")
        sel_comps = [comp_map[lbl] for lbl in sel_comp_labels]

        st.markdown("---")
        for n in notes:
            st.caption(n)

    filtered = q_df.copy()
    if sel_years and "year" in filtered.columns:
        filtered = filtered[filtered["year"].isin(sel_years)]
    if sel_quarters and "quarter" in filtered.columns:
        filtered = filtered[filtered["quarter"].isin(sel_quarters)]
    if sel_comps and "company" in filtered.columns:
        filtered = filtered[filtered["company"].isin(sel_comps)]
    return filtered

def render_unified_topbar(filtered_df: pd.DataFrame, dashboard_title: str, kpi_list: list):
    kpis = kpi_list[:4]
    efih_img = _logo_tag(["efinance_logo.webp", "efih_logo.png"], ["efinance", "efih", "finance"], "e-finance")
    fwry_img = _logo_tag(["fawry_logo.webp", "fwry_logo.png"], ["fawry", "fwry"], "Fawry")

    _, col_logos, col_title, *kpi_cols = st.columns([0.16, 1.32, 1.38, 1, 1, 1, 1])

    with col_logos:
        st.markdown(
            f"""
            <div class="top-logos-strip">
                <div class="mini-logo-pill" style="background:#FFFFFF; border:1.5px solid {EFIH_COLOR};">{efih_img}</div>
                <div class="mini-logo-pill" style="background:#F9D616; border:1.5px solid {FWRY_COLOR};">{fwry_img}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_title:
        yrs = sorted(filtered_df["year"].dropna().unique().astype(int).tolist()) if (not filtered_df.empty and "year" in filtered_df.columns) else [2022, 2025]
        yr_txt = f"{min(yrs)}–{max(yrs)}" if yrs else "2022–2025"
        st.markdown(
            f"""
            <div class="dash-title-card">
                <div class="dash-title-main">{dashboard_title}</div>
                <div class="dash-title-sub">EFIH vs FWRY ({yr_txt})</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    for idx, (val_str, lbl_str) in enumerate(kpis):
        with kpi_cols[idx]:
            st.markdown(
                f'<div class="glass-kpi-card"><div class="glass-kpi-val">{val_str}</div><div class="glass-kpi-lbl">{lbl_str}</div></div>',
                unsafe_allow_html=True,
            )

    st.markdown('<div style="height: 14px;"></div>', unsafe_allow_html=True)
