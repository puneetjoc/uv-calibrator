"""
UV-Vis Spectrophotometry Calibration & Unknown Concentration Finder
Official Research Tool — Department of Pharmaceutical Sciences (KUDOPS), Kumaun University
Developed by: Puneet Joshi | Guide: Dr. Rajeshwar Kamal Kant Arya | Co-Author: Saksham Verma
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

matplotlib.use("Agg")

# ---------------------------------------------------------------------------
# Institutional Branding & Constants
# ---------------------------------------------------------------------------
INSTITUTION_NAME = "Kumaun University, Nainital"
DEPARTMENT_NAME = "Department of Pharmaceutical Sciences (KUDOPS)"
DEVELOPER_NAME = "Puneet Joshi"
GUIDE_NAME = "Dr. Rajeshwar Kamal Kant Arya"
COAUTHOR_NAME = "Saksham Verma"
COPYRIGHT_YEAR = 2026

WATERMARK_TEXT = "KUDOPS, Kumaun University - UV Calibrator"
COPYRIGHT_STATEMENT = (
    f"© {COPYRIGHT_YEAR} {DEVELOPER_NAME}, {GUIDE_NAME} & {COAUTHOR_NAME} | "
    f"{DEPARTMENT_NAME}, {INSTITUTION_NAME}. All Rights Reserved. "
    "Generated for academic and research use."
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

# Exact two-tailed 95% Student-t critical values for df = 1..30 (for Prism-style 95% CI bands)
T_CRIT_95: Dict[int, float] = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571,
    6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
    11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131,
    16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086,
    21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060,
    26: 2.056, 27: 2.052, 28: 2.048, 29: 2.045, 30: 2.042,
}

ASSAY_PRESETS: Dict[str, Dict[str, Any]] = {
    "General UV-Vis Calibration": {
        "short_name": "General UV-Vis Calibration",
        "description": "Standard Beer-Lambert calibration curve for quantitative drug or analyte estimation.",
        "y_label": "Absorbance (AU)",
        "y_unit": "AU",
        "default_unit": "µg/mL",
        "default_wavelength": 272.0,
        "supports_ic50": False,
        "supports_ee_dl": False,
        "supports_control_abs": False,
        "sample_x": [2.00, 4.00, 6.00, 8.00, 10.00, 12.00],
        "sample_y": [0.1180, 0.2310, 0.3490, 0.4620, 0.5780, 0.6910],
        "sample_unknowns": pd.DataFrame(
            {
                "Sample ID": ["UNK-01", "UNK-02", "UNK-03"],
                "Absorbance (AU)": [0.2850, 0.4120, 0.5200],
                "Dilution Factor": [1.0, 10.0, 5.0],
            }
        ),
    },
    "DPPH Antioxidant Assay": {
        "short_name": "DPPH Antioxidant Assay",
        "description": "Radical scavenging assay for % Inhibition calculation and linear IC50 estimation (517 nm).",
        "y_label": "% Inhibition",
        "y_unit": "%",
        "default_unit": "µg/mL",
        "default_wavelength": 517.0,
        "default_control_abs": 0.850,
        "supports_ic50": True,
        "supports_ee_dl": False,
        "supports_control_abs": True,
        "sample_x": [10.00, 20.00, 40.00, 60.00, 80.00, 100.00],
        "sample_y": [0.7420, 0.6650, 0.5210, 0.3880, 0.2460, 0.1190],
        "sample_unknowns": pd.DataFrame(
            {
                "Sample ID": ["EXT-A", "EXT-B", "STD-ASC"],
                "Absorbance (AU)": [0.4600, 0.3100, 0.1950],
                "Dilution Factor": [1.0, 2.0, 1.0],
            }
        ),
    },
    "Nitric Oxide (NO) Scavenging Assay": {
        "short_name": "Nitric Oxide (NO) Scavenging Assay",
        "description": "Griess reagent-based NO scavenging assay for % Scavenging and IC50 estimation (546 nm).",
        "y_label": "% NO Scavenging",
        "y_unit": "%",
        "default_unit": "µg/mL",
        "default_wavelength": 546.0,
        "default_control_abs": 0.720,
        "supports_ic50": True,
        "supports_ee_dl": False,
        "supports_control_abs": True,
        "sample_x": [25.00, 50.00, 100.00, 150.00, 200.00, 250.00],
        "sample_y": [0.6250, 0.5480, 0.4220, 0.3050, 0.1920, 0.0880],
        "sample_unknowns": pd.DataFrame(
            {
                "Sample ID": ["NO-S1", "NO-S2"],
                "Absorbance (AU)": [0.3800, 0.2550],
                "Dilution Factor": [1.0, 2.0],
            }
        ),
    },
    "Drug Entrapment Efficiency (% EE) & Drug Loading (% DL)": {
        "short_name": "Drug Entrapment Efficiency (% EE) & Drug Loading (% DL)",
        "description": "Nanoparticle, liposome, or carrier assay for quantifying entrapped/free drug, % EE, and % DL.",
        "y_label": "Absorbance (AU)",
        "y_unit": "AU",
        "default_unit": "µg/mL",
        "default_wavelength": 254.0,
        "supports_ic50": False,
        "supports_ee_dl": True,
        "supports_control_abs": False,
        "sample_x": [5.00, 10.00, 15.00, 20.00, 25.00, 30.00],
        "sample_y": [0.1450, 0.2920, 0.4360, 0.5810, 0.7280, 0.8720],
        "sample_unknowns": pd.DataFrame(
            {
                "Sample ID": ["NP-F1", "NP-F2", "NP-F3"],
                "Absorbance (AU)": [0.2180, 0.1750, 0.2640],
                "Dilution Factor": [20.0, 20.0, 20.0],
                "Sample Volume (mL)": [10.0, 10.0, 10.0],
                "Total Drug (mg)": [10.0, 10.0, 10.0],
                "Carrier / Sample Weight (mg)": [100.0, 100.0, 100.0],
            }
        ),
    },
}


# ---------------------------------------------------------------------------
# Institutional Logo Loader (Local PNG/JPG if present, else Built-In SVG Crest)
# ---------------------------------------------------------------------------
def get_ku_logo_html() -> str:
    """
    Loads local official Kumaun University logo ('ku_logo.png', 'ku_logo.jpg', or
    'kudops_logo.png') from the app directory if provided; otherwise renders a
    crisp built-in institutional SVG crest for Kumaun University · KUDOPS.
    """
    app_dir = Path(__file__).resolve().parent
    for fname in ("ku_logo.png", "kudops_logo.png", "ku_logo.jpg", "ku_logo.jpeg"):
        logo_path = app_dir / fname
        if logo_path.exists():
            mime = "image/png" if logo_path.suffix.lower() == ".png" else "image/jpeg"
            b64 = base64.b64encode(logo_path.read_bytes()).decode("ascii")
            return (
                f'<img src="data:{mime};base64,{b64}" alt="Kumaun University Logo" '
                f'style="width:76px;height:76px;object-fit:contain;border-radius:50%;'
                f'background:#FFFFFF;padding:4px;border:2px solid #E2E8F0;" />'
            )

    # Built-in official-style academic crest (Everglade Green, Crimson & Gold accents)
    svg = """
    <svg xmlns="http://www.w3.org/2000/svg" width="78" height="78" viewBox="0 0 120 120">
      <circle cx="60" cy="60" r="56" fill="#FFFFFF" stroke="#D4AF37" stroke-width="3.5"/>
      <circle cx="60" cy="60" r="49" fill="#0F2942" stroke="#DA251C" stroke-width="2"/>
      <circle cx="60" cy="60" r="43" fill="none" stroke="#D4AF37" stroke-width="1" stroke-dasharray="3,2"/>
      <text x="60" y="34" text-anchor="middle" fill="#FBF6EC" font-family="Georgia, serif" font-size="9.5" font-weight="bold" letter-spacing="1.2">KU · NAINITAL</text>
      <path d="M34 50 L60 40 L86 50 L60 60 Z" fill="#D4AF37"/>
      <rect x="57" y="59" width="6" height="17" rx="2" fill="#FBF6EC"/>
      <circle cx="60" cy="79" r="3.5" fill="#DA251C"/>
      <text x="60" y="96" text-anchor="middle" fill="#D4AF37" font-family="Arial, sans-serif" font-size="11" font-weight="bold" letter-spacing="1.4">KUDOPS</text>
    </svg>
    """
    b64_svg = base64.b64encode(svg.strip().encode("utf-8")).decode("ascii")
    return f'<img src="data:image/svg+xml;base64,{b64_svg}" alt="Kumaun University KUDOPS Crest" style="width:76px;height:76px;" />'


def get_local_logo_path() -> Optional[Path]:
    app_dir = Path(__file__).resolve().parent
    for fname in ("ku_logo.png", "kudops_logo.png", "ku_logo.jpg", "ku_logo.jpeg"):
        p = app_dir / fname
        if p.exists():
            return p
    return None


# ---------------------------------------------------------------------------
# Clean Institutional CSS (Zero Sidebar Chrome)
# ---------------------------------------------------------------------------
def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
            /* Hide sidebar and toggle completely for a clean full-width layout */
            [data-testid="stSidebar"],
            [data-testid="collapsedControl"] {
                display: none !important;
            }
            .block-container {
                padding-top: 1.2rem;
                padding-bottom: 2.2rem;
                max-width: 1180px;
            }
            .official-header {
                background: linear-gradient(135deg, #0B2545 0%, #133C55 60%, #1B4965 100%);
                color: #FFFFFF;
                padding: 1.25rem 1.6rem;
                border-radius: 12px;
                border-bottom: 4px solid #D4AF37;
                margin-bottom: 1.2rem;
                box-shadow: 0 4px 16px rgba(11, 37, 69, 0.14);
                display: flex;
                align-items: center;
                gap: 1.25rem;
            }
            .header-text {
                flex: 1;
            }
            .header-inst {
                font-size: 0.80rem;
                text-transform: uppercase;
                letter-spacing: 0.08em;
                color: #F3D98B;
                font-weight: 700;
                margin-bottom: 0.2rem;
            }
            .header-title {
                font-size: 1.48rem;
                font-weight: 700;
                color: #FFFFFF;
                margin: 0;
                line-height: 1.25;
            }
            .header-credits {
                margin-top: 0.45rem;
                font-size: 0.86rem;
                color: #E2EEF8;
                line-height: 1.45;
            }
            .header-credits strong {
                color: #FFFFFF;
            }
            .control-strip {
                background-color: #F8FAFC;
                border: 1px solid #E2E8F0;
                border-radius: 10px;
                padding: 0.85rem 1rem 0.35rem 1rem;
                margin-bottom: 1rem;
            }
            .eq-card {
                background-color: #FFFFFF;
                border: 1px solid #CBD5E1;
                border-left: 4px solid #0B2545;
                border-radius: 8px;
                padding: 0.85rem 1.05rem;
                margin-bottom: 0.9rem;
            }
            .eq-card .eq-title {
                font-size: 0.76rem;
                text-transform: uppercase;
                letter-spacing: 0.06em;
                color: #475569;
                font-weight: 700;
                margin-bottom: 0.2rem;
            }
            .eq-card .eq-formula {
                font-size: 1.18rem;
                font-weight: 700;
                color: #0F172A;
                font-family: "Courier New", monospace;
            }
            .status-badge {
                display: inline-block;
                padding: 0.28rem 0.72rem;
                border-radius: 999px;
                font-size: 0.80rem;
                font-weight: 600;
            }
            .badge-green {
                background-color: #E6F4EA;
                color: #137333;
                border: 1px solid #A8DAB5;
            }
            .badge-amber {
                background-color: #FEF7E0;
                color: #B06000;
                border: 1px solid #FDD663;
            }
            .badge-red {
                background-color: #FCE8E6;
                color: #C5221F;
                border: 1px solid #F6AEA9;
            }
            .ack-box {
                margin-top: 2.2rem;
                background-color: #F8FAFC;
                border: 1px solid #CBD5E1;
                border-left: 4px solid #1E3F2A;
                border-radius: 10px;
                padding: 1.05rem 1.3rem;
            }
            .ack-box h4 {
                margin: 0 0 0.45rem 0;
                color: #0B2545;
                font-size: 1.02rem;
                font-weight: 700;
            }
            .ack-box p {
                margin: 0;
                color: #334155;
                font-size: 0.89rem;
                line-height: 1.58;
            }
            .footer-bar {
                margin-top: 1.4rem;
                padding-top: 0.9rem;
                border-top: 1px solid #CBD5E1;
                text-align: center;
                color: #475569;
                font-size: 0.82rem;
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
    if s_yy == 0.0:
        r_squared = 1.0 if ss_res == 0.0 else 0.0
    else:
        r_squared = max(0.0, min(1.0, 1.0 - (ss_res / s_yy)))

    if n > 2:
        s_err = float(np.sqrt(ss_res / (n - 2)))
        slope_se = s_err / float(np.sqrt(s_xx))
    else:
        s_err = 0.0
        slope_se = 0.0

    y_span = float(np.max(y_vals) - np.min(y_vals))
    std_residuals = residuals / s_err if s_err > 1e-12 else np.zeros_like(residuals)
    pct_dev = np.where(np.abs(y_pred) > 1e-9, (residuals / y_pred) * 100.0, 0.0)

    abs_floor = max(0.005 * y_span, 1e-4)
    outlier_flags = [
        bool(
            n >= 4
            and abs(float(residuals[idx])) > abs_floor
            and (
                abs(float(std_residuals[idx])) > outlier_z_threshold
                or abs(float(pct_dev[idx])) > rel_dev_threshold_pct
            )
        )
        for idx in range(n)
    ]

    sorted_x = np.sort(x_vals)
    diffs = np.diff(sorted_x)
    pos_diffs = diffs[diffs > 0]
    step_x = float(np.median(pos_diffs)) if len(pos_diffs) > 0 else 1.0
    next_x = float(sorted_x[-1] + step_x)
    next_y_pred = float(slope * next_x + intercept)

    ic50 = (50.0 - intercept) / slope if abs(slope) > 1e-12 else None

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
        "ic50": float(ic50) if ic50 is not None else None,
    }


def make_fixed_two_col_df(x_vals: List[float], y_vals: List[float], x_col: str, y_col: str) -> pd.DataFrame:
    return pd.DataFrame({x_col: [round(float(v), 2) for v in x_vals], y_col: [float(v) for v in y_vals]})


def sanitize_two_col_df(df: pd.DataFrame, x_col: str, y_col: str) -> pd.DataFrame:
    """Strictly enforce exactly 2 columns: Concentration (2 decimals) and Absorbance/Response."""
    if df is None or df.empty:
        return pd.DataFrame({x_col: pd.Series(dtype="float64"), y_col: pd.Series(dtype="float64")})
    trimmed = df.iloc[:, :2].copy()
    trimmed.columns = [x_col, y_col]
    trimmed[x_col] = pd.to_numeric(trimmed[x_col], errors="coerce").round(2)
    trimmed[y_col] = pd.to_numeric(trimmed[y_col], errors="coerce")
    return trimmed.reset_index(drop=True)


def prepare_calibration_series(
    raw_df: pd.DataFrame,
    assay_name: str,
    conc_unit: str,
    use_raw_abs_for_scavenging: bool,
    control_abs: float,
) -> Tuple[np.ndarray, np.ndarray, str, str]:
    preset = ASSAY_PRESETS[assay_name]
    x_label = f"Concentration ({conc_unit})"
    y_label = preset["y_label"]

    if raw_df is None or raw_df.empty or raw_df.shape[1] < 2:
        return np.array([]), np.array([]), x_label, y_label

    df = raw_df.iloc[:, :2].copy()
    col_x, col_y = df.columns[0], df.columns[1]
    df[col_x] = pd.to_numeric(df[col_x], errors="coerce")
    df[col_y] = pd.to_numeric(df[col_y], errors="coerce")
    df = df.dropna(subset=[col_x, col_y]).reset_index(drop=True)

    if df.empty:
        return np.array([]), np.array([]), x_label, y_label

    x_vals = df[col_x].to_numpy(dtype=float)
    if preset["supports_control_abs"] and use_raw_abs_for_scavenging:
        y_vals = (
            ((control_abs - df[col_y].to_numpy(dtype=float)) / control_abs) * 100.0
            if control_abs > 0
            else np.zeros(len(df), dtype=float)
        )
    else:
        y_vals = df[col_y].to_numpy(dtype=float)

    return x_vals, y_vals, x_label, y_label


def evaluate_unknown_samples(
    unknown_df: pd.DataFrame,
    reg: Dict[str, Any],
    assay_name: str,
    conc_unit: str,
    control_abs: float = 0.850,
    ee_method: str = "Indirect (Free Drug in Supernatant)",
) -> pd.DataFrame:
    preset = ASSAY_PRESETS[assay_name]
    slope = reg["slope"]
    intercept = reg["intercept"]
    y_min, y_max = reg["y_min"], reg["y_max"]

    if unknown_df is None or unknown_df.empty:
        return pd.DataFrame()

    # Unit scaling factor to convert (conc_unit * mL) to mg for %EE / %DL
    unit_to_mg_per_ml = {
        "mg/mL": 1.0,
        "µg/mL": 1e-3,
        "ng/mL": 1e-6,
        "pg/mL": 1e-9,
        "% w/v": 10.0,  # 1% w/v = 10 mg/mL
    }

    rows: List[Dict[str, Any]] = []
    for idx, row in unknown_df.iterrows():
        sample_id = str(row.get("Sample ID", f"Sample-{idx + 1}")).strip() or f"Sample-{idx + 1}"
        abs_val = pd.to_numeric(row.get("Absorbance (AU)"), errors="coerce")
        df_factor = pd.to_numeric(row.get("Dilution Factor", 1.0), errors="coerce")

        if pd.isna(abs_val):
            continue
        df_factor = 1.0 if (pd.isna(df_factor) or df_factor <= 0) else float(df_factor)
        abs_val = float(abs_val)

        if preset["supports_control_abs"]:
            pct_act = ((control_abs - abs_val) / control_abs) * 100.0 if control_abs > 0 else np.nan
            eq_conc = (pct_act - intercept) / slope if (abs(slope) > 1e-12 and not np.isnan(pct_act)) else np.nan
            final_eq_conc = eq_conc * df_factor if not np.isnan(eq_conc) else np.nan

            if np.isnan(pct_act):
                range_status = "Invalid A0"
            elif pct_act < y_min:
                range_status = "Below Curve (Extrapolated)"
            elif pct_act > y_max:
                range_status = "Above Curve (Extrapolated)"
            else:
                range_status = "Within Range"

            rows.append(
                {
                    "Sample ID": sample_id,
                    "Absorbance (AU)": round(abs_val, 4),
                    preset["y_label"]: round(pct_act, 2) if not np.isnan(pct_act) else np.nan,
                    "Dilution Factor": round(df_factor, 2),
                    f"Equivalent Conc. ({conc_unit})": round(final_eq_conc, 2)
                    if not np.isnan(final_eq_conc)
                    else np.nan,
                    "Range Status": range_status,
                }
            )

        elif preset["supports_ee_dl"]:
            vol_ml = pd.to_numeric(row.get("Sample Volume (mL)", 10.0), errors="coerce")
            total_drug_mg = pd.to_numeric(row.get("Total Drug (mg)", 10.0), errors="coerce")
            carrier_wt_mg = pd.to_numeric(row.get("Carrier / Sample Weight (mg)", 100.0), errors="coerce")

            vol_ml = 10.0 if (pd.isna(vol_ml) or vol_ml <= 0) else float(vol_ml)
            total_drug_mg = np.nan if (pd.isna(total_drug_mg) or total_drug_mg <= 0) else float(total_drug_mg)
            carrier_wt_mg = np.nan if (pd.isna(carrier_wt_mg) or carrier_wt_mg <= 0) else float(carrier_wt_mg)

            diluted_conc = (abs_val - intercept) / slope if abs(slope) > 1e-12 else np.nan
            undiluted_conc = diluted_conc * df_factor if not np.isnan(diluted_conc) else np.nan
            scale = unit_to_mg_per_ml.get(conc_unit, 1e-3)
            measured_drug_mg = undiluted_conc * vol_ml * scale if not np.isnan(undiluted_conc) else np.nan

            if "Indirect" in ee_method:
                entrapped_mg = (
                    total_drug_mg - measured_drug_mg
                    if (not np.isnan(total_drug_mg) and not np.isnan(measured_drug_mg))
                    else np.nan
                )
            else:
                entrapped_mg = measured_drug_mg

            pct_ee = (
                (entrapped_mg / total_drug_mg) * 100.0
                if (not np.isnan(entrapped_mg) and not np.isnan(total_drug_mg) and total_drug_mg > 0)
                else np.nan
            )
            pct_dl = (
                (entrapped_mg / carrier_wt_mg) * 100.0
                if (not np.isnan(entrapped_mg) and not np.isnan(carrier_wt_mg) and carrier_wt_mg > 0)
                else np.nan
            )

            if abs_val < y_min:
                range_status = "Below Curve (Extrapolated)"
            elif abs_val > y_max:
                range_status = "Above Curve (Extrapolated)"
            else:
                range_status = "Within Range"

            rows.append(
                {
                    "Sample ID": sample_id,
                    "Absorbance (AU)": round(abs_val, 4),
                    "Dilution Factor": round(df_factor, 2),
                    f"Diluted Conc. ({conc_unit})": round(diluted_conc, 2) if not np.isnan(diluted_conc) else np.nan,
                    "Measured Drug (mg)": round(measured_drug_mg, 4) if not np.isnan(measured_drug_mg) else np.nan,
                    "Entrapped Drug (mg)": round(entrapped_mg, 4) if not np.isnan(entrapped_mg) else np.nan,
                    "% EE": round(pct_ee, 2) if not np.isnan(pct_ee) else np.nan,
                    "% DL": round(pct_dl, 2) if not np.isnan(pct_dl) else np.nan,
                    "Range Status": range_status,
                }
            )

        else:
            diluted_conc = (abs_val - intercept) / slope if abs(slope) > 1e-12 else np.nan
            final_conc = diluted_conc * df_factor if not np.isnan(diluted_conc) else np.nan

            if abs_val < y_min:
                range_status = "Below Curve (Extrapolated)"
            elif abs_val > y_max:
                range_status = "Above Curve (Extrapolated)"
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
# GraphPad Prism-Style Publication Plots
# ---------------------------------------------------------------------------
def _apply_prism_axes(ax: plt.Axes) -> None:
    """Apply authentic GraphPad Prism styling: pure white canvas, no grid, crisp black outward ticks."""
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
    for label in ax.get_xticklabels() + ax.get_yticklabels():
        label.set_fontweight("bold")
        label.set_fontfamily("DejaVu Sans")


def build_prism_calibration_figure(
    x_vals: np.ndarray,
    y_vals: np.ndarray,
    reg: Dict[str, Any],
    assay_title: str,
    x_label: str,
    y_label: str,
    conc_unit: str,
    wavelength_nm: float,
    show_ic50: bool = False,
    show_ci_band: bool = True,
) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(7.6, 5.0), dpi=160)
    fig.patch.set_facecolor("#FFFFFF")
    _apply_prism_axes(ax)

    # Subtle diagonal watermark
    ax.text(
        0.5,
        0.5,
        WATERMARK_TEXT,
        transform=ax.transAxes,
        fontsize=17,
        fontweight="bold",
        color="#64748B",
        alpha=0.09,
        ha="center",
        va="center",
        rotation=28,
        zorder=0,
    )

    # Regression line & GraphPad Prism dashed 95% confidence band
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
        df_deg = reg["n"] - 2
        t_crit = T_CRIT_95.get(df_deg, 1.96)
        se_fit = reg["s_err"] * np.sqrt((1.0 / reg["n"]) + ((x_line - reg["x_mean"]) ** 2) / reg["s_xx"])
        ci_half = t_crit * se_fit
        ax.plot(
            x_line,
            y_line + ci_half,
            color="#000000",
            linewidth=1.0,
            linestyle="--",
            alpha=0.72,
            label="95% CI band",
            zorder=2,
        )
        ax.plot(
            x_line,
            y_line - ci_half,
            color="#000000",
            linewidth=1.0,
            linestyle="--",
            alpha=0.72,
            zorder=2,
        )

    # Data points: solid black Prism circles; flagged outliers in crimson open diamonds
    flags = np.array(reg["outlier_flags"], dtype=bool)
    normal_mask = ~flags

    if np.any(normal_mask):
        ax.scatter(
            x_vals[normal_mask],
            y_vals[normal_mask],
            color="#000000",
            edgecolors="#000000",
            linewidths=1.0,
            s=52,
            label="Standards",
            zorder=5,
        )

    if np.any(flags):
        ax.scatter(
            x_vals[flags],
            y_vals[flags],
            facecolors="#FFFFFF",
            edgecolors="#C5221F",
            marker="D",
            linewidths=1.8,
            s=64,
            label="Deviating point",
            zorder=6,
        )

    # Optional IC50 drop-line guide for antioxidant / scavenging assays
    if show_ic50 and reg["ic50"] is not None and reg["x_min"] <= reg["ic50"] <= reg["x_max"]:
        ic50_val = reg["ic50"]
        ax.axhline(50.0, color="#1E3F2A", linestyle=":", linewidth=1.2, alpha=0.8, zorder=1)
        ax.axvline(ic50_val, color="#1E3F2A", linestyle=":", linewidth=1.2, alpha=0.8, zorder=1)
        ax.scatter(
            [ic50_val],
            [50.0],
            color="#1E3F2A",
            marker="s",
            s=46,
            zorder=6,
            label=f"IC50 = {ic50_val:.2f} {conc_unit}",
        )

    # Clean Prism-style equation & R² annotation
    info_lines = [
        reg["equation"],
        f"R² = {reg['r_squared']:.5f}",
        f"n = {reg['n']}",
    ]
    if show_ic50 and reg["ic50"] is not None and reg["ic50"] > 0:
        info_lines.append(f"IC50 = {reg['ic50']:.2f} {conc_unit}")

    box_x = 0.04 if reg["slope"] >= 0 else 0.96
    box_ha = "left" if reg["slope"] >= 0 else "right"
    ax.text(
        box_x,
        0.95,
        "\n".join(info_lines),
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

    ax.set_title(
        f"{assay_title} (λ = {wavelength_nm:.1f} nm)",
        fontsize=12.0,
        fontweight="bold",
        fontfamily="DejaVu Sans",
        color="#000000",
        pad=14,
    )
    ax.set_xlabel(x_label, fontsize=11.0, fontweight="bold", fontfamily="DejaVu Sans", color="#000000", labelpad=8)
    ax.set_ylabel(y_label, fontsize=11.0, fontweight="bold", fontfamily="DejaVu Sans", color="#000000", labelpad=8)

    legend_loc = "lower right" if reg["slope"] >= 0 else "lower left"
    ax.legend(
        loc=legend_loc,
        frameon=False,
        fontsize=9.0,
        prop={"family": "DejaVu Sans", "weight": "bold", "size": 8.8},
    )

    fig.tight_layout()
    return fig


def build_prism_residual_figure(
    x_vals: np.ndarray,
    reg: Dict[str, Any],
    x_label: str,
    y_unit: str,
) -> plt.Figure:
    """GraphPad Prism-style residual plot (Residual vs. X) for visual linearity check."""
    fig, ax = plt.subplots(figsize=(7.6, 3.0), dpi=150)
    fig.patch.set_facecolor("#FFFFFF")
    _apply_prism_axes(ax)

    ax.axhline(0.0, color="#000000", linestyle="--", linewidth=1.2, zorder=1)
    flags = np.array(reg["outlier_flags"], dtype=bool)
    res = reg["residuals"]

    if np.any(~flags):
        ax.scatter(x_vals[~flags], res[~flags], color="#000000", s=46, label="Linear", zorder=4)
    if np.any(flags):
        ax.scatter(
            x_vals[flags],
            res[flags],
            facecolors="#FFFFFF",
            edgecolors="#C5221F",
            marker="D",
            linewidths=1.7,
            s=58,
            label="Deviating",
            zorder=5,
        )

    ax.set_title("Residual Plot (Observed - Predicted)", fontsize=10.5, fontweight="bold", color="#000000", pad=8)
    ax.set_xlabel(x_label, fontsize=9.8, fontweight="bold", color="#000000", labelpad=6)
    ax.set_ylabel(f"Residual ({y_unit})", fontsize=9.8, fontweight="bold", color="#000000", labelpad=6)
    ax.legend(frameon=False, fontsize=8.5, loc="upper right")
    fig.tight_layout()
    return fig


def figure_to_png_bytes(fig: plt.Figure, dpi: int = 300) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight", facecolor="#FFFFFF")
    buf.seek(0)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Tamper-Proof PDF Report Generator (fpdf2)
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


class CalibrationReportPDF(FPDF):
    def __init__(self) -> None:
        super().__init__(orientation="P", unit="mm", format="A4")
        self.set_auto_page_break(auto=True, margin=18)

    def header(self) -> None:
        self.set_font("Helvetica", "B", 24)
        self.set_text_color(232, 236, 240)
        with self.rotation(35, x=105, y=148):
            self.set_xy(10, 140)
            self.cell(190, 12, pdf_safe(WATERMARK_TEXT), align="C")
        self.set_text_color(15, 23, 42)
        self.set_y(11)

    def footer(self) -> None:
        self.set_y(-14)
        self.set_draw_color(200, 210, 220)
        self.line(12, self.get_y(), 198, self.get_y())
        self.ln(1.4)
        self.set_font("Helvetica", "I", 7.0)
        self.set_text_color(90, 102, 118)
        self.cell(165, 5, pdf_safe(COPYRIGHT_STATEMENT), align="L")
        self.cell(0, 5, f"Page {self.page_no()}/{{nb}}", align="R")


def _draw_pdf_table(
    pdf: FPDF,
    headers: List[str],
    rows: List[List[str]],
    col_widths: List[float],
    aligns: Optional[List[str]] = None,
) -> None:
    if aligns is None:
        aligns = ["C"] * len(headers)

    pdf.set_fill_color(11, 37, 69)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 8.0)
    for h, w, a in zip(headers, col_widths, aligns):
        pdf.cell(w, 6.8, pdf_safe(h)[:26], border=1, align=a, fill=True)
    pdf.ln()

    pdf.set_font("Helvetica", "", 7.8)
    pdf.set_text_color(20, 30, 45)
    for r_idx, row in enumerate(rows):
        fill = r_idx % 2 == 1
        pdf.set_fill_color(245, 248, 252)
        for val, w, a in zip(row, col_widths, aligns):
            pdf.cell(w, 6.0, pdf_safe(val)[:26], border=1, align=a, fill=fill)
        pdf.ln()


def generate_pdf_report(
    assay_name: str,
    conc_unit: str,
    wavelength_nm: float,
    reg: Dict[str, Any],
    calib_diag_df: pd.DataFrame,
    unknown_results_df: pd.DataFrame,
    plot_png_bytes: bytes,
    show_ic50: bool = False,
) -> bytes:
    pdf = CalibrationReportPDF()
    pdf.alias_nb_pages()
    pdf.add_page()

    # Official Institutional Header Banner
    logo_path = get_local_logo_path()
    pdf.set_fill_color(11, 37, 69)
    pdf.rect(10, 10, 190, 24, style="F")
    text_x = 14
    if logo_path is not None:
        try:
            pdf.image(str(logo_path), x=13, y=12, w=19, h=19)
            text_x = 35
        except Exception:
            text_x = 14

    pdf.set_xy(text_x, 12.5)
    pdf.set_text_color(243, 217, 139)
    pdf.set_font("Helvetica", "B", 8.0)
    pdf.cell(0, 4.5, pdf_safe(f"{DEPARTMENT_NAME} | {INSTITUTION_NAME}"), ln=True)

    pdf.set_x(text_x)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 12.5)
    pdf.cell(0, 6.5, pdf_safe("UV-Vis Spectrophotometry Calibration & Analysis Report"), ln=True)

    pdf.set_x(text_x)
    pdf.set_font("Helvetica", "", 7.8)
    pdf.set_text_color(220, 234, 247)
    pdf.cell(
        0,
        4.5,
        pdf_safe(
            f"Assay: {assay_name}  |  Wavelength: {wavelength_nm:.1f} nm  |  "
            f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        ),
        ln=True,
    )

    pdf.set_y(36.5)
    pdf.set_text_color(40, 55, 72)
    pdf.set_font("Helvetica", "", 8.2)
    pdf.cell(
        0,
        5.5,
        pdf_safe(f"Developed by: {DEVELOPER_NAME}   |   Guide: {GUIDE_NAME}   |   Co-Author: {COAUTHOR_NAME}"),
        ln=True,
    )
    pdf.ln(1.5)

    # Section 1: Regression Summary
    pdf.set_font("Helvetica", "B", 10.2)
    pdf.set_text_color(11, 37, 69)
    pdf.cell(0, 6.5, "1. Linear Regression Parameters & Linearity Diagnostics", ln=True)

    r2_val = reg["r_squared"]
    if r2_val >= R2_EXCELLENT_THRESHOLD:
        lin_status = "PASS - Excellent Linearity (R² >= 0.995)"
    elif r2_val >= R2_ACCEPTABLE_THRESHOLD:
        lin_status = "CAUTION - Moderate Linearity"
    else:
        lin_status = "WARNING - Poor Linearity (R² < 0.980)"

    summary_rows = [
        ["Regression Equation", reg["equation"], "R² (Determination)", f"{r2_val:.5f}"],
        ["Slope (m)", f"{reg['slope']:.5f}", "Y-Intercept (c)", f"{reg['intercept']:.5f}"],
        ["Standards Count (n)", str(reg["n"]), "Flagged Deviations", str(reg["outlier_count"])],
        ["Linearity Status", lin_status, "Predicted Next Step", f"X={reg['next_x']:.2f} -> Y={reg['next_y_pred']:.4f}"],
    ]
    if show_ic50 and reg["ic50"] is not None and reg["ic50"] > 0:
        summary_rows.append(
            ["Estimated IC50", f"{reg['ic50']:.2f} {conc_unit}", "Residual Std. Error", f"{reg['s_err']:.5f}"]
        )

    _draw_pdf_table(
        pdf,
        headers=["Parameter", "Value", "Parameter", "Value"],
        rows=summary_rows,
        col_widths=[38, 55, 42, 55],
        aligns=["L", "L", "L", "L"],
    )
    pdf.ln(3.5)

    # Section 2: GraphPad Prism-Style Calibration Plot
    pdf.set_font("Helvetica", "B", 10.2)
    pdf.set_text_color(11, 37, 69)
    pdf.cell(0, 6.5, "2. Calibration Curve (GraphPad Prism Publication Style)", ln=True)
    pdf.image(io.BytesIO(plot_png_bytes), x=18, w=174)
    pdf.ln(2.5)

    # Section 3: Point-by-Point Calibration & Residual Table
    if pdf.get_y() > 220:
        pdf.add_page()
    pdf.set_font("Helvetica", "B", 10.2)
    pdf.set_text_color(11, 37, 69)
    pdf.cell(0, 6.5, "3. Calibration Standards & Point-by-Point Residual Check", ln=True)

    diag_headers = list(calib_diag_df.columns)
    col_w = [190.0 / len(diag_headers)] * len(diag_headers)
    diag_rows: List[List[str]] = []
    for row in calib_diag_df.to_numpy():
        fmt_row = []
        for idx_c, val in enumerate(row):
            if isinstance(val, (float, np.floating)):
                fmt_row.append(f"{val:.2f}" if idx_c == 0 else f"{val:.4f}")
            else:
                fmt_row.append(str(val))
        diag_rows.append(fmt_row)
    _draw_pdf_table(pdf, headers=diag_headers, rows=diag_rows, col_widths=col_w)
    pdf.ln(3.5)

    # Section 4: Unknown Sample Results
    if pdf.get_y() > 230:
        pdf.add_page()
    pdf.set_font("Helvetica", "B", 10.2)
    pdf.set_text_color(11, 37, 69)
    pdf.cell(0, 6.5, "4. Unknown Sample Calculations", ln=True)

    if not unknown_results_df.empty:
        unk_headers = list(unknown_results_df.columns)
        unk_w = [190.0 / len(unk_headers)] * len(unk_headers)
        unk_rows = [
            [
                "-" if pd.isna(v) else (f"{v:.4f}" if isinstance(v, (float, np.floating)) else str(v))
                for v in row
            ]
            for row in unknown_results_df.to_numpy()
        ]
        _draw_pdf_table(pdf, headers=unk_headers, rows=unk_rows, col_widths=unk_w)
    else:
        pdf.set_font("Helvetica", "I", 8.5)
        pdf.set_text_color(95, 110, 125)
        pdf.cell(0, 6, "No unknown sample readings were entered for this report.", ln=True)

    raw_output = pdf.output()
    if isinstance(raw_output, (bytes, bytearray)):
        return bytes(raw_output)
    return raw_output.encode("latin-1")


# ---------------------------------------------------------------------------
# Session State Initialization
# ---------------------------------------------------------------------------
def init_session_state() -> None:
    if "calib_tables" not in st.session_state:
        st.session_state["calib_tables"] = {}
        for name, cfg in ASSAY_PRESETS.items():
            x_col = f"Concentration ({cfg['default_unit']})"
            y_col = "Absorbance (AU)"
            st.session_state["calib_tables"][name] = make_fixed_two_col_df(
                cfg["sample_x"], cfg["sample_y"], x_col, y_col
            )
    if "unknown_tables" not in st.session_state:
        st.session_state["unknown_tables"] = {
            name: cfg["sample_unknowns"].copy() for name, cfg in ASSAY_PRESETS.items()
        }
    if "z_thresh" not in st.session_state:
        st.session_state["z_thresh"] = 2.0
    if "pct_thresh" not in st.session_state:
        st.session_state["pct_thresh"] = 5.0


# ---------------------------------------------------------------------------
# Main Streamlit Application (Sidebar-Free, Clean Tabbed Architecture)
# ---------------------------------------------------------------------------
def main() -> None:
    st.set_page_config(
        page_title="UV-Vis Calibration & Unknown Finder | KUDOPS, Kumaun University",
        page_icon="🔬",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inject_custom_css()
    init_session_state()

    # --- Official Kumaun University / KUDOPS Header ---
    logo_html = get_ku_logo_html()
    st.markdown(
        f"""
        <div class="official-header">
            <div>{logo_html}</div>
            <div class="header-text">
                <div class="header-inst">{DEPARTMENT_NAME} &nbsp;·&nbsp; {INSTITUTION_NAME}</div>
                <h1 class="header-title">UV-Vis Spectrophotometry Calibration &amp; Unknown Concentration Finder</h1>
                <div class="header-credits">
                    <strong>Developed by:</strong> {DEVELOPER_NAME} &nbsp;|&nbsp;
                    <strong>Guide:</strong> {GUIDE_NAME} &nbsp;|&nbsp;
                    <strong>Co-Author:</strong> {COAUTHOR_NAME}
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # --- Compact Main-Body Assay Setup Strip (No Sidebar) ---
    st.markdown('<div class="control-strip">', unsafe_allow_html=True)
    c_assay, c_unit, c_wl = st.columns([2.2, 1.0, 1.0], gap="medium")
    with c_assay:
        assay_name = st.selectbox(
            "Assay Mode",
            options=list(ASSAY_PRESETS.keys()),
            index=0,
        )
    preset = ASSAY_PRESETS[assay_name]
    with c_unit:
        conc_unit = st.selectbox(
            "Concentration Unit",
            options=CONCENTRATION_UNITS,
            index=CONCENTRATION_UNITS.index(preset["default_unit"]),
        )
    with c_wl:
        wavelength_nm = st.number_input(
            "Detection Wavelength λmax (nm)",
            min_value=190.0,
            max_value=1100.0,
            value=float(preset["default_wavelength"]),
            step=1.0,
            format="%.1f",
        )

    use_raw_abs = True
    control_abs = float(preset.get("default_control_abs", 0.850))
    if preset["supports_control_abs"]:
        sc1, sc2 = st.columns([1.6, 1.0], gap="medium")
        with sc1:
            y_input_choice = st.radio(
                "Standard Table Y-Input",
                options=["Raw Absorbance (AU)", f"Direct {preset['y_label']}"],
                index=0,
                horizontal=True,
            )
            use_raw_abs = y_input_choice == "Raw Absorbance (AU)"
        with sc2:
            control_abs = st.number_input(
                "Control Absorbance (A₀)",
                min_value=0.001,
                max_value=5.000,
                value=control_abs,
                step=0.010,
                format="%.4f",
            )
    st.markdown("</div>", unsafe_allow_html=True)

    # Strictly enforce 2-column schema with selected unit
    conc_col_name = f"Concentration ({conc_unit})"
    y_input_col_name = "Absorbance (AU)" if (not preset["supports_control_abs"] or use_raw_abs) else preset["y_label"]
    st.session_state["calib_tables"][assay_name] = sanitize_two_col_df(
        st.session_state["calib_tables"][assay_name],
        x_col=conc_col_name,
        y_col=y_input_col_name,
    )

    # --- Clean Main Sections via Tabs ---
    tab_calib, tab_lin, tab_unk = st.tabs(
        [
            "📈 Section 1: Standard Calibration Curve & Live Regression",
            "🔍 Section 2: Linearity Diagnostics & Live Next-Step Predictor",
            "🧪 Section 3: Unknown Sample Calculator",
        ]
    )

    # =======================================================================
    # SECTION 1: STANDARD CALIBRATION CURVE & LIVE REGRESSION
    # =======================================================================
    with tab_calib:
        left_col, right_col = st.columns([0.92, 1.28], gap="large")

        with left_col:
            st.markdown("#### Calibration Standards Input")
            st.caption(
                f"Strictly fixed to 2 columns: **{conc_col_name}** (2 decimal places) and **{y_input_col_name}** (4 decimal places)."
            )

            b1, b2 = st.columns(2)
            with b1:
                if st.button("Load Preset Example", use_container_width=True):
                    st.session_state["calib_tables"][assay_name] = make_fixed_two_col_df(
                        preset["sample_x"], preset["sample_y"], conc_col_name, y_input_col_name
                    )
                    st.rerun()
            with b2:
                if st.button("Clear Table", use_container_width=True):
                    st.session_state["calib_tables"][assay_name] = pd.DataFrame(
                        {
                            conc_col_name: pd.Series(dtype="float64"),
                            y_input_col_name: pd.Series(dtype="float64"),
                        }
                    )
                    st.rerun()

            edited_calib_df = st.data_editor(
                st.session_state["calib_tables"][assay_name],
                num_rows="dynamic",
                hide_index=True,
                use_container_width=True,
                column_order=[conc_col_name, y_input_col_name],
                key=f"fixed_calib_editor_{assay_name}_{conc_unit}_{y_input_col_name}",
                column_config={
                    conc_col_name: st.column_config.NumberColumn(
                        conc_col_name,
                        format="%.2f",
                        step=0.50,
                        required=False,
                    ),
                    y_input_col_name: st.column_config.NumberColumn(
                        y_input_col_name,
                        format="%.4f",
                        step=0.0010,
                        required=False,
                    ),
                },
            )
            cleaned_calib_df = sanitize_two_col_df(edited_calib_df, conc_col_name, y_input_col_name)
            st.session_state["calib_tables"][assay_name] = cleaned_calib_df

            show_ci_band = st.checkbox("Show GraphPad Prism 95% Confidence Band (dashed)", value=True)

        # Compute live regression from latest edited table
        x_vals, y_vals, x_label, y_label = prepare_calibration_series(
            cleaned_calib_df,
            assay_name=assay_name,
            conc_unit=conc_unit,
            use_raw_abs_for_scavenging=use_raw_abs,
            control_abs=control_abs,
        )
        reg = compute_linear_regression(
            x_vals,
            y_vals,
            outlier_z_threshold=float(st.session_state["z_thresh"]),
            rel_dev_threshold_pct=float(st.session_state["pct_thresh"]),
        )

        calib_diag_df = pd.DataFrame()
        plot_png_bytes: Optional[bytes] = None

        with right_col:
            st.markdown("#### Live Regression & GraphPad Prism-Style Plot")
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
                        f"⚠ Moderate Linearity (R² = {r2:.5f} — Review Section 2)</span>"
                    )
                else:
                    badge_html = (
                        f'<span class="status-badge badge-red">'
                        f"✕ Poor Linearity (R² = {r2:.5f} &lt; 0.980)</span>"
                    )

                st.markdown(
                    f"""
                    <div class="eq-card">
                        <div class="eq-title">Linear Regression Equation</div>
                        <div class="eq-formula">{reg["equation"]}</div>
                        <div style="margin-top: 0.45rem;">{badge_html}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                m1, m2, m3 = st.columns(3)
                m1.metric("Slope (m)", f"{reg['slope']:.5f}")
                m2.metric("Y-Intercept (c)", f"{reg['intercept']:.5f}")
                if preset["supports_ic50"] and reg["ic50"] is not None and reg["ic50"] > 0:
                    m3.metric("Estimated IC₅₀", f"{reg['ic50']:.2f} {conc_unit}")
                else:
                    m3.metric("R² Value", f"{r2:.5f}")

                calib_diag_df = pd.DataFrame(
                    {
                        x_label: np.round(x_vals, 2),
                        y_label: np.round(y_vals, 4),
                        f"Predicted {y_label}": np.round(reg["y_pred"], 4),
                        "Residual": np.round(reg["residuals"], 4),
                        "Dev (%)": np.round(reg["pct_dev"], 2),
                        "Status": ["⚠ Deviates" if f else "✓ Linear" for f in reg["outlier_flags"]],
                    }
                )

                fig = build_prism_calibration_figure(
                    x_vals=x_vals,
                    y_vals=y_vals,
                    reg=reg,
                    assay_title=preset["short_name"],
                    x_label=x_label,
                    y_label=y_label,
                    conc_unit=conc_unit,
                    wavelength_nm=wavelength_nm,
                    show_ic50=preset["supports_ic50"],
                    show_ci_band=show_ci_band,
                )
                plot_png_bytes = figure_to_png_bytes(fig, dpi=300)
                st.pyplot(fig, use_container_width=True)
                plt.close(fig)

                unk_for_pdf = evaluate_unknown_samples(
                    st.session_state["unknown_tables"][assay_name],
                    reg=reg,
                    assay_name=assay_name,
                    conc_unit=conc_unit,
                    control_abs=control_abs,
                )
                pdf_bytes = generate_pdf_report(
                    assay_name=assay_name,
                    conc_unit=conc_unit,
                    wavelength_nm=wavelength_nm,
                    reg=reg,
                    calib_diag_df=calib_diag_df,
                    unknown_results_df=unk_for_pdf,
                    plot_png_bytes=plot_png_bytes,
                    show_ic50=preset["supports_ic50"],
                )

                safe_stem = "".join(c if c.isalnum() or c in "-_" else "_" for c in preset["short_name"]).strip("_")
                d1, d2 = st.columns(2)
                with d1:
                    st.download_button(
                        label="📥 Download Graph (PNG, 300 DPI)",
                        data=plot_png_bytes,
                        file_name=f"{safe_stem}_prism_curve.png",
                        mime="image/png",
                        use_container_width=True,
                    )
                with d2:
                    st.download_button(
                        label="📄 Download Report (PDF)",
                        data=pdf_bytes,
                        file_name=f"{safe_stem}_KUDOPS_report.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                    )
            else:
                st.info("Enter at least **2 distinct concentration points** with valid numeric readings to plot the calibration curve.")

    # =======================================================================
    # SECTION 2: LINEARITY DIAGNOSTICS & LIVE NEXT-STEP PREDICTOR
    # =======================================================================
    with tab_lin:
        st.markdown("#### Linearity Check Thresholds & Live Next-Step Predictor")
        th1, th2 = st.columns(2, gap="large")
        with th1:
            z_thresh = st.slider(
                "Linearity Check Threshold — Std. Residual (σ)",
                min_value=1.5,
                max_value=3.5,
                value=float(st.session_state["z_thresh"]),
                step=0.1,
            )
        with th2:
            pct_thresh = st.slider(
                "Relative Deviation Flag (%)",
                min_value=2.0,
                max_value=15.0,
                value=float(st.session_state["pct_thresh"]),
                step=0.5,
            )
        st.session_state["z_thresh"] = z_thresh
        st.session_state["pct_thresh"] = pct_thresh

        # Recompute diagnostics with live threshold values
        reg_diag = compute_linear_regression(
            x_vals,
            y_vals,
            outlier_z_threshold=z_thresh,
            rel_dev_threshold_pct=pct_thresh,
        )

        if reg_diag is None:
            st.warning("Enter at least 2 valid calibration points in **Section 1** to view linearity diagnostics and next-step predictions.")
        else:
            p_left, p_right = st.columns([1.0, 1.3], gap="large")

            with p_left:
                st.markdown("##### Live Next-Step Predictor")
                custom_next_x = st.number_input(
                    f"Target Concentration ({conc_unit})",
                    value=float(round(reg_diag["next_x"], 2)),
                    step=float(round(max(reg_diag["step_x"], 0.50), 2)),
                    format="%.2f",
                )
                custom_next_y = reg_diag["slope"] * custom_next_x + reg_diag["intercept"]
                st.info(
                    f"**Predicted {y_label}** at **{custom_next_x:.2f} {conc_unit}**: "
                    f"**{custom_next_y:.4f} {preset['y_unit']}**  \n"
                    f"*(Auto step size ΔX = {reg_diag['step_x']:.2f} {conc_unit})*"
                )

                if reg_diag["outlier_count"] > 0:
                    st.warning(
                        f"**Linearity Flag:** {reg_diag['outlier_count']} standard point(s) exceed "
                        f"|σ| > {z_thresh:.1f} or |Dev| > {pct_thresh:.1f}%. Check cuvette cleanliness or dilution accuracy."
                    )
                else:
                    st.success("All calibration standards conform cleanly to the linear trend within selected thresholds.")

            with p_right:
                res_fig = build_prism_residual_figure(
                    x_vals=x_vals,
                    reg=reg_diag,
                    x_label=x_label,
                    y_unit=preset["y_unit"],
                )
                st.pyplot(res_fig, use_container_width=True)
                plt.close(res_fig)

            st.markdown("##### Point-by-Point Linearity & Residual Table")
            live_diag_df = pd.DataFrame(
                {
                    x_label: np.round(x_vals, 2),
                    f"Observed {y_label}": np.round(y_vals, 4),
                    f"Predicted {y_label}": np.round(reg_diag["y_pred"], 4),
                    "Residual": np.round(reg_diag["residuals"], 4),
                    "Std. Residual (σ)": np.round(reg_diag["std_residuals"], 2),
                    "Relative Dev (%)": np.round(reg_diag["pct_dev"], 2),
                    "Linearity Status": [
                        "⚠ Deviates" if f else "✓ Linear" for f in reg_diag["outlier_flags"]
                    ],
                }
            )
            st.dataframe(
                live_diag_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    x_label: st.column_config.NumberColumn(format="%.2f"),
                    f"Observed {y_label}": st.column_config.NumberColumn(format="%.4f"),
                    f"Predicted {y_label}": st.column_config.NumberColumn(format="%.4f"),
                    "Residual": st.column_config.NumberColumn(format="%.4f"),
                    "Std. Residual (σ)": st.column_config.NumberColumn(format="%.2f"),
                    "Relative Dev (%)": st.column_config.NumberColumn(format="%.2f"),
                },
            )

    # =======================================================================
    # SECTION 3: UNKNOWN SAMPLE CALCULATOR
    # =======================================================================
    with tab_unk:
        st.markdown("#### Unknown Sample Concentration & Assay Calculator")
        if reg is None:
            st.error("No active calibration curve. Please enter at least 2 valid standard points in **Section 1**.")
        else:
            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Active Equation", reg["equation"])
            k2.metric("Slope (m)", f"{reg['slope']:.5f}")
            k3.metric("Y-Intercept (c)", f"{reg['intercept']:.5f}")
            k4.metric("R²", f"{reg['r_squared']:.5f}")

            ee_method = "Indirect (Free Drug in Supernatant)"
            if preset["supports_ee_dl"]:
                ee_method = st.radio(
                    "Entrapment Efficiency Method",
                    options=[
                        "Indirect (Free Drug in Supernatant)",
                        "Direct (Extracted / Lysed Entrapped Drug)",
                    ],
                    horizontal=True,
                )

            ub1, ub2, _ = st.columns([1, 1, 2.5])
            with ub1:
                if st.button("Load Example Unknowns", use_container_width=True):
                    st.session_state["unknown_tables"][assay_name] = preset["sample_unknowns"].copy()
                    st.rerun()
            with ub2:
                if st.button("Clear Unknowns", use_container_width=True):
                    st.session_state["unknown_tables"][assay_name] = pd.DataFrame(
                        columns=preset["sample_unknowns"].columns
                    )
                    st.rerun()

            edited_unk_df = st.data_editor(
                st.session_state["unknown_tables"][assay_name],
                num_rows="dynamic",
                hide_index=True,
                use_container_width=True,
                key=f"unknown_editor_{assay_name}",
                column_config={
                    "Absorbance (AU)": st.column_config.NumberColumn(format="%.4f", step=0.0010),
                    "Dilution Factor": st.column_config.NumberColumn(format="%.2f", step=1.0),
                },
            )
            st.session_state["unknown_tables"][assay_name] = edited_unk_df

            unk_results_df = evaluate_unknown_samples(
                edited_unk_df,
                reg=reg,
                assay_name=assay_name,
                conc_unit=conc_unit,
                control_abs=control_abs,
                ee_method=ee_method,
            )

            st.markdown("##### Computed Unknown Sample Results")
            if not unk_results_df.empty:
                st.dataframe(unk_results_df, use_container_width=True, hide_index=True)

                summary_col = (
                    "% EE"
                    if preset["supports_ee_dl"]
                    else (
                        preset["y_label"]
                        if preset["supports_control_abs"]
                        else f"Final Conc. ({conc_unit})"
                    )
                )
                valid_vals = pd.to_numeric(unk_results_df[summary_col], errors="coerce").dropna()
                if len(valid_vals) >= 1:
                    s1, s2, s3 = st.columns(3)
                    mean_v = float(valid_vals.mean())
                    sd_v = float(valid_vals.std(ddof=1)) if len(valid_vals) > 1 else 0.0
                    rsd_v = (sd_v / mean_v * 100.0) if (len(valid_vals) > 1 and abs(mean_v) > 1e-12) else 0.0
                    s1.metric(f"Mean {summary_col}", f"{mean_v:.2f}")
                    s2.metric("Std. Deviation (SD)", f"{sd_v:.3f}")
                    s3.metric("% RSD", f"{rsd_v:.2f}%")

                if plot_png_bytes is not None:
                    pdf_full = generate_pdf_report(
                        assay_name=assay_name,
                        conc_unit=conc_unit,
                        wavelength_nm=wavelength_nm,
                        reg=reg,
                        calib_diag_df=calib_diag_df,
                        unknown_results_df=unk_results_df,
                        plot_png_bytes=plot_png_bytes,
                        show_ic50=preset["supports_ic50"],
                    )
                    safe_stem = "".join(c if c.isalnum() or c in "-_" else "_" for c in preset["short_name"]).strip("_")
                    e1, e2, e3 = st.columns(3)
                    with e1:
                        st.download_button(
                            label="📄 Download Full Report (PDF)",
                            data=pdf_full,
                            file_name=f"{safe_stem}_KUDOPS_report.pdf",
                            mime="application/pdf",
                            use_container_width=True,
                        )
                    with e2:
                        st.download_button(
                            label="📥 Download Graph (PNG, 300 DPI)",
                            data=plot_png_bytes,
                            file_name=f"{safe_stem}_prism_curve.png",
                            mime="image/png",
                            use_container_width=True,
                        )
                    with e3:
                        st.download_button(
                            label="📊 Export Unknowns (CSV)",
                            data=unk_results_df.to_csv(index=False).encode("utf-8"),
                            file_name=f"{safe_stem}_unknowns.csv",
                            mime="text/csv",
                            use_container_width=True,
                        )
            else:
                st.info("Enter one or more unknown sample absorbance values above to compute results.")

    # --- Official Acknowledgement Section ---
    st.markdown(
        f"""
        <div class="ack-box">
            <h4>Acknowledgements</h4>
            <p>
                We gratefully acknowledge the <strong>{DEPARTMENT_NAME}</strong>,
                <strong>{INSTITUTION_NAME}</strong>, for providing the academic environment and
                research infrastructure that inspired this analytical tool. We express our sincere
                gratitude to our research guide, <strong>{GUIDE_NAME}</strong>, for his continuous
                mentorship, valuable insights, and encouragement throughout this work. We also
                acknowledge the collaborative efforts and technical contributions of co-author and
                colleague <strong>{COAUTHOR_NAME}</strong>, alongside fellow researchers at KUDOPS.
            </p>
        </div>
        <div class="footer-bar">
            {COPYRIGHT_STATEMENT}
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()