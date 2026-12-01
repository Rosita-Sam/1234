# -*- coding: utf-8 -*-
"""
Created on Tue Nov 24 02:32:30 2026

@author: hp
"""
"""
Financial KPI Helpers, Period Filtering, Brand Colors & Logo Components.
"""
import base64
from pathlib import Path
from typing import Dict, List, Optional
import pandas as pd
import streamlit as st

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"

COMPANY_COLORS = {
    "EFIH": "#B40000",  # e-finance Brand Red
    "FWRY": "#1B4B57",  # Fawry Brand Yellow/Gold
}

COMPANY_LABELS = {
    "EFIH": "e-finance (EFIH)",
    "FWRY": "Fawry (FWRY)",
}


def get_image_base64(filename: str) -> Optional[str]:
    """Read an image from assets/ and return base64 data URI if available."""
    img_path = ASSETS_DIR / filename
    if not img_path.exists():
        # Try alternate extensions
        stem = img_path.stem
        for ext in [".png", ".jpg", ".jpeg", ".webp"]:
            alt = ASSETS_DIR / f"{stem}{ext}"
            if alt.exists():
                img_path = alt
                break
        else:
            return None
    ext = img_path.suffix.lower().lstrip(".")
    mime = "jpeg" if ext in {"jpg", "jpeg"} else ext
    encoded = base64.b64encode(img_path.read_bytes()).decode("utf-8")
    return f"data:image/{mime};base64,{encoded}"


def logo_html_tag(filename: str, alt_text: str, height_px: int = 54) -> str:
    """Return an HTML <img> tag for an asset logo, or a clean text badge fallback."""
    uri = get_image_base64(filename)
    if uri:
        return f'<img src="{uri}" alt="{alt_text}" style="height:{height_px}px; object-fit:contain; border-radius:6px;" />'
    return f'<span style="font-weight:700; font-size:0.9rem; color:#0B192C; padding:6px 12px; border:1px solid #CBD5E1; border-radius:8px; background:#FFFFFF;">{alt_text}</span>'


def inject_custom_css() -> None:
    """Load custom CSS styling from assets/style.css."""
    css_path = ASSETS_DIR / "style.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def render_page_header(title: str, subtitle: str) -> None:
    """Render standardized executive header banner with EFIH & FWRY logos."""
    efih_img = logo_html_tag("efih_logo.png", "e-finance", height_px=42)
    fwry_img = logo_html_tag("fwry_logo.png", "Fawry", height_px=42)
    st.markdown(
        f"""
        <div class="dashboard-header" style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:1rem;">
            <div>
                <h1 class="dashboard-title">{title}</h1>
                <p class="dashboard-subtitle">{subtitle}</p>
            </div>
            <div style="display:flex; align-items:center; gap:1rem;">
                {efih_img}
                {fwry_img}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def format_currency(val: float, decimals: int = 1, suffix: str = "M") -> str:
    """Format EGP millions cleanly, preserving negative signs."""
    if pd.isna(val):
        return "N/A"
    sign = "-" if val < 0 else ""
    return f"{sign}EGP {abs(val):,.{decimals}f}{suffix}"


def format_eps(val: float) -> str:
    """Format Earnings Per Share in EGP."""
    if pd.isna(val):
        return "N/A"
    sign = "-" if val < 0 else ""
    return f"{sign}EGP {abs(val):.2f}"


def format_pct(val: float, show_plus: bool = False) -> str:
    """Format percentage values with explicit sign handling."""
    if pd.isna(val):
        return "N/A"
    prefix = "+" if (show_plus and val > 0) else ""
    return f"{prefix}{val:.1f}%"


def render_kpi_card(
    label: str,
    value_str: str,
    delta_str: Optional[str] = None,
    delta_positive: Optional[bool] = None,
    company: Optional[str] = None,
) -> None:
    """Render a clean translucent light-gray KPI card."""
    badge_html = ""
    if company == "EFIH":
        badge_html = '<span class="kpi-badge badge-efih">e-finance (EFIH)</span>'
    elif company == "FWRY":
        badge_html = '<span class="kpi-badge badge-fwry">Fawry (FWRY)</span>'
    elif company:
        badge_html = f'<span class="kpi-badge badge-neutral">{company}</span>'

    delta_html = ""
    if delta_str:
        cls = "delta-neu"
        if delta_positive is True:
            cls = "delta-pos"
        elif delta_positive is False:
            cls = "delta-neg"
        delta_html = f'<div class="kpi-delta {cls}">{delta_str}</div>'

    st.markdown(
        f"""
        <div class="kpi-card">
            {badge_html}
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value_str}</div>
            {delta_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_global_sidebar(
    quarterly_df: pd.DataFrame,
    annual_df: pd.DataFrame,
    missing_files: List[str],
    validation_notes: List[str],
) -> Dict:
    """Render global filters and brand logos in the sidebar."""
    with st.sidebar:
        efih_img = logo_html_tag("efih_logo.png", "e-finance", height_px=34)
        fwry_img = logo_html_tag("fwry_logo.png", "Fawry", height_px=34)
        st.markdown(
            f"""
            <div style="background:rgba(248,250,252,0.92); padding:0.65rem; border-radius:10px; display:flex; justify-content:space-around; align-items:center; margin-bottom:0.75rem;">
                {efih_img}
                {fwry_img}
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("### Financial Analytics")
        st.caption("EFIH vs. FWRY Comparative Intelligence")
        st.divider()

        company_mode = st.radio(
            "Company Selection",
            options=["Both (EFIH & FWRY)", "EFIH Only", "FWRY Only"],
            index=0,
            key="global_company_mode",
        )
        selected_companies = (
            ["EFIH", "FWRY"]
            if company_mode == "Both (EFIH & FWRY)"
            else (["EFIH"] if company_mode == "EFIH Only" else ["FWRY"])
        )

        avail_years = sorted(quarterly_df["year"].unique().tolist())
        selected_years = st.multiselect(
            "Fiscal Years",
            options=avail_years,
            default=avail_years,
            key="global_years",
        )
        if not selected_years:
            selected_years = avail_years

        avail_quarters = ["Q1", "Q2", "Q3", "Q4"]
        selected_quarters = st.multiselect(
            "Quarters (for Quarterly Views)",
            options=avail_quarters,
            default=avail_quarters,
            key="global_quarters",
        )
        if not selected_quarters:
            selected_quarters = avail_quarters

        st.divider()
        st.markdown("**Data Integrity Status**")
        if missing_files:
            st.error(f"Missing {len(missing_files)} source file(s).")
            for m in missing_files:
                st.caption(f"- {m}")
        else:
            st.success("All 6 Excel source files verified & cached in SQLite Star Schema.")

        for note in validation_notes:
            st.warning(note)

    q_filtered = quarterly_df[
        (quarterly_df["company"].isin(selected_companies))
        & (quarterly_df["year"].isin(selected_years))
        & (quarterly_df["quarter"].isin(selected_quarters))
    ].copy()

    a_filtered = annual_df[
        (annual_df["company"].isin(selected_companies))
        & (annual_df["year"].isin(selected_years))
    ].copy()

    return {
        "companies": selected_companies,
        "years": selected_years,
        "quarters": selected_quarters,
        "quarterly_df": q_filtered,
        "annual_df": a_filtered,
    }


import streamlit as _st
from pathlib import Path as _Path

EFIH_COLOR = "#B40000"
FWRY_COLOR = "#1B4B57"

def inject_global_css():
    css_file = _Path(__file__).resolve().parent.parent / "assets" / "style.css"
    if css_file.exists():
        _st.markdown(f"<style>{css_file.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

def render_sidebar(notes=None):
    with _st.sidebar:
        _st.markdown("### EGX FinTech Analytics")
        _st.caption("Comparative Analysis: EFIH vs FWRY")
        if notes:
            _st.markdown("---")
            for n in notes:
                _st.caption(n)
