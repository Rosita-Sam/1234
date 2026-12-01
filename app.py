import base64
from pathlib import Path
import streamlit as st
from src.preprocessing import get_processed_data
from src.financial_metrics import inject_global_css, render_sidebar, EFIH_COLOR, FWRY_COLOR

st.set_page_config(
    page_title="EGX FinTech Analytics | EFIH vs FWRY",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

inject_global_css()
assets_folder = Path(__file__).resolve().parent / "assets"

def get_logo_img(exact_names, keywords, fallback_label, height_px=44):
    if assets_folder.exists():
        for name in exact_names:
            p = assets_folder / name
            if p.exists():
                mime = "image/webp" if p.suffix.lower() == ".webp" else "image/png"
                b64 = base64.b64encode(p.read_bytes()).decode("utf-8")
                return f'<img src="data:{mime};base64,{b64}" alt="{fallback_label}" style="max-height:{height_px}px; max-width:100%; object-fit:contain;" />'
        for p in sorted(assets_folder.iterdir()):
            if p.suffix.lower() in (".webp", ".png", ".jpg", ".jpeg") and "bg" not in p.name.lower() and "exchange" not in p.name.lower():
                if any(k in p.name.lower() for k in keywords):
                    mime = "image/webp" if p.suffix.lower() == ".webp" else "image/png"
                    b64 = base64.b64encode(p.read_bytes()).decode("utf-8")
                    return f'<img src="data:{mime};base64,{b64}" alt="{fallback_label}" style="max-height:{height_px}px; max-width:100%; object-fit:contain;" />'
    color = EFIH_COLOR if "finance" in fallback_label.lower() else (FWRY_COLOR if "fawry" in fallback_label.lower() else "#0B192C")
    return f'<span style="font-weight:800; font-size:0.95rem; color:{color};">{fallback_label}</span>'

bg_path = assets_folder / "egx_exchange_bg.png"
if bg_path.exists():
    b64_bg = base64.b64encode(bg_path.read_bytes()).decode("utf-8")
    st.markdown(
        f"""
        <style>
            .stApp {{
                background:
                    linear-gradient(rgba(15, 23, 42, 0.50), rgba(15, 23, 42, 0.50)),
                    url("data:image/png;base64,{b64_bg}") no-repeat center center fixed !important;
                background-size: cover !important;
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )

bundle = get_processed_data()
render_sidebar(bundle.get("notes", bundle.get("validation_notes", [])))

depi_logo = get_logo_img(["depi_logo.png", "depi_logo.webp"], ["depi", "rowwad", "digital"], "رواد مصر الرقمية (DEPI)", height_px=38)
mcit_logo = get_logo_img(["mcit_logo.png", "mcit_logo.webp"], ["mcit", "ministry", "telecom", "communications"], "وزارة الاتصالات وتكنولوجيا المعلومات", height_px=38)
efih_logo = get_logo_img(["efinance_logo.webp", "efih_logo.png"], ["efinance", "efih", "finance"], "e-finance", height_px=44)
fwry_logo = get_logo_img(["fawry_logo.webp", "fwry_logo.png"], ["fawry", "fwry"], "Fawry", height_px=44)

st.markdown(
    f"""
    <div class="cover-wrapper">
        <div class="cover-hero-card">
            <div class="gov-logos-bar">
                <div class="gov-logo-pill">{depi_logo}</div>
                <div style="text-align:center; font-family:'Cairo',sans-serif; color:#FFFFFF; font-size:0.86rem; font-weight:700; line-height:1.3;">
                    وزارة الاتصالات وتكنولوجيا المعلومات<br/>
                    مبادرة رواد مصر الرقمية (DEPI)
                </div>
                <div class="gov-logo-pill">{mcit_logo}</div>
            </div>
            <h1 class="cover-ar-title" dir="rtl">البورصة المصرية: مقارنة المؤشرات المالية لشركتي Fawry و E-Finance</h1>
            <div class="cover-en-subtitle">Egyptian Exchange (EGX): Comparative Financial Performance &amp; Econometric Analysis (2022 – 2025)</div>
            <div class="cover-vs-row">
                <div class="logo-box" style="background: #FFFFFF; border: 2.5px solid {EFIH_COLOR};">{efih_logo}</div>
                <span class="vs-badge">VS</span>
                <div class="logo-box" style="background: #F9D616; border: 2.5px solid {FWRY_COLOR};">{fwry_logo}</div>
            </div>
        </div>
        <div class="cover-team-card">
            <div style="display:flex; justify-content:space-between; align-items:stretch; gap:1.4rem; flex-wrap:wrap;">
                <div style="flex:0.85; min-width:210px; display:flex; flex-direction:column; justify-content:center; align-items:center; text-align:center;">
                    <div style="font-size:0.80rem; font-weight:700; color:#CBD5E1; text-transform:uppercase; letter-spacing:0.06em; margin-bottom:0.25rem;">
                        UNDER SUPERVISION OF
                    </div>
                    <div style="font-size:1.32rem; font-weight:800; color:#FFFFFF; line-height:1.2;">
                        Dr. Amal Mahmoud
                    </div>
                </div>
                <div style="width:1.5px; background:rgba(148, 184, 255, 0.28); border-radius:2px;"></div>
                <div style="flex:1.45; min-width:290px; text-align:left; padding-left:0.5rem;">
                    <div style="font-size:0.84rem; font-weight:800; color:#93C5FD; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:0.4rem;">
                        TEAM MEMBERS
                    </div>
                    <div style="display:grid; grid-template-columns:repeat(2, minmax(160px, 1fr)); gap:0.35rem 1.5rem; font-size:0.90rem; font-weight:700; color:#FFFFFF;">
                        <div>1. AML Abdelrady</div>
                        <div>4. Rokaya Mostafa</div>
                        <div>2. Ahmed Zaki</div>
                        <div>5. Nourhan Ghamry</div>
                        <div>3. Ahmed Abdelhady</div>
                        <div>6. Mohammad Hassan</div>
                    </div>
                </div>
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)
