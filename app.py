"""
UV-Vis Calibrator — Official Research Application
Department of Pharmaceutical Sciences (KUDOPS), Kumaun University, Nainital
"""

from __future__ import annotations

import base64
import io
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.ticker import AutoMinorLocator
import numpy as np
import pandas as pd
import streamlit as st
from fpdf import FPDF

try:
    import qrcode

    HAS_QRCODE = True
except ImportError:
    HAS_QRCODE = False

matplotlib.use("Agg")

# ---------------------------------------------------------------------------
# Institutional Branding, Citation & Constants
# ---------------------------------------------------------------------------
INSTITUTION_NAME = "Kumaun University, Nainital"
DEPARTMENT_NAME = "Department of Pharmaceutical Sciences (KUDOPS)"
DEVELOPER_NAME = "Puneet Joshi"
GUIDE_NAME = "Dr. Rajeshwar Kamal Kant Arya"
COAUTHOR_NAME = "Saksham Verma"  # Displayed in website header only
AUTHOR_EMAIL = "puneetjoc@gmail.com"
AUTHOR_LINKEDIN = "https://www.linkedin.com/in/puneetjoc/"
COPYRIGHT_YEAR = 2026

APP_URL = "https://uv-calibrator.streamlit.app"

APA_CITATION = (
    "Joshi, P., Arya, R. K. K., & Verma, S. (2026). UV-Vis Calibrator: Official Research "
    "Application for Spectrophotometry Calibration & Unknown Concentration Analysis "
    "(Version 1.0) [Computer software]. Department of Pharmaceutical Sciences (KUDOPS), "
    f"Kumaun University, Nainital. {APP_URL}"
)

GRAPH_ATTRIBUTION_TEXT = (
    f"Developed by {DEVELOPER_NAME} | KUDOPS, {INSTITUTION_NAME} - UV Calibrator"
)
COPYRIGHT_LINE_1 = (
    f"© {COPYRIGHT_YEAR} {DEVELOPER_NAME} & {GUIDE_NAME} | "
    f"{DEPARTMENT_NAME}, {INSTITUTION_NAME}."
)
COPYRIGHT_LINE_2 = "All Rights Reserved. Generated for academic and research use."

# Purely scientific & institutional intro (no personal contact details here)
APP_INTRO_TEXT = (
    f"Developed at the {DEPARTMENT_NAME}, {INSTITUTION_NAME}, UV-Vis Calibrator is an "
    "analytical web application designed for pharmaceutical and biochemical researchers to "
    "construct publication-ready UV-Vis calibration curves, evaluate point-by-point linearity, "
    "predict upcoming absorbance values, and determine unknown sample concentrations with "
    "instant high-resolution PNG and PDF exports."
)

ACK_TEXT = (
    "With gratitude to Almighty God, we sincerely thank the "
    f"{DEPARTMENT_NAME}, {INSTITUTION_NAME}, for its supportive academic environment, "
    f"and {GUIDE_NAME} for his valuable guidance and mentorship."
)

# Crisp Inline SVG Icons (Email & LinkedIn)
EMAIL_SVG_ICON = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="17" height="17" viewBox="0 0 24 24" '
    'fill="none" stroke="#0D9488" stroke-width="2.1" stroke-linecap="round" '
    'stroke-linejoin="round" style="vertical-align:middle;margin-right:6px;">'
    '<rect x="2" y="4" width="20" height="16" rx="2.5"></rect>'
    '<path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"></path>'
    "</svg>"
)

LINKEDIN_SVG_ICON = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="17" height="17" viewBox="0 0 24 24" '
    'style="vertical-align:middle;margin-right:6px;">'
    '<rect width="24" height="24" rx="4" fill="#0A66C2"/>'
    '<path fill="#FFFFFF" d="M6.94 8.5a1.56 1.56 0 1 1 0-3.12 1.56 1.56 0 0 1 0 3.12z'
    'M5.56 9.85h2.76V18.5H5.56V9.85zm4.49 0h2.64v1.18h.04c.37-.7 1.27-1.43 2.61-1.43 '
    '2.79 0 3.31 1.84 3.31 4.23v4.67h-2.76v-4.14c0-.99-.02-2.26-1.38-2.26-1.38 0-1.59 '
    '1.08-1.59 2.19v4.21H10.05V9.85z"/>'
    "</svg>"
)

R2_EXCELLENT_THRESHOLD = 0.995
R2_ACCEPTABLE_THRESHOLD = 0.980

CONCENTRATION_UNITS: List[str] = [
    "µg/mL",
    "ng/mL",
    "pg/mL",
    "mg/mL",
    "mM",
    "µM",
    "% w/v",
]

# Exact two-tailed 95% Student-t critical values for df = 1..30 (Prism-style 95% CI bands)
T_CRIT_95: Dict[int, float] = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571,
    6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
    11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131,
    16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086,
    21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060,
    26: 2.056, 27: 2.052, 28: 2.048, 29: 2.045, 30: 2.042,
}


# ---------------------------------------------------------------------------
# Logo & QR Code Helpers
# ---------------------------------------------------------------------------
def get_local_logo_path() -> Optional[Path]:
    app_dir = Path(__file__).resolve().parent
    for fname in ("ku_logo.png", "kudops_logo.png", "ku_logo.jpg", "ku_logo.jpeg"):
        p = app_dir / fname
        if p.exists():
            return p
    return None


def get_ku_logo_html() -> str:
    """Render official local Kumaun University logo if present, else a prominent KUDOPS crest."""
    logo_path = get_local_logo_path()
    if logo_path is not None:
        mime = "image/png" if logo_path.suffix.lower() == ".png" else "image/jpeg"
        b64 = base64.b64encode(logo_path.read_bytes()).decode("ascii")
        return (
            f'<img class="ku-header-logo ku-header-logo-raster" '
            f'src="data:{mime};base64,{b64}" alt="Kumaun University Logo" />'
        )

    svg = """
    <svg xmlns="http://www.w3.org/2000/svg" width="112" height="112" viewBox="0 0 120 120">
      <circle cx="60" cy="60" r="56" fill="#FFFFFF" stroke="#D4AF37" stroke-width="3.5"/>
      <circle cx="60" cy="60" r="49" fill="#0F2C59" stroke="#0D9488" stroke-width="2.2"/>
      <circle cx="60" cy="60" r="43" fill="none" stroke="#D4AF37" stroke-width="1" stroke-dasharray="3,2"/>
      <text x="60" y="33" text-anchor="middle" fill="#FBF6EC" font-family="Georgia, serif" font-size="9.5" font-weight="bold" letter-spacing="1.2">KU · NAINITAL</text>
      <path d="M34 50 L60 40 L86 50 L60 60 Z" fill="#D4AF37"/>
      <rect x="57" y="59" width="6" height="17" rx="2" fill="#FBF6EC"/>
      <circle cx="60" cy="79" r="3.5" fill="#0D9488"/>
      <text x="60" y="96" text-anchor="middle" fill="#D4AF37" font-family="Arial, sans-serif" font-size="11.5" font-weight="bold" letter-spacing="1.4">KUDOPS</text>
    </svg>
    """
    b64_svg = base64.b64encode(svg.strip().encode("utf-8")).decode("ascii")
    return f'<img class="ku-header-logo" src="data:image/svg+xml;base64,{b64_svg}" alt="Kumaun University KUDOPS Crest" />'


def generate_qr_png_bytes(url: str) -> Optional[bytes]:
    if not HAS_QRCODE:
        return None
    qr = qrcode.QRCode(version=1, box_size=5, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0F2C59", back_color="#FFFFFF")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Vibrant Scientific Palette & Responsive CSS (#0F2C59, #1D4ED8, #0D9488)
# ---------------------------------------------------------------------------
def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
            /* Hide sidebar and suppress ghosted/stale duplicate widgets during reruns */
            [data-testid="stSidebar"],
            [data-testid="collapsedControl"],
            [data-stale="true"] {
                display: none !important;
            }
            /* Prevent Streamlit top toolbar from overlapping the official header */
            .block-container {
                padding-top: 3.4rem !important;
                padding-bottom: 2.2rem !important;
                max-width: 1180px;
            }
            /* Prominent Official Institutional Header */
            .official-header {
                background: linear-gradient(135deg, #0F2C59 0%, #1D4ED8 65%, #0D9488 100%);
                color: #FFFFFF;
                padding: 1.5rem 1.85rem;
                border-radius: 14px;
                border-bottom: 4px solid #D4AF37;
                margin-bottom: 0.95rem;
                box-shadow: 0 10px 26px rgba(15, 44, 89, 0.22);
                display: flex;
                align-items: center;
                gap: 1.5rem;
                box-sizing: border-box;
                width: 100%;
            }
            .ku-header-logo {
                width: 112px;
                height: 112px;
                flex-shrink: 0;
                display: block;
            }
            .ku-header-logo-raster {
                object-fit: contain;
                border-radius: 50%;
                background: #FFFFFF;
                padding: 5px;
                border: 2.5px solid #D4AF37;
                box-sizing: border-box;
            }
            .header-text {
                flex: 1;
                min-width: 0;
                max-width: 100%;
            }
            .header-inst {
                font-size: clamp(0.84rem, 2.4vw, 1.05rem);
                text-transform: uppercase;
                letter-spacing: 0.06em;
                color: #FEF08A;
                font-weight: 700;
                margin-bottom: 0.3rem;
                word-break: normal;
                overflow-wrap: break-word;
                hyphens: none;
            }
            .header-title {
                font-size: clamp(1.6rem, 4.8vw, 2.55rem);
                font-weight: 800;
                color: #FFFFFF;
                margin: 0;
                line-height: 1.15;
                letter-spacing: -0.01em;
                word-break: normal;
                overflow-wrap: break-word;
                hyphens: none;
            }
            .header-credits {
                margin-top: 0.55rem;
                font-size: clamp(0.84rem, 2.2vw, 0.98rem);
                color: #E0F2FE;
                line-height: 1.5;
                word-break: normal;
                overflow-wrap: break-word;
            }
            .header-credits strong {
                color: #FFFFFF;
            }
            /* Clean Scientific Intro Card Below Header (No Personal Contact Info) */
            .intro-card {
                background: linear-gradient(90deg, #EFF6FF 0%, #F0FDFA 100%);
                border: 1px solid #BFDBFE;
                border-left: 5px solid #0D9488;
                border-radius: 10px;
                padding: 0.95rem 1.25rem;
                margin-bottom: 1.15rem;
                box-shadow: 0 2px 8px rgba(15, 44, 89, 0.05);
            }
            .intro-card p {
                margin: 0;
                font-size: 0.92rem;
                color: #0F2C59;
                line-height: 1.6;
                text-align: justify;
            }
            /* Section Subheader Accent Pill */
            .sec-heading {
                background: linear-gradient(90deg, #EFF6FF 0%, #F0FDFA 100%);
                border-left: 4px solid #1D4ED8;
                color: #0F2C59;
                padding: 0.45rem 0.85rem;
                border-radius: 6px;
                font-size: 1.02rem;
                font-weight: 700;
                margin: 0.25rem 0 0.75rem 0;
            }
            /* Crisp Non-Clipping Colorful Tab Bar */
            .stTabs [data-baseweb="tab-list"] {
                display: flex !important;
                flex-wrap: wrap;
                width: 100% !important;
                gap: 0.55rem;
                background-color: #EFF6FF;
                padding: 0.5rem 0.55rem 0 0.55rem;
                border-radius: 12px 12px 0 0;
                border-bottom: 2.5px solid #1D4ED8;
                margin-bottom: 1.1rem;
                box-sizing: border-box;
                overflow: visible !important;
            }
            .stTabs [data-baseweb="tab"] {
                flex: 1 1 auto !important;
                min-width: fit-content !important;
                justify-content: center !important;
                height: auto !important;
                min-height: 46px !important;
                border-radius: 10px 10px 0 0 !important;
                padding: 0.65rem 1.4rem !important;
                font-size: 0.98rem !important;
                font-weight: 700 !important;
                color: #0F2C59 !important;
                background-color: #FFFFFF !important;
                border: 1px solid #BFDBFE !important;
                border-bottom: none !important;
                overflow: visible !important;
                white-space: nowrap !important;
                transition: all 0.2s ease !important;
            }
            .stTabs [data-baseweb="tab"] > div,
            .stTabs [data-baseweb="tab"] p {
                overflow: visible !important;
                text-overflow: unset !important;
                white-space: nowrap !important;
            }
            .stTabs [data-baseweb="tab"]:hover {
                background-color: #DBEAFE !important;
                color: #1D4ED8 !important;
            }
            .stTabs [aria-selected="true"] {
                background: linear-gradient(135deg, #0F2C59 0%, #1D4ED8 100%) !important;
                color: #FFFFFF !important;
                border-color: #0F2C59 !important;
                box-shadow: 0 -2px 10px rgba(29, 78, 216, 0.22) !important;
            }
            .stTabs [aria-selected="true"] p {
                color: #FFFFFF !important;
            }
            .stTabs [data-baseweb="tab-highlight"] {
                display: none !important;
            }
            /* Vibrant Metric Cards */
            [data-testid="stMetric"] {
                background: linear-gradient(180deg, #FFFFFF 0%, #F0F7FF 100%);
                border: 1px solid #BFDBFE;
                border-top: 4px solid #0D9488;
                border-radius: 10px;
                padding: 0.72rem 0.95rem;
                box-shadow: 0 3px 8px rgba(15, 44, 89, 0.06);
            }
            [data-testid="stMetricLabel"] {
                color: #1E3A8A !important;
                font-weight: 700 !important;
            }
            [data-testid="stMetricValue"] {
                color: #0F2C59 !important;
                font-weight: 800 !important;
            }
            /* Interactive Download & Action Buttons */
            [data-testid="stDownloadButton"] button {
                background: linear-gradient(135deg, #1D4ED8 0%, #0D9488 100%) !important;
                color: #FFFFFF !important;
                border: none !important;
                border-radius: 9px !important;
                font-weight: 700 !important;
                box-shadow: 0 4px 10px rgba(29, 78, 216, 0.22) !important;
                transition: transform 0.15s ease, box-shadow 0.15s ease !important;
            }
            [data-testid="stDownloadButton"] button:hover {
                transform: translateY(-1px);
                box-shadow: 0 6px 14px rgba(13, 148, 136, 0.30) !important;
            }
            [data-testid="stButton"] button {
                border-radius: 9px !important;
                font-weight: 700 !important;
                border: 1px solid #FCA5A5 !important;
                background-color: #FEF2F2 !important;
                color: #B91C1C !important;
                white-space: nowrap !important;
                padding: 0.45rem 0.9rem !important;
            }
            [data-testid="stButton"] button:hover {
                background-color: #FEE2E2 !important;
                border-color: #EF4444 !important;
            }
            .eq-card {
                background: linear-gradient(90deg, #EFF6FF 0%, #F0FDFA 100%);
                border: 1px solid #93C5FD;
                border-left: 5px solid #1D4ED8;
                border-radius: 10px;
                padding: 0.85rem 1.05rem;
                margin-bottom: 0.9rem;
                box-shadow: 0 3px 10px rgba(29, 78, 216, 0.08);
            }
            .eq-card .eq-title {
                font-size: 0.75rem;
                text-transform: uppercase;
                letter-spacing: 0.06em;
                color: #0D9488;
                font-weight: 800;
                margin-bottom: 0.2rem;
            }
            .eq-card .eq-formula {
                font-size: 1.24rem;
                font-weight: 800;
                color: #0F2C59;
                font-family: "Courier New", monospace;
            }
            .status-badge {
                display: inline-block;
                padding: 0.28rem 0.78rem;
                border-radius: 999px;
                font-size: 0.80rem;
                font-weight: 700;
            }
            .badge-green {
                background-color: #CCFBF1;
                color: #0F766E;
                border: 1px solid #5EEAD4;
            }
            .badge-amber {
                background-color: #FEF3C7;
                color: #B45309;
                border: 1px solid #FCD34D;
            }
            .badge-red {
                background-color: #FEE2E2;
                color: #B91C1C;
                border: 1px solid #FCA5A5;
            }
            .simple-box {
                background-color: #EFF6FF;
                border: 1px solid #93C5FD;
                border-left: 4px solid #1D4ED8;
                border-radius: 8px;
                padding: 0.78rem 1.0rem;
                margin-bottom: 0.75rem;
                font-size: 0.94rem;
                color: #0F2C59;
            }
            .simple-box-warn {
                background-color: #FEF3C7;
                border: 1px solid #FCD34D;
                border-left: 4px solid #D97706;
                border-radius: 8px;
                padding: 0.78rem 1.0rem;
                margin-bottom: 0.75rem;
                font-size: 0.94rem;
                color: #92400E;
            }
            .simple-box-ok {
                background-color: #CCFBF1;
                border: 1px solid #5EEAD4;
                border-left: 4px solid #0D9488;
                border-radius: 8px;
                padding: 0.78rem 1.0rem;
                margin-bottom: 0.75rem;
                font-size: 0.94rem;
                color: #0F766E;
            }
            .helper-note {
                background-color: #F0F7FF;
                border: 1px solid #BFDBFE;
                border-left: 4px solid #0D9488;
                padding: 0.72rem 1.0rem;
                border-radius: 8px;
                font-size: 0.85rem;
                color: #1E3A8A;
                margin-bottom: 1.0rem;
                line-height: 1.55;
                text-align: justify;
            }
            /* Citation Card */
            .cite-header {
                margin-top: 2.0rem;
                background: linear-gradient(90deg, #0F2C59 0%, #1D4ED8 100%);
                color: #FFFFFF;
                padding: 0.55rem 1.05rem;
                border-radius: 10px 10px 0 0;
                font-size: 0.98rem;
                font-weight: 700;
            }
            /* Acknowledgements & Author Contact Card */
            .ack-box {
                margin-top: 1.35rem;
                background: linear-gradient(90deg, #F0FDFA 0%, #FFFFFF 100%);
                border: 1px solid #99F6E4;
                border-left: 5px solid #0D9488;
                border-radius: 10px;
                padding: 1.05rem 1.3rem;
            }
            .ack-box h4 {
                margin: 0 0 0.45rem 0;
                color: #0F2C59;
                font-size: 1.04rem;
                font-weight: 800;
            }
            .ack-box p {
                margin: 0;
                color: #1E293B;
                font-size: 0.90rem;
                line-height: 1.6;
                text-align: justify;
            }
            .ack-contact {
                margin-top: 0.75rem;
                padding-top: 0.6rem;
                border-top: 1px dashed #99F6E4;
                font-size: 0.88rem;
                color: #0F2C59;
                display: flex;
                flex-wrap: wrap;
                gap: 1.15rem;
                align-items: center;
            }
            .ack-contact a {
                color: #1D4ED8;
                font-weight: 700;
                text-decoration: none;
                display: inline-flex;
                align-items: center;
            }
            .ack-contact a:hover {
                text-decoration: underline;
            }
            .footer-bar {
                margin-top: 1.25rem;
                padding-top: 0.85rem;
                border-top: 1px solid #CBD5E1;
                text-align: center;
                color: #475569;
                font-size: 0.82rem;
                line-height: 1.5;
            }
            [data-testid="stDataFrame"],
            [data-testid="stDataEditor"] {
                width: 100% !important;
                max-width: 100% !important;
            }
            /* Mobile & small-screen responsive layout (Android / <= 768px) */
            @media (max-width: 768px) {
                .block-container {
                    padding-top: 3.1rem !important;
                    padding-left: 0.7rem !important;
                    padding-right: 0.7rem !important;
                }
                .official-header {
                    flex-direction: column;
                    text-align: center;
                    align-items: center;
                    padding: 1.2rem 1rem;
                    gap: 0.7rem;
                }
                .ku-header-logo {
                    width: 68px !important;
                    height: 68px !important;
                    margin: 0 auto;
                }
                .header-text {
                    width: 100%;
                }
                .intro-card {
                    padding: 0.85rem 0.95rem;
                }
                .ack-contact {
                    flex-direction: column;
                    align-items: flex-start;
                    gap: 0.45rem;
                }
                .stTabs [data-baseweb="tab-list"] {
                    flex-direction: column !important;
                    gap: 0.45rem;
                    padding: 0.45rem;
                    border-radius: 12px;
                    border-bottom: none;
                }
                .stTabs [data-baseweb="tab"] {
                    width: 100% !important;
                    flex: 1 1 100% !important;
                    border-radius: 10px !important;
                    border: 1px solid #BFDBFE !important;
                    padding: 0.6rem 1rem !important;
                    font-size: 0.92rem !important;
                    white-space: normal !important;
                    text-align: center;
                }
                .stTabs [data-baseweb="tab"] p {
                    white-space: normal !important;
                }
                [data-testid="stHorizontalBlock"] {
                    flex-wrap: wrap !important;
                    gap: 0.65rem !important;
                }
                [data-testid="stHorizontalBlock"] > [data-testid="column"],
                [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
                    min-width: 100% !important;
                    width: 100% !important;
                    flex: 1 1 100% !important;
                }
                [data-testid="stDownloadButton"] button,
                [data-testid="stButton"] button {
                    width: 100% !important;
                    white-space: normal !important;
                    height: auto !important;
                    min-height: 2.7rem;
                }
                .eq-card .eq-formula {
                    font-size: 1.05rem;
                    overflow-wrap: break-word;
                }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Analytical & Statistical Engine
# ---------------------------------------------------------------------------
def format_equation(slope: float, intercept: float) -> str:
    sign = "+" if intercept >= 0 else "-"
    return f"Y = {slope:.4f}X {sign} {abs(intercept):.4f}"


def compute_linear_regression(
    x_vals: np.ndarray,
    y_vals: np.ndarray,
    outlier_z_threshold: float = 2.0,
    rel_dev_threshold_pct: float = 5.0,
) -> Optional[Dict[str, Any]]:
    if len(x_vals) < 2 or len(y_vals) < 2:
        return None
    if np.allclose(x_vals, x_vals[0]):
        return None

    n = len(x_vals)
    x_mean = float(np.mean(x_vals))
    y_mean = float(np.mean(y_vals))

    s_xx = float(np.sum((x_vals - x_mean) ** 2))
    s_xy = float(np.sum((x_vals - x_mean) * (y_vals - y_mean)))
    s_yy = float(np.sum((y_vals - y_mean) ** 2))

    if s_xx == 0.0:
        return None

    slope = s_xy / s_xx
    intercept = y_mean - slope * x_mean
    y_pred = slope * x_vals + intercept
    residuals = y_vals - y_pred

    ss_res = float(np.sum(residuals ** 2))
    r_squared = (
        1.0
        if (s_yy == 0.0 and ss_res == 0.0)
        else (0.0 if s_yy == 0.0 else max(0.0, min(1.0, 1.0 - ss_res / s_yy)))
    )

    s_err = float(np.sqrt(ss_res / (n - 2))) if n > 2 else 0.0
    slope_se = s_err / float(np.sqrt(s_xx)) if n > 2 else 0.0

    y_span = float(np.max(y_vals) - np.min(y_vals))
    std_residuals = residuals / s_err if s_err > 1e-12 else np.zeros_like(residuals)
    pct_dev = np.where(np.abs(y_pred) > 1e-9, (residuals / y_pred) * 100.0, 0.0)

    abs_floor = max(0.005 * y_span, 1e-4)
    outlier_flags = [
        bool(
            n >= 4
            and abs(float(residuals[i])) > abs_floor
            and (
                abs(float(std_residuals[i])) > outlier_z_threshold
                or abs(float(pct_dev[i])) > rel_dev_threshold_pct
            )
        )
        for i in range(n)
    ]

    sorted_x = np.sort(x_vals)
    diffs = np.diff(sorted_x)
    pos_diffs = diffs[diffs > 0]
    step_x = float(np.median(pos_diffs)) if len(pos_diffs) > 0 else 1.0
    next_x = float(sorted_x[-1] + step_x)
    next_y_pred = float(slope * next_x + intercept)

    return {
        "n": n,
        "x_mean": x_mean,
        "s_xx": s_xx,
        "slope": float(slope),
        "intercept": float(intercept),
        "slope_se": float(slope_se),
        "s_err": float(s_err),
        "r_squared": float(r_squared),
        "equation": format_equation(slope, intercept),
        "x_min": float(np.min(x_vals)),
        "x_max": float(np.max(x_vals)),
        "y_min": float(np.min(y_vals)),
        "y_max": float(np.max(y_vals)),
        "y_pred": y_pred,
        "residuals": residuals,
        "std_residuals": std_residuals,
        "pct_dev": pct_dev,
        "outlier_flags": outlier_flags,
        "outlier_count": int(sum(outlier_flags)),
        "step_x": step_x,
        "next_x": next_x,
        "next_y_pred": next_y_pred,
    }


def make_blank_calib_df(rows: int = 1) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Concentration": [np.nan] * rows,
            "Absorbance (AU)": [np.nan] * rows,
        },
        dtype="float64",
    )


def make_blank_unknown_df(rows: int = 1) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Sample ID": [""] * rows,
            "Absorbance (AU)": pd.Series([np.nan] * rows, dtype="float64"),
            "Dilution Factor": pd.Series([1.00] * rows, dtype="float64"),
        }
    )


def extract_xy(df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
    if df is None or df.empty or df.shape[1] < 2:
        return np.array([]), np.array([])
    x_s = pd.to_numeric(df.iloc[:, 0], errors="coerce")
    y_s = pd.to_numeric(df.iloc[:, 1], errors="coerce")
    mask = x_s.notna() & y_s.notna()
    if not mask.any():
        return np.array([]), np.array([])
    return np.round(x_s[mask].to_numpy(dtype=float), 2), y_s[mask].to_numpy(dtype=float)


def evaluate_unknown_samples(
    unknown_df: pd.DataFrame,
    reg: Dict[str, Any],
    conc_unit: str,
) -> pd.DataFrame:
    if unknown_df is None or unknown_df.empty:
        return pd.DataFrame()

    slope = reg["slope"]
    intercept = reg["intercept"]
    y_min, y_max = reg["y_min"], reg["y_max"]

    rows: List[Dict[str, Any]] = []
    for idx, row in unknown_df.iterrows():
        abs_val = pd.to_numeric(row.get("Absorbance (AU)"), errors="coerce")
        if pd.isna(abs_val):
            continue
        raw_id = row.get("Sample ID", "")
        sample_id = str(raw_id).strip() if (raw_id is not None and not pd.isna(raw_id)) else ""
        if not sample_id:
            sample_id = f"Sample-{idx + 1}"

        df_factor = pd.to_numeric(row.get("Dilution Factor", 1.0), errors="coerce")
        df_factor = 1.0 if (pd.isna(df_factor) or df_factor <= 0) else float(df_factor)
        abs_val = float(abs_val)

        diluted_conc = (abs_val - intercept) / slope if abs(slope) > 1e-12 else np.nan
        final_conc = diluted_conc * df_factor if not np.isnan(diluted_conc) else np.nan

        if abs_val < y_min:
            range_status = "Below Curve"
        elif abs_val > y_max:
            range_status = "Above Curve"
        else:
            range_status = "Within Range"

        rows.append(
            {
                "Sample ID": sample_id,
                "Absorbance (AU)": round(abs_val, 4),
                "Dilution Factor": round(df_factor, 2),
                f"Diluted Conc. ({conc_unit})": round(diluted_conc, 2) if not np.isnan(diluted_conc) else np.nan,
                f"Final Conc. ({conc_unit})": round(final_conc, 2) if not np.isnan(final_conc) else np.nan,
                "Range Status": range_status,
            }
        )

    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# GraphPad Prism-Style Publication Plots (Croppable Attribution Below X-Axis)
# ---------------------------------------------------------------------------
def _apply_prism_axes(ax: plt.Axes) -> None:
    ax.set_facecolor("#FFFFFF")
    ax.grid(False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_color("#000000")
    ax.spines["left"].set_linewidth(1.6)
    ax.spines["bottom"].set_linewidth(1.6)

    ax.xaxis.set_minor_locator(AutoMinorLocator(2))
    ax.yaxis.set_minor_locator(AutoMinorLocator(2))
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=6,
        width=1.4,
        colors="#000000",
        labelsize=10,
        pad=5,
    )
    ax.tick_params(
        axis="both",
        which="minor",
        direction="out",
        length=3.2,
        width=1.1,
        colors="#000000",
    )
    for lbl in ax.get_xticklabels() + ax.get_yticklabels():
        lbl.set_fontweight("bold")
        lbl.set_fontfamily("DejaVu Sans")


def build_prism_calibration_figure(
    x_vals: np.ndarray,
    y_vals: np.ndarray,
    reg: Dict[str, Any],
    calib_name: str,
    x_label: str,
    wavelength_nm: float,
    show_ci_band: bool = True,
    show_deviations: bool = True,
) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(7.6, 5.2), dpi=160)
    fig.patch.set_facecolor("#FFFFFF")
    _apply_prism_axes(ax)

    x_span = max(reg["x_max"] - reg["x_min"], 1.0)
    x_line = np.linspace(max(0.0, reg["x_min"] - 0.04 * x_span), reg["x_max"] + 0.04 * x_span, 240)
    y_line = reg["slope"] * x_line + reg["intercept"]

    ax.plot(
        x_line,
        y_line,
        color="#000000",
        linewidth=1.9,
        linestyle="-",
        label="Linear regression",
        zorder=3,
    )

    if show_ci_band and reg["n"] >= 3 and reg["s_err"] > 0 and reg["s_xx"] > 0:
        t_crit = T_CRIT_95.get(reg["n"] - 2, 1.96)
        se_fit = reg["s_err"] * np.sqrt((1.0 / reg["n"]) + ((x_line - reg["x_mean"]) ** 2) / reg["s_xx"])
        ci_half = t_crit * se_fit
        ax.plot(
            x_line, y_line + ci_half, color="#000000", linewidth=1.0,
            linestyle="--", alpha=0.72, label="95% CI band", zorder=2,
        )
        ax.plot(
            x_line, y_line - ci_half, color="#000000", linewidth=1.0,
            linestyle="--", alpha=0.72, zorder=2,
        )

    flags = np.array(reg["outlier_flags"], dtype=bool)
    if show_deviations and np.any(flags):
        normal_mask = ~flags
        if np.any(normal_mask):
            ax.scatter(
                x_vals[normal_mask], y_vals[normal_mask], color="#000000",
                edgecolors="#000000", linewidths=1.0, s=52, label="Standards", zorder=5,
            )
        ax.scatter(
            x_vals[flags], y_vals[flags], facecolors="#FFFFFF", edgecolors="#C5221F",
            marker="D", linewidths=1.8, s=64, label="Deviation point", zorder=6,
        )
    else:
        ax.scatter(
            x_vals, y_vals, color="#000000", edgecolors="#000000",
            linewidths=1.0, s=52, label="Standards", zorder=5,
        )

    box_x = 0.04 if reg["slope"] >= 0 else 0.96
    box_ha = "left" if reg["slope"] >= 0 else "right"
    ax.text(
        box_x,
        0.95,
        f"{reg['equation']}\nR² = {reg['r_squared']:.5f}\nn = {reg['n']}",
        transform=ax.transAxes,
        fontsize=9.6,
        fontfamily="DejaVu Sans",
        fontweight="bold",
        color="#000000",
        va="top",
        ha=box_ha,
        bbox={
            "boxstyle": "square,pad=0.45",
            "facecolor": "#FFFFFF",
            "edgecolor": "#000000",
            "linewidth": 0.9,
            "alpha": 0.96,
        },
        zorder=7,
    )

    title_str = f"{calib_name.strip() or 'UV-Vis Calibration'} (λ = {wavelength_nm:.1f} nm)"
    ax.set_title(title_str, fontsize=12.0, fontweight="bold", fontfamily="DejaVu Sans", color="#000000", pad=12)
    ax.set_xlabel(x_label, fontsize=11.0, fontweight="bold", fontfamily="DejaVu Sans", color="#000000", labelpad=8)
    ax.set_ylabel("Absorbance (AU)", fontsize=11.0, fontweight="bold", fontfamily="DejaVu Sans", color="#000000", labelpad=8)

    legend_loc = "lower right" if reg["slope"] >= 0 else "lower left"
    ax.legend(
        loc=legend_loc,
        frameon=False,
        prop={"family": "DejaVu Sans", "weight": "bold", "size": 8.8},
    )

    fig.tight_layout(rect=[0, 0.06, 1, 1])
    fig.text(
        0.5,
        0.015,
        GRAPH_ATTRIBUTION_TEXT,
        ha="center",
        va="bottom",
        fontsize=8.2,
        fontstyle="italic",
        color="#64748B",
    )
    return fig


def build_prism_residual_figure(
    x_vals: np.ndarray,
    reg: Dict[str, Any],
    x_label: str,
    show_deviations: bool = True,
) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(7.6, 3.2), dpi=150)
    fig.patch.set_facecolor("#FFFFFF")
    _apply_prism_axes(ax)

    ax.axhline(0.0, color="#000000", linestyle="--", linewidth=1.2, zorder=1)
    flags = np.array(reg["outlier_flags"], dtype=bool)
    res = reg["residuals"]

    if show_deviations and np.any(flags):
        if np.any(~flags):
            ax.scatter(x_vals[~flags], res[~flags], color="#000000", s=46, label="Linear", zorder=4)
        ax.scatter(
            x_vals[flags], res[flags], facecolors="#FFFFFF", edgecolors="#C5221F",
            marker="D", linewidths=1.7, s=58, label="Deviation", zorder=5,
        )
    else:
        ax.scatter(x_vals, res, color="#000000", s=46, label="Residuals", zorder=4)

    ax.set_title("Residual Plot (Observed - Predicted)", fontsize=10.5, fontweight="bold", color="#000000", pad=8)
    ax.set_xlabel(x_label, fontsize=9.8, fontweight="bold", color="#000000", labelpad=6)
    ax.set_ylabel("Residual (AU)", fontsize=9.8, fontweight="bold", color="#000000", labelpad=6)
    ax.legend(frameon=False, fontsize=8.5, loc="upper right")
    fig.tight_layout(rect=[0, 0.08, 1, 1])
    fig.text(
        0.5,
        0.015,
        GRAPH_ATTRIBUTION_TEXT,
        ha="center",
        va="bottom",
        fontsize=7.6,
        fontstyle="italic",
        color="#64748B",
    )
    return fig


def figure_to_png_bytes(fig: plt.Figure, dpi: int = 300) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight", facecolor="#FFFFFF")
    buf.seek(0)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Section-Wise PDF Report Generator (Clean Intro + APA Citation + Ack + QR)
# ---------------------------------------------------------------------------
def pdf_safe(text: Any) -> str:
    s = str(text)
    replacements = {
        "—": "-",
        "–": "-",
        "≥": ">=",
        "≤": "<=",
        "λ": "lambda",
        "₀": "0",
        "₅": "5",
        "×": "x",
        "•": "-",
        "·": "-",
        "’": "'",
        "‘": "'",
        "“": '"',
        "”": '"',
        "⚠": "!",
        "✓": "OK",
    }
    for src, dst in replacements.items():
        s = s.replace(src, dst)
    return s.encode("latin-1", "replace").decode("latin-1")


class KUDOPSReportPDF(FPDF):
    def __init__(self) -> None:
        super().__init__(orientation="P", unit="mm", format="A4")
        self.set_auto_page_break(auto=True, margin=22)

    def footer(self) -> None:
        self.set_y(-18)
        self.set_draw_color(200, 210, 220)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(1.6)
        self.set_font("Helvetica", "I", 7.0)
        self.set_text_color(85, 98, 114)
        self.cell(0, 4.2, pdf_safe(COPYRIGHT_LINE_1), align="C", ln=True)
        self.cell(165, 4.2, pdf_safe(COPYRIGHT_LINE_2), align="L")
        self.set_font("Helvetica", "B", 7.2)
        self.cell(0, 4.2, f"Page {self.page_no()} of {{nb}}", align="R")


def _draw_pdf_header_and_intro(
    pdf: KUDOPSReportPDF,
    report_subtitle: str,
    calib_name: str,
    wavelength_nm: float,
) -> None:
    logo_path = get_local_logo_path()
    pdf.set_fill_color(15, 44, 89)
    pdf.rect(10, 10, 190, 25, style="F")
    text_x = 14
    if logo_path is not None:
        try:
            pdf.image(str(logo_path), x=13, y=12.5, w=20, h=20)
            text_x = 36
        except Exception:
            text_x = 14

    pdf.set_xy(text_x, 12.5)
    pdf.set_text_color(254, 240, 138)
    pdf.set_font("Helvetica", "B", 8.0)
    pdf.cell(0, 4.5, pdf_safe(f"{DEPARTMENT_NAME} | {INSTITUTION_NAME}"), ln=True)

    pdf.set_x(text_x)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 12.5)
    pdf.cell(0, 6.5, pdf_safe(f"UV-Vis Calibrator - {report_subtitle}"), ln=True)

    pdf.set_x(text_x)
    pdf.set_font("Helvetica", "", 8.0)
    pdf.set_text_color(224, 242, 254)
    pdf.cell(
        0,
        4.8,
        pdf_safe(
            f"Calibration: {calib_name.strip() or 'UV-Vis Calibration'}  |  Wavelength: {wavelength_nm:.1f} nm  |  "
            f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        ),
        ln=True,
    )

    # Purely institutional intro box + clickable Web App URL + QR code (no author contact here)
    box_top = 37.5
    qr_bytes = generate_qr_png_bytes(APP_URL)
    box_h = 27.0

    pdf.set_fill_color(239, 246, 255)
    pdf.set_draw_color(191, 219, 254)
    pdf.rect(10, box_top, 190, box_h, style="DF")

    text_w = 155.0 if qr_bytes is not None else 184.0
    pdf.set_xy(13, box_top + 2.2)
    pdf.set_font("Helvetica", "", 7.6)
    pdf.set_text_color(30, 41, 59)
    pdf.multi_cell(text_w, 3.9, pdf_safe(APP_INTRO_TEXT))

    pdf.set_xy(13, box_top + 21.0)
    pdf.set_font("Helvetica", "B", 7.6)
    pdf.set_text_color(15, 44, 89)
    pdf.cell(17, 4.2, "Web App: ")
    pdf.set_text_color(29, 78, 216)
    pdf.set_font("Helvetica", "U", 7.6)
    pdf.cell(text_w - 17, 4.2, pdf_safe(APP_URL), link=APP_URL)

    if qr_bytes is not None:
        pdf.image(io.BytesIO(qr_bytes), x=173, y=box_top + 1.8, w=21, h=21)
        pdf.set_xy(170, box_top + 22.8)
        pdf.set_font("Helvetica", "", 6.2)
        pdf.set_text_color(71, 85, 105)
        pdf.cell(27, 3.2, "Scan to open app", align="C")

    pdf.set_y(box_top + box_h + 4.5)


def _draw_pdf_citation_and_ack(pdf: KUDOPSReportPDF) -> None:
    """Append APA 7th Citation and Acknowledgements (with Author Contact) to the end of each PDF."""
    if pdf.get_y() > 218:
        pdf.add_page()
    pdf.ln(3.0)

    # How to Cite (APA 7th Edition)
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.set_text_color(15, 44, 89)
    pdf.cell(0, 5.5, "How to Cite This Tool (APA 7th Edition)", ln=True)
    cite_y = pdf.get_y()
    pdf.set_fill_color(239, 246, 255)
    pdf.set_draw_color(147, 197, 253)
    pdf.set_font("Helvetica", "", 7.5)
    pdf.set_text_color(30, 41, 59)
    pdf.multi_cell(190, 4.0, pdf_safe(APA_CITATION), border=1, fill=True)
    pdf.ln(2.5)

    # Acknowledgements + Author Contact Details (exclusively here)
    if pdf.get_y() > 240:
        pdf.add_page()
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.set_text_color(13, 148, 136)
    pdf.cell(0, 5.5, "Acknowledgements & Author Contact", ln=True)
    pdf.set_fill_color(240, 253, 250)
    pdf.set_draw_color(153, 246, 228)
    ack_y = pdf.get_y()
    pdf.rect(10, ack_y, 190, 18.5, style="DF")

    pdf.set_xy(13, ack_y + 2.0)
    pdf.set_font("Helvetica", "", 7.5)
    pdf.set_text_color(30, 41, 59)
    pdf.multi_cell(184, 3.8, pdf_safe(ACK_TEXT))

    pdf.set_xy(13, ack_y + 12.2)
    pdf.set_font("Helvetica", "B", 7.5)
    pdf.set_text_color(15, 44, 89)
    pdf.cell(34, 4.2, pdf_safe(f"Author: {DEVELOPER_NAME}   |"))
    pdf.cell(12, 4.2, " Email: ")
    pdf.set_text_color(29, 78, 216)
    pdf.set_font("Helvetica", "U", 7.5)
    pdf.cell(42, 4.2, pdf_safe(AUTHOR_EMAIL), link=f"mailto:{AUTHOR_EMAIL}")
    pdf.set_font("Helvetica", "B", 7.5)
    pdf.set_text_color(15, 44, 89)
    pdf.cell(18, 4.2, " | LinkedIn: ")
    pdf.set_text_color(29, 78, 216)
    pdf.set_font("Helvetica", "U", 7.5)
    pdf.cell(74, 4.2, pdf_safe(AUTHOR_LINKEDIN), link=AUTHOR_LINKEDIN)
    pdf.set_y(ack_y + 20.0)


def _draw_pdf_table(
    pdf: FPDF,
    headers: List[str],
    rows: List[List[str]],
    col_widths: List[float],
    aligns: Optional[List[str]] = None,
    highlight_col_idx: Optional[int] = None,
) -> None:
    if aligns is None:
        aligns = ["C"] * len(headers)

    pdf.set_fill_color(15, 44, 89)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 8.0)
    for h, w, a in zip(headers, col_widths, aligns):
        pdf.cell(w, 6.8, pdf_safe(h)[:26], border=1, align=a, fill=True)
    pdf.ln()

    for r_idx, row in enumerate(rows):
        base_fill = r_idx % 2 == 1
        for c_idx, (val, w, a) in enumerate(zip(row, col_widths, aligns)):
            if highlight_col_idx is not None and c_idx == highlight_col_idx:
                pdf.set_fill_color(204, 251, 241)
                pdf.set_text_color(15, 118, 110)
                pdf.set_font("Helvetica", "B", 8.0)
                fill = True
            else:
                pdf.set_fill_color(245, 248, 252)
                pdf.set_text_color(20, 30, 45)
                pdf.set_font("Helvetica", "", 7.8)
                fill = base_fill
            pdf.cell(w, 6.0, pdf_safe(val)[:26], border=1, align=a, fill=fill)
        pdf.ln()


def generate_calibration_pdf(
    calib_name: str,
    conc_unit: str,
    wavelength_nm: float,
    reg: Dict[str, Any],
    x_vals: np.ndarray,
    y_vals: np.ndarray,
    plot_png_bytes: bytes,
) -> bytes:
    """Section 1 only PDF: Calibration Curve & Standards."""
    pdf = KUDOPSReportPDF()
    pdf.alias_nb_pages()
    pdf.add_page()
    _draw_pdf_header_and_intro(pdf, "Calibration Curve Report", calib_name, wavelength_nm)

    pdf.set_font("Helvetica", "B", 10.2)
    pdf.set_text_color(15, 44, 89)
    pdf.cell(0, 6.5, "Regression Summary", ln=True)

    r2 = reg["r_squared"]
    status = "PASS (R² >= 0.995)" if r2 >= R2_EXCELLENT_THRESHOLD else ("MODERATE" if r2 >= R2_ACCEPTABLE_THRESHOLD else "POOR (R² < 0.980)")
    _draw_pdf_table(
        pdf,
        headers=["Parameter", "Value", "Parameter", "Value"],
        rows=[
            ["Equation", reg["equation"], "R² Value", f"{r2:.5f}"],
            ["Slope (m)", f"{reg['slope']:.5f}", "Y-Intercept (c)", f"{reg['intercept']:.5f}"],
            ["Standards (n)", str(reg["n"]), "Linearity Status", status],
        ],
        col_widths=[36, 59, 38, 57],
        aligns=["L", "L", "L", "L"],
    )
    pdf.ln(3.5)

    pdf.set_font("Helvetica", "B", 10.2)
    pdf.set_text_color(15, 44, 89)
    pdf.cell(0, 6.5, "Standard Calibration Plot", ln=True)
    pdf.image(io.BytesIO(plot_png_bytes), x=18, w=174)
    pdf.ln(3.0)

    if pdf.get_y() > 225:
        pdf.add_page()
    pdf.set_font("Helvetica", "B", 10.2)
    pdf.set_text_color(15, 44, 89)
    pdf.cell(0, 6.5, f"Calibration Standards ({conc_unit} vs. Absorbance)", ln=True)

    rows = [[f"{float(xv):.2f}", f"{float(yv):.4f}"] for xv, yv in zip(x_vals, y_vals)]
    _draw_pdf_table(
        pdf,
        headers=[f"Concentration ({conc_unit})", "Absorbance (AU)"],
        rows=rows,
        col_widths=[95.0, 95.0],
    )

    _draw_pdf_citation_and_ack(pdf)

    out = pdf.output()
    return bytes(out) if isinstance(out, (bytes, bytearray)) else out.encode("latin-1")


def generate_linearity_pdf(
    calib_name: str,
    conc_unit: str,
    wavelength_nm: float,
    reg: Dict[str, Any],
    z_thresh: float,
    pct_thresh: float,
    target_x: float,
    pred_y: float,
    diag_df: pd.DataFrame,
    res_png_bytes: bytes,
) -> bytes:
    """Section 2 only PDF: Linearity Diagnostics & Next-Step Predictor."""
    pdf = KUDOPSReportPDF()
    pdf.alias_nb_pages()
    pdf.add_page()
    _draw_pdf_header_and_intro(pdf, "Linearity & Predictor Report", calib_name, wavelength_nm)

    pdf.set_font("Helvetica", "B", 10.2)
    pdf.set_text_color(15, 44, 89)
    pdf.cell(0, 6.5, "Linearity Settings & Next-Step Prediction", ln=True)
    _draw_pdf_table(
        pdf,
        headers=["Parameter", "Value", "Parameter", "Value"],
        rows=[
            ["Equation", reg["equation"], "R² Value", f"{reg['r_squared']:.5f}"],
            ["Std. Residual Cutoff", f"{z_thresh:.1f} sigma", "Relative Dev. Cutoff", f"{pct_thresh:.1f}%"],
            ["Target Conc.", f"{target_x:.2f} {conc_unit}", "Predicted Absorbance", f"{pred_y:.4f} AU"],
            ["Flagged Points", str(reg["outlier_count"]), "Auto Step (Delta X)", f"{reg['step_x']:.2f} {conc_unit}"],
        ],
        col_widths=[40, 55, 42, 53],
        aligns=["L", "L", "L", "L"],
    )
    pdf.ln(3.5)

    pdf.set_font("Helvetica", "B", 10.2)
    pdf.set_text_color(15, 44, 89)
    pdf.cell(0, 6.5, "Residual Plot", ln=True)
    pdf.image(io.BytesIO(res_png_bytes), x=18, w=174)
    pdf.ln(3.0)

    if pdf.get_y() > 220:
        pdf.add_page()
    pdf.set_font("Helvetica", "B", 10.2)
    pdf.set_text_color(15, 44, 89)
    pdf.cell(0, 6.5, "Point-by-Point Linearity & Residual Table", ln=True)

    headers = list(diag_df.columns)
    col_w = [190.0 / len(headers)] * len(headers)
    rows = []
    for row in diag_df.to_numpy():
        fmt_row = []
        for idx_c, v in enumerate(row):
            if isinstance(v, (float, np.floating)):
                fmt_row.append(f"{v:.2f}" if idx_c in (0, 4, 5) else f"{v:.4f}")
            else:
                fmt_row.append(str(v))
        rows.append(fmt_row)
    _draw_pdf_table(pdf, headers=headers, rows=rows, col_widths=col_w)

    _draw_pdf_citation_and_ack(pdf)

    out = pdf.output()
    return bytes(out) if isinstance(out, (bytes, bytearray)) else out.encode("latin-1")


def generate_unknowns_pdf(
    calib_name: str,
    conc_unit: str,
    wavelength_nm: float,
    reg: Dict[str, Any],
    unknown_results_df: pd.DataFrame,
) -> bytes:
    """Section 3 only PDF: Unknown Sample Concentration Report."""
    pdf = KUDOPSReportPDF()
    pdf.alias_nb_pages()
    pdf.add_page()
    _draw_pdf_header_and_intro(pdf, "Unknown Sample Report", calib_name, wavelength_nm)

    pdf.set_font("Helvetica", "B", 10.2)
    pdf.set_text_color(15, 44, 89)
    pdf.cell(0, 6.5, "Active Calibration Reference", ln=True)
    _draw_pdf_table(
        pdf,
        headers=["Equation", "Slope (m)", "Y-Intercept (c)", "R²"],
        rows=[[reg["equation"], f"{reg['slope']:.5f}", f"{reg['intercept']:.5f}", f"{reg['r_squared']:.5f}"]],
        col_widths=[68, 40, 42, 40],
    )
    pdf.ln(4.0)

    pdf.set_font("Helvetica", "B", 10.2)
    pdf.set_text_color(15, 44, 89)
    pdf.cell(0, 6.5, "Unknown Sample Concentration Results", ln=True)

    if not unknown_results_df.empty:
        headers = list(unknown_results_df.columns)
        col_w = [190.0 / len(headers)] * len(headers)
        final_col_idx = next((i for i, h in enumerate(headers) if "Final Conc" in h), None)
        rows = []
        for row in unknown_results_df.to_numpy():
            fmt_row = []
            for idx_c, v in enumerate(row):
                if pd.isna(v):
                    fmt_row.append("-")
                elif isinstance(v, (float, np.floating)):
                    fmt_row.append(f"{v:.4f}" if idx_c == 1 else f"{v:.2f}")
                else:
                    fmt_row.append(str(v))
            rows.append(fmt_row)
        _draw_pdf_table(pdf, headers=headers, rows=rows, col_widths=col_w, highlight_col_idx=final_col_idx)

        final_col = f"Final Conc. ({conc_unit})"
        if final_col in unknown_results_df.columns:
            vals = pd.to_numeric(unknown_results_df[final_col], errors="coerce").dropna()
            if len(vals) >= 1:
                pdf.ln(3.5)
                mean_v = float(vals.mean())
                sd_v = float(vals.std(ddof=1)) if len(vals) > 1 else 0.0
                rsd_v = (sd_v / mean_v * 100.0) if (len(vals) > 1 and abs(mean_v) > 1e-12) else 0.0
                _draw_pdf_table(
                    pdf,
                    headers=[f"Mean Final Conc. ({conc_unit})", "Std. Deviation (SD)", "% RSD"],
                    rows=[[f"{mean_v:.2f}", f"{sd_v:.3f}", f"{rsd_v:.2f}%"]],
                    col_widths=[70, 60, 60],
                )
    else:
        pdf.set_font("Helvetica", "I", 8.5)
        pdf.set_text_color(95, 110, 125)
        pdf.cell(0, 6, "No unknown sample readings were entered.", ln=True)

    _draw_pdf_citation_and_ack(pdf)

    out = pdf.output()
    return bytes(out) if isinstance(out, (bytes, bytearray)) else out.encode("latin-1")


# ---------------------------------------------------------------------------
# Session State Initialization (Starts Completely Blank — Static Input DFs)
# ---------------------------------------------------------------------------
def init_session_state() -> None:
    if "cal_init_df" not in st.session_state:
        st.session_state["cal_init_df"] = make_blank_calib_df(rows=1)
    if "unk_init_df" not in st.session_state:
        st.session_state["unk_init_df"] = make_blank_unknown_df(rows=1)
    if "z_thresh" not in st.session_state:
        st.session_state["z_thresh"] = 2.0
    if "pct_thresh" not in st.session_state:
        st.session_state["pct_thresh"] = 5.0


# ---------------------------------------------------------------------------
# Main Streamlit Application
# ---------------------------------------------------------------------------
def main() -> None:
    st.set_page_config(
        page_title="UV-Vis Calibrator | KUDOPS, Kumaun University",
        page_icon="🔬",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inject_custom_css()
    init_session_state()

    # --- Official Kumaun University / KUDOPS Header (Co-Author Shown Here Only) ---
    logo_html = get_ku_logo_html()
    st.markdown(
        f"""
        <div class="official-header">
            <div>{logo_html}</div>
            <div class="header-text">
                <div class="header-inst">{DEPARTMENT_NAME} &nbsp;·&nbsp; {INSTITUTION_NAME}</div>
                <h1 class="header-title">UV-Vis Calibrator</h1>
                <div class="header-credits">
                    <strong>Developed by:</strong> {DEVELOPER_NAME} &nbsp;|&nbsp;
                    <strong>Guide:</strong> {GUIDE_NAME} &nbsp;|&nbsp;
                    <strong>Co-Author:</strong> {COAUTHOR_NAME}
                </div>
            </div>
        </div>
        <div class="intro-card">
            <p>{APP_INTRO_TEXT}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # --- Calibration / Drug Name Input ---
    calib_name = st.text_input(
        "Calibration / Drug Name",
        value="",
        placeholder="Enter drug or analyte name (e.g., Paracetamol, Quercetin, Curcumin)...",
        key="calib_drug_name_input",
    )
    safe_stem = "".join(c if c.isalnum() or c in "-_" else "_" for c in (calib_name.strip() or "UV_Calibration")).strip("_")

    # --- Vibrant Non-Clipping Navigation Tabs ---
    tab_calib, tab_lin, tab_unk = st.tabs(
        [
            "📈 Calibration Curve",
            "🔍 Linearity & Predictor",
            "🧪 Unknown Calculator",
        ]
    )

    # =======================================================================
    # TAB 1: CALIBRATION CURVE
    # =======================================================================
    with tab_calib:
        left_col, right_col = st.columns([0.95, 1.25], gap="large")

        with left_col:
            st.markdown('<div class="sec-heading">Calibration Standards</div>', unsafe_allow_html=True)
            ctrl1, ctrl2, ctrl3 = st.columns([0.95, 1.15, 1.15], gap="small")
            with ctrl1:
                conc_unit = st.selectbox(
                    "Conc. Unit",
                    options=CONCENTRATION_UNITS,
                    index=0,
                    key="conc_unit_select",
                )
            with ctrl2:
                wavelength_nm = st.number_input(
                    "Wavelength λmax (nm)",
                    min_value=190.0,
                    max_value=1100.0,
                    value=272.0,
                    step=1.0,
                    format="%.1f",
                    key="wavelength_nm_input",
                )
            with ctrl3:
                st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
                if st.button("Clear Table", use_container_width=True, key="btn_clear_calib"):
                    st.session_state["cal_init_df"] = make_blank_calib_df(rows=1)
                    st.session_state.pop("cal_editor", None)
                    st.rerun()

            conc_col_name = f"Concentration ({conc_unit})"

            # Static input DataFrame + fixed key preserves Excel-like Enter/Arrow navigation
            edited_calib_df = st.data_editor(
                st.session_state["cal_init_df"],
                num_rows="dynamic",
                hide_index=True,
                use_container_width=True,
                column_order=["Concentration", "Absorbance (AU)"],
                key="cal_editor",
                column_config={
                    "Concentration": st.column_config.NumberColumn(
                        conc_col_name,
                        format="%.2f",
                        step=0.50,
                        required=False,
                    ),
                    "Absorbance (AU)": st.column_config.NumberColumn(
                        "Absorbance (AU)",
                        format="%.4f",
                        step=0.0010,
                        required=False,
                    ),
                },
            )

            opt1, opt2 = st.columns(2)
            with opt1:
                show_ci_band = st.checkbox(
                    "Show 95% Confidence Band",
                    value=True,
                    key="chk_show_ci_band",
                )
            with opt2:
                show_deviations = st.checkbox(
                    "Show Deviation Points",
                    value=True,
                    key="chk_show_deviations",
                )

        x_vals, y_vals = extract_xy(edited_calib_df)
        reg = compute_linear_regression(
            x_vals,
            y_vals,
            outlier_z_threshold=float(st.session_state["z_thresh"]),
            rel_dev_threshold_pct=float(st.session_state["pct_thresh"]),
        )

        with right_col:
            if reg is not None:
                r2 = reg["r_squared"]
                if r2 >= R2_EXCELLENT_THRESHOLD:
                    badge_html = (
                        f'<span class="status-badge badge-green">'
                        f"✓ Excellent Linearity (R² = {r2:.5f} ≥ 0.995)</span>"
                    )
                elif r2 >= R2_ACCEPTABLE_THRESHOLD:
                    badge_html = (
                        f'<span class="status-badge badge-amber">'
                        f"⚠ Moderate Linearity (R² = {r2:.5f})</span>"
                    )
                else:
                    badge_html = (
                        f'<span class="status-badge badge-red">'
                        f"✕ Poor Linearity (R² = {r2:.5f} &lt; 0.980)</span>"
                    )

                st.markdown(
                    f"""
                    <div class="eq-card">
                        <div class="eq-title">Regression Equation</div>
                        <div class="eq-formula">{reg["equation"]}</div>
                        <div style="margin-top: 0.45rem;">{badge_html}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                m1, m2, m3 = st.columns(3)
                m1.metric("Slope (m)", f"{reg['slope']:.5f}")
                m2.metric("Y-Intercept (c)", f"{reg['intercept']:.5f}")
                m3.metric("R² Value", f"{r2:.5f}")

                fig = build_prism_calibration_figure(
                    x_vals=x_vals,
                    y_vals=y_vals,
                    reg=reg,
                    calib_name=calib_name,
                    x_label=conc_col_name,
                    wavelength_nm=wavelength_nm,
                    show_ci_band=show_ci_band,
                    show_deviations=show_deviations,
                )
                plot_png_bytes = figure_to_png_bytes(fig, dpi=300)
                st.pyplot(fig, use_container_width=True)
                plt.close(fig)

                calib_pdf_bytes = generate_calibration_pdf(
                    calib_name=calib_name,
                    conc_unit=conc_unit,
                    wavelength_nm=wavelength_nm,
                    reg=reg,
                    x_vals=x_vals,
                    y_vals=y_vals,
                    plot_png_bytes=plot_png_bytes,
                )

                d1, d2 = st.columns(2)
                with d1:
                    st.download_button(
                        label="📥 Download Graph (PNG, 300 DPI)",
                        data=plot_png_bytes,
                        file_name=f"{safe_stem}_curve.png",
                        mime="image/png",
                        use_container_width=True,
                        key="dl_png_calib",
                    )
                with d2:
                    st.download_button(
                        label="📄 Download Calibration Report (PDF)",
                        data=calib_pdf_bytes,
                        file_name=f"{safe_stem}_Calibration_Report.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                        key="dl_pdf_calib",
                    )
            else:
                st.info("Enter at least 2 Concentration and Absorbance pairs in the table to generate the calibration curve.")

    # =======================================================================
    # TAB 2: LINEARITY & PREDICTOR
    # =======================================================================
    with tab_lin:
        st.markdown('<div class="sec-heading">Linearity Thresholds</div>', unsafe_allow_html=True)
        th1, th2 = st.columns(2, gap="large")
        with th1:
            z_thresh = st.slider(
                "Linearity Check Threshold (σ)",
                min_value=1.5,
                max_value=3.5,
                value=float(st.session_state["z_thresh"]),
                step=0.1,
                key="slider_z_thresh",
            )
        with th2:
            pct_thresh = st.slider(
                "Relative Deviation Flag (%)",
                min_value=2.0,
                max_value=15.0,
                value=float(st.session_state["pct_thresh"]),
                step=0.5,
                key="slider_pct_thresh",
            )
        st.session_state["z_thresh"] = z_thresh
        st.session_state["pct_thresh"] = pct_thresh

        st.markdown(
            """
            <div class="helper-note">
                <strong>What these controls do:</strong> Both sliders set how strictly the app flags points that drift off the straight line.
                <strong>Decreasing</strong> a threshold makes the check <em>stricter</em> (more points get flagged for review);
                <strong>increasing</strong> it makes the check <em>more lenient</em> (only larger deviations are flagged).
            </div>
            """,
            unsafe_allow_html=True,
        )

        reg_diag = compute_linear_regression(
            x_vals,
            y_vals,
            outlier_z_threshold=z_thresh,
            rel_dev_threshold_pct=pct_thresh,
        )

        if reg_diag is None:
            st.warning("Enter at least 2 valid points in **Calibration Curve** to view linearity and predictions.")
        else:
            p_left, p_right = st.columns([0.95, 1.35], gap="large")

            with p_left:
                st.markdown('<div class="sec-heading">Next-Step Predictor</div>', unsafe_allow_html=True)
                custom_next_x = st.number_input(
                    f"Concentration ({conc_unit})",
                    value=float(round(reg_diag["next_x"], 2)),
                    step=float(round(max(reg_diag["step_x"], 0.50), 2)),
                    format="%.2f",
                    key="next_step_conc_input",
                )
                custom_next_y = reg_diag["slope"] * custom_next_x + reg_diag["intercept"]

                st.markdown(
                    f"""
                    <div class="simple-box">
                        <strong>Predicted Absorbance:</strong> {custom_next_y:.4f} AU
                        <span style="color:#475569;">(at {custom_next_x:.2f} {conc_unit})</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                if reg_diag["outlier_count"] > 0:
                    st.markdown(
                        f"""
                        <div class="simple-box-warn">
                            <strong>Linearity Flag:</strong> {reg_diag['outlier_count']} point(s) deviate from the line.
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        """
                        <div class="simple-box-ok">
                            <strong>Linearity Status:</strong> All points are linear.
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

            with p_right:
                res_fig = build_prism_residual_figure(
                    x_vals=x_vals,
                    reg=reg_diag,
                    x_label=conc_col_name,
                    show_deviations=show_deviations,
                )
                res_png_bytes = figure_to_png_bytes(res_fig, dpi=300)
                st.pyplot(res_fig, use_container_width=True)
                plt.close(res_fig)

            st.markdown('<div class="sec-heading">Point-by-Point Residual Table</div>', unsafe_allow_html=True)
            live_diag_df = pd.DataFrame(
                {
                    conc_col_name: np.round(x_vals, 2),
                    "Observed Abs (AU)": np.round(y_vals, 4),
                    "Predicted Abs (AU)": np.round(reg_diag["y_pred"], 4),
                    "Residual": np.round(reg_diag["residuals"], 4),
                    "Std. Res (σ)": np.round(reg_diag["std_residuals"], 2),
                    "Dev (%)": np.round(reg_diag["pct_dev"], 2),
                    "Status": ["⚠ Deviates" if f else "✓ Linear" for f in reg_diag["outlier_flags"]],
                }
            )
            st.dataframe(
                live_diag_df,
                use_container_width=True,
                hide_index=True,
                height=(len(live_diag_df) + 1) * 35 + 6,
                column_config={
                    conc_col_name: st.column_config.NumberColumn(format="%.2f"),
                    "Observed Abs (AU)": st.column_config.NumberColumn(format="%.4f"),
                    "Predicted Abs (AU)": st.column_config.NumberColumn(format="%.4f"),
                    "Residual": st.column_config.NumberColumn(format="%.4f"),
                    "Std. Res (σ)": st.column_config.NumberColumn(format="%.2f"),
                    "Dev (%)": st.column_config.NumberColumn(format="%.2f"),
                },
            )

            lin_pdf_bytes = generate_linearity_pdf(
                calib_name=calib_name,
                conc_unit=conc_unit,
                wavelength_nm=wavelength_nm,
                reg=reg_diag,
                z_thresh=z_thresh,
                pct_thresh=pct_thresh,
                target_x=custom_next_x,
                pred_y=custom_next_y,
                diag_df=live_diag_df,
                res_png_bytes=res_png_bytes,
            )
            st.download_button(
                label="📄 Download Linearity Report (PDF)",
                data=lin_pdf_bytes,
                file_name=f"{safe_stem}_Linearity_Report.pdf",
                mime="application/pdf",
                use_container_width=True,
                key="dl_pdf_linearity",
            )

    # =======================================================================
    # TAB 3: UNKNOWN CALCULATOR
    # =======================================================================
    with tab_unk:
        if reg is None:
            st.error("Enter at least 2 valid points in **Calibration Curve** first.")
        else:
            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Equation", reg["equation"])
            k2.metric("Slope (m)", f"{reg['slope']:.5f}")
            k3.metric("Y-Intercept (c)", f"{reg['intercept']:.5f}")
            k4.metric("R²", f"{reg['r_squared']:.5f}")

            hdr_col, btn_col = st.columns([2.6, 1.4])
            with hdr_col:
                st.markdown('<div class="sec-heading">Unknown Samples</div>', unsafe_allow_html=True)
            with btn_col:
                if st.button("Clear Table", use_container_width=True, key="btn_clear_unknowns"):
                    st.session_state["unk_init_df"] = make_blank_unknown_df(rows=1)
                    st.session_state.pop("unk_editor", None)
                    st.rerun()

            edited_unk_df = st.data_editor(
                st.session_state["unk_init_df"],
                num_rows="dynamic",
                hide_index=True,
                use_container_width=True,
                column_order=["Sample ID", "Absorbance (AU)", "Dilution Factor"],
                key="unk_editor",
                column_config={
                    "Sample ID": st.column_config.TextColumn("Sample ID"),
                    "Absorbance (AU)": st.column_config.NumberColumn("Absorbance (AU)", format="%.4f", step=0.0010),
                    "Dilution Factor": st.column_config.NumberColumn("Dilution Factor", format="%.2f", step=1.00),
                },
            )

            unk_results_df = evaluate_unknown_samples(
                edited_unk_df,
                reg=reg,
                conc_unit=conc_unit,
            )

            st.markdown('<div class="sec-heading">Calculated Results</div>', unsafe_allow_html=True)
            if not unk_results_df.empty:
                final_col = f"Final Conc. ({conc_unit})"
                dil_col = f"Diluted Conc. ({conc_unit})"

                styled_unk = (
                    unk_results_df.style
                    .format(
                        {
                            "Absorbance (AU)": "{:.4f}",
                            "Dilution Factor": "{:.2f}",
                            dil_col: "{:.2f}",
                            final_col: "{:.2f}",
                        },
                        na_rep="-",
                    )
                    .set_properties(
                        subset=[final_col],
                        **{
                            "background-color": "#CCFBF1",
                            "color": "#0F766E",
                            "font-weight": "700",
                            "border-left": "3px solid #0D9488",
                        },
                    )
                )
                st.dataframe(
                    styled_unk,
                    use_container_width=True,
                    hide_index=True,
                    height=(len(unk_results_df) + 1) * 35 + 6,
                )

                valid_vals = pd.to_numeric(unk_results_df[final_col], errors="coerce").dropna()
                if len(valid_vals) >= 1:
                    s1, s2, s3 = st.columns(3)
                    mean_v = float(valid_vals.mean())
                    sd_v = float(valid_vals.std(ddof=1)) if len(valid_vals) > 1 else 0.0
                    rsd_v = (sd_v / mean_v * 100.0) if (len(valid_vals) > 1 and abs(mean_v) > 1e-12) else 0.0
                    s1.metric(f"Mean Final Conc. ({conc_unit})", f"{mean_v:.2f}")
                    s2.metric("Std. Deviation (SD)", f"{sd_v:.3f}")
                    s3.metric("% RSD", f"{rsd_v:.2f}%")

                unk_pdf_bytes = generate_unknowns_pdf(
                    calib_name=calib_name,
                    conc_unit=conc_unit,
                    wavelength_nm=wavelength_nm,
                    reg=reg,
                    unknown_results_df=unk_results_df,
                )

                e1, e2 = st.columns(2)
                with e1:
                    st.download_button(
                        label="📄 Download Unknowns Report (PDF)",
                        data=unk_pdf_bytes,
                        file_name=f"{safe_stem}_Unknowns_Report.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                        key="dl_pdf_unknowns",
                    )
                with e2:
                    st.download_button(
                        label="📊 Export Results (CSV)",
                        data=unk_results_df.to_csv(index=False).encode("utf-8"),
                        file_name=f"{safe_stem}_unknowns.csv",
                        mime="text/csv",
                        use_container_width=True,
                        key="dl_csv_unknowns",
                    )
            else:
                st.info("Enter unknown sample absorbance values above to calculate concentrations.")

    # --- How to Cite This Tool (APA 7th Edition) ---
    st.markdown(
        '<div class="cite-header">How to Cite This Tool (APA 7th Edition)</div>',
        unsafe_allow_html=True,
    )
    st.code(APA_CITATION, language=None)

    # --- Acknowledgements & Author Contact (Inline SVG Icons) + Copyright Footer ---
    st.markdown(
        f"""
        <div class="ack-box">
            <h4>Acknowledgements</h4>
            <p>{ACK_TEXT}</p>
            <div class="ack-contact">
                <span><strong>Author Contact:</strong> {DEVELOPER_NAME}</span>
                <a href="mailto:{AUTHOR_EMAIL}">{EMAIL_SVG_ICON}{AUTHOR_EMAIL}</a>
                <a href="{AUTHOR_LINKEDIN}" target="_blank">{LINKEDIN_SVG_ICON}LinkedIn Profile</a>
            </div>
        </div>
        <div class="footer-bar">
            {COPYRIGHT_LINE_1}<br />
            {COPYRIGHT_LINE_2}
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()