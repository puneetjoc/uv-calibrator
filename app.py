"""
UV-Vis Spectrophotometry Calibration & Unknown Concentration Finder
A single-file Streamlit web application for pharmaceutical and biochemical researchers. 
"""

from __future__ import annotations

import io
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from fpdf import FPDF

matplotlib.use("Agg")

# ---------------------------------------------------------------------------
# Configuration & Constants
# ---------------------------------------------------------------------------
DEFAULT_AUTHOR = "Puneet Joshi"
DEFAULT_LAB = "KUDOPS LAB"
COPYRIGHT_YEAR = 2026
R2_EXCELLENT_THRESHOLD = 0.995
R2_ACCEPTABLE_THRESHOLD = 0.980

ASSAY_PRESETS: Dict[str, Dict[str, Any]] = {
    "General UV-Vis Calibration": {
        "short_name": "General UV-Vis",
        "description": "Standard Beer-Lambert calibration curve for quantitative drug or analyte estimation.",
        "x_label": "Concentration (µg/mL)",
        "y_label": "Absorbance (AU)",
        "x_unit": "µg/mL",
        "y_unit": "AU",
        "default_wavelength": 272.0,
        "supports_ic50": False,
        "supports_ee_dl": False,
        "supports_control_abs": False,
        "sample_data": pd.DataFrame(
            {
                "Concentration (µg/mL)": [2.0, 4.0, 6.0, 8.0, 10.0, 12.0],
                "Absorbance (AU)": [0.118, 0.231, 0.349, 0.462, 0.578, 0.691],
            }
        ),
        "sample_unknowns": pd.DataFrame(
            {
                "Sample ID": ["UNK-01", "UNK-02", "UNK-03"],
                "Absorbance (AU)": [0.285, 0.412, 0.520],
                "Dilution Factor": [1.0, 10.0, 5.0],
            }
        ),
    },
    "DPPH Antioxidant Assay": {
        "short_name": "DPPH Assay",
        "description": "Radical scavenging assay for % Inhibition calculation and linear IC50 estimation (typically 517 nm).",
        "x_label": "Concentration (µg/mL)",
        "y_label": "% Inhibition",
        "x_unit": "µg/mL",
        "y_unit": "%",
        "default_wavelength": 517.0,
        "default_control_abs": 0.850,
        "supports_ic50": True,
        "supports_ee_dl": False,
        "supports_control_abs": True,
        "sample_data": pd.DataFrame(
            {
                "Concentration (µg/mL)": [10.0, 20.0, 40.0, 60.0, 80.0, 100.0],
                "Absorbance (AU)": [0.742, 0.665, 0.521, 0.388, 0.246, 0.119],
            }
        ),
        "sample_unknowns": pd.DataFrame(
            {
                "Sample ID": ["EXT-A", "EXT-B", "STD-ASC"],
                "Absorbance (AU)": [0.460, 0.310, 0.195],
                "Dilution Factor": [1.0, 2.0, 1.0],
            }
        ),
    },
    "Nitric Oxide (NO) Scavenging Assay": {
        "short_name": "NO Scavenging",
        "description": "Griess reagent-based nitric oxide scavenging assay for % Scavenging and IC50 estimation (typically 540–546 nm).",
        "x_label": "Concentration (µg/mL)",
        "y_label": "% NO Scavenging",
        "x_unit": "µg/mL",
        "y_unit": "%",
        "default_wavelength": 546.0,
        "default_control_abs": 0.720,
        "supports_ic50": True,
        "supports_ee_dl": False,
        "supports_control_abs": True,
        "sample_data": pd.DataFrame(
            {
                "Concentration (µg/mL)": [25.0, 50.0, 100.0, 150.0, 200.0, 250.0],
                "Absorbance (AU)": [0.625, 0.548, 0.422, 0.305, 0.192, 0.088],
            }
        ),
        "sample_unknowns": pd.DataFrame(
            {
                "Sample ID": ["NO-S1", "NO-S2"],
                "Absorbance (AU)": [0.380, 0.255],
                "Dilution Factor": [1.0, 2.0],
            }
        ),
    },
    "Drug Entrapment Efficiency (% EE) & Drug Loading (% DL)": {
        "short_name": "% EE & % DL",
        "description": "Nanoparticle, liposome, or carrier assay for quantifying entrapped/free drug, % EE, and % DL.",
        "x_label": "Standard Concentration (µg/mL)",
        "y_label": "Absorbance (AU)",
        "x_unit": "µg/mL",
        "y_unit": "AU",
        "default_wavelength": 254.0,
        "supports_ic50": False,
        "supports_ee_dl": True,
        "supports_control_abs": False,
        "sample_data": pd.DataFrame(
            {
                "Standard Concentration (µg/mL)": [5.0, 10.0, 15.0, 20.0, 25.0, 30.0],
                "Absorbance (AU)": [0.145, 0.292, 0.436, 0.581, 0.728, 0.872],
            }
        ),
        "sample_unknowns": pd.DataFrame(
            {
                "Sample ID": ["NP-F1", "NP-F2", "NP-F3"],
                "Absorbance (AU)": [0.218, 0.175, 0.264],
                "Dilution Factor": [20.0, 20.0, 20.0],
                "Sample Volume (mL)": [10.0, 10.0, 10.0],
                "Total Drug (mg)": [10.0, 10.0, 10.0],
                "Carrier / Sample Weight (mg)": [100.0, 100.0, 100.0],
            }
        ),
    },
}


# ---------------------------------------------------------------------------
# Styling Helpers
# ---------------------------------------------------------------------------
def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
            .block-container {
                padding-top: 1.4rem;
                padding-bottom: 2.5rem;
                max-width: 1220px;
            }
            .app-hero {
                background: linear-gradient(135deg, #0F2942 0%, #1B4965 55%, #2B6CB0 100%);
                color: #FFFFFF;
                padding: 1.25rem 1.5rem;
                border-radius: 12px;
                margin-bottom: 1.25rem;
                box-shadow: 0 4px 14px rgba(15, 41, 66, 0.14);
            }
            .app-hero h1 {
                margin: 0;
                font-size: 1.55rem;
                font-weight: 700;
                letter-spacing: -0.01em;
                color: #FFFFFF;
            }
            .app-hero p {
                margin: 0.35rem 0 0 0;
                font-size: 0.92rem;
                color: #DCEAF7;
            }
            .status-badge {
                display: inline-block;
                padding: 0.32rem 0.78rem;
                border-radius: 999px;
                font-size: 0.82rem;
                font-weight: 600;
                letter-spacing: 0.01em;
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
            .eq-card {
                background-color: #F7FAFC;
                border: 1px solid #D9E2EC;
                border-left: 4px solid #1B4965;
                border-radius: 8px;
                padding: 0.85rem 1.05rem;
                margin-bottom: 0.85rem;
            }
            .eq-card .eq-title {
                font-size: 0.78rem;
                text-transform: uppercase;
                letter-spacing: 0.05em;
                color: #486581;
                font-weight: 600;
                margin-bottom: 0.25rem;
            }
            .eq-card .eq-formula {
                font-size: 1.18rem;
                font-weight: 700;
                color: #102A43;
                font-family: "Courier New", monospace;
            }
            .footer-bar {
                margin-top: 2.5rem;
                padding-top: 0.95rem;
                border-top: 1px solid #D9E2EC;
                text-align: center;
                color: #52606D;
                font-size: 0.84rem;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Core Analytical & Statistical Engine
# ---------------------------------------------------------------------------
def format_equation(slope: float, intercept: float) -> str:
    sign = "+" if intercept >= 0 else "-"
    return f"y = {slope:.4f}x {sign} {abs(intercept):.4f}"


def compute_linear_regression(
    x_vals: np.ndarray,
    y_vals: np.ndarray,
    outlier_z_threshold: float = 2.0,
    rel_dev_threshold_pct: float = 5.0,
) -> Optional[Dict[str, Any]]:
    """
    Perform Ordinary Least Squares (OLS) linear regression and live linearity diagnostics.
    Returns None if fewer than 2 valid points or zero X-variance.
    """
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

    # Standard error of estimate & standardized residuals
    if n > 2:
        s_err = float(np.sqrt(ss_res / (n - 2)))
        slope_se = s_err / float(np.sqrt(s_xx))
    else:
        s_err = 0.0
        slope_se = 0.0

    y_span = float(np.max(y_vals) - np.min(y_vals))
    if s_err > 1e-12:
        std_residuals = residuals / s_err
    else:
        std_residuals = np.zeros_like(residuals)

    pct_dev = np.where(
        np.abs(y_pred) > 1e-9,
        (residuals / y_pred) * 100.0,
        0.0,
    )

    # Flag points deviating meaningfully from linear trend
    # Require both statistical or relative deviation above threshold AND non-trivial absolute error
    abs_floor = max(0.005 * y_span, 1e-4)
    outlier_flags = []
    for idx in range(n):
        is_outlier = (
            n >= 4
            and abs(float(residuals[idx])) > abs_floor
            and (
                abs(float(std_residuals[idx])) > outlier_z_threshold
                or abs(float(pct_dev[idx])) > rel_dev_threshold_pct
            )
        )
        outlier_flags.append(bool(is_outlier))

    # Next-step concentration prediction
    sorted_x = np.sort(x_vals)
    diffs = np.diff(sorted_x)
    pos_diffs = diffs[diffs > 0]
    step_x = float(np.median(pos_diffs)) if len(pos_diffs) > 0 else 1.0
    next_x = float(sorted_x[-1] + step_x)
    next_y_pred = float(slope * next_x + intercept)

    # IC50 estimation (meaningful when Y is % Inhibition / % Scavenging)
    ic50 = (50.0 - intercept) / slope if abs(slope) > 1e-12 else None

    return {
        "n": n,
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


def prepare_calibration_series(
    raw_df: pd.DataFrame,
    assay_name: str,
    use_raw_abs_for_scavenging: bool,
    control_abs: float,
) -> Tuple[pd.DataFrame, np.ndarray, np.ndarray, str, str]:
    """
    Clean edited calibration dataframe and return (clean_df, x_vals, y_vals, x_col_label, y_col_label).
    """
    preset = ASSAY_PRESETS[assay_name]
    x_label = preset["x_label"]
    y_label = preset["y_label"]

    df = raw_df.copy()
    if df.empty or df.shape[1] < 2:
        return pd.DataFrame(), np.array([]), np.array([]), x_label, y_label

    col_x = df.columns[0]
    col_y = df.columns[1]

    df[col_x] = pd.to_numeric(df[col_x], errors="coerce")
    df[col_y] = pd.to_numeric(df[col_y], errors="coerce")
    df = df.dropna(subset=[col_x, col_y]).reset_index(drop=True)

    if df.empty:
        return df, np.array([]), np.array([]), x_label, y_label

    x_vals = df[col_x].to_numpy(dtype=float)

    if preset["supports_control_abs"] and use_raw_abs_for_scavenging:
        if control_abs > 0:
            y_vals = ((control_abs - df[col_y].to_numpy(dtype=float)) / control_abs) * 100.0
        else:
            y_vals = np.zeros(len(df), dtype=float)
        df[y_label] = np.round(y_vals, 3)
    else:
        y_vals = df[col_y].to_numpy(dtype=float)

    return df, x_vals, y_vals, x_label, y_label


def evaluate_unknown_samples(
    unknown_df: pd.DataFrame,
    reg: Dict[str, Any],
    assay_name: str,
    control_abs: float = 0.850,
    ee_method: str = "Indirect (Free Drug in Supernatant)",
) -> pd.DataFrame:
    """
    Compute unknown sample concentrations, % Inhibition/Scavenging, or % EE & % DL
    using the active calibration curve.
    """
    preset = ASSAY_PRESETS[assay_name]
    slope = reg["slope"]
    intercept = reg["intercept"]
    y_min, y_max = reg["y_min"], reg["y_max"]

    rows: List[Dict[str, Any]] = []
    if unknown_df.empty:
        return pd.DataFrame()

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
                range_status = "Within Calibration Range"

            rows.append(
                {
                    "Sample ID": sample_id,
                    "Absorbance (AU)": round(abs_val, 4),
                    preset["y_label"]: round(pct_act, 2) if not np.isnan(pct_act) else np.nan,
                    "Dilution Factor": df_factor,
                    f"Equivalent Conc. ({preset['x_unit']})": round(final_eq_conc, 3)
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
            measured_drug_mg = (undiluted_conc * vol_ml) / 1000.0 if not np.isnan(undiluted_conc) else np.nan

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
                range_status = "Within Calibration Range"

            rows.append(
                {
                    "Sample ID": sample_id,
                    "Absorbance (AU)": round(abs_val, 4),
                    "Dilution Factor": df_factor,
                    "Diluted Conc. (µg/mL)": round(diluted_conc, 3) if not np.isnan(diluted_conc) else np.nan,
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
                range_status = "Within Calibration Range"

            rows.append(
                {
                    "Sample ID": sample_id,
                    "Absorbance (AU)": round(abs_val, 4),
                    "Dilution Factor": df_factor,
                    f"Diluted Conc. ({preset['x_unit']})": round(diluted_conc, 3)
                    if not np.isnan(diluted_conc)
                    else np.nan,
                    f"Final Conc. ({preset['x_unit']})": round(final_conc, 3)
                    if not np.isnan(final_conc)
                    else np.nan,
                    "Range Status": range_status,
                }
            )

    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Publication-Ready Matplotlib Calibration Plot
# ---------------------------------------------------------------------------
def build_calibration_figure(
    x_vals: np.ndarray,
    y_vals: np.ndarray,
    reg: Dict[str, Any],
    assay_title: str,
    x_label: str,
    y_label: str,
    wavelength_nm: float,
    watermark_text: str,
    show_ic50: bool = False,
) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(8.2, 5.1), dpi=150)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FAFBFD")

    # Subtle diagonal watermark across the plot area
    ax.text(
        0.5,
        0.5,
        watermark_text,
        transform=ax.transAxes,
        fontsize=20,
        fontweight="bold",
        color="#64748B",
        alpha=0.11,
        ha="center",
        va="center",
        rotation=28,
        zorder=0,
    )

    # Regression line
    x_pad = max((reg["x_max"] - reg["x_min"]) * 0.05, 0.5)
    x_line = np.linspace(max(0.0, reg["x_min"] - x_pad), reg["x_max"] + x_pad, 200)
    y_line = reg["slope"] * x_line + reg["intercept"]
    ax.plot(
        x_line,
        y_line,
        color="#C53030",
        linewidth=2.0,
        linestyle="-",
        label="Linear Regression Fit",
        zorder=2,
    )

    # Split points into normal and flagged outliers
    flags = np.array(reg["outlier_flags"], dtype=bool)
    normal_mask = ~flags

    if np.any(normal_mask):
        ax.scatter(
            x_vals[normal_mask],
            y_vals[normal_mask],
            color="#1B4965",
            edgecolors="#FFFFFF",
            linewidths=0.9,
            s=62,
            label="Experimental Standards",
            zorder=4,
        )

    if np.any(flags):
        ax.scatter(
            x_vals[flags],
            y_vals[flags],
            color="#E53E3E",
            edgecolors="#742A2A",
            marker="D",
            linewidths=1.0,
            s=72,
            label="Flagged Deviation Point",
            zorder=5,
        )

    # Optional IC50 drop-line guide for antioxidant / scavenging assays
    if show_ic50 and reg["ic50"] is not None and reg["x_min"] <= reg["ic50"] <= reg["x_max"]:
        ic50_val = reg["ic50"]
        ax.axhline(50.0, color="#2F855A", linestyle="--", linewidth=1.1, alpha=0.7, zorder=1)
        ax.axvline(ic50_val, color="#2F855A", linestyle="--", linewidth=1.1, alpha=0.7, zorder=1)
        ax.scatter([ic50_val], [50.0], color="#2F855A", s=55, zorder=6, label=f"IC50 = {ic50_val:.2f}")

    # On-chart regression statistics box
    box_lines = [
        reg["equation"],
        f"R² = {reg['r_squared']:.5f}",
        f"n = {reg['n']} standards",
    ]
    if show_ic50 and reg["ic50"] is not None and reg["ic50"] > 0:
        box_lines.append(f"IC50 = {reg['ic50']:.2f} µg/mL")

    box_text = "\n".join(box_lines)
    # Place text box in upper-left for positive slope, upper-right for negative slope
    box_x = 0.04 if reg["slope"] >= 0 else 0.96
    box_ha = "left" if reg["slope"] >= 0 else "right"
    ax.text(
        box_x,
        0.95,
        box_text,
        transform=ax.transAxes,
        fontsize=9.5,
        fontfamily="monospace",
        fontweight="bold",
        color="#102A43",
        va="top",
        ha=box_ha,
        bbox={
            "boxstyle": "round,pad=0.55",
            "facecolor": "#FFFFFF",
            "edgecolor": "#BCCCDC",
            "alpha": 0.94,
            "linewidth": 1.0,
        },
        zorder=7,
    )

    ax.set_title(
        f"{assay_title}  (λ = {wavelength_nm:.1f} nm)",
        fontsize=12.5,
        fontweight="bold",
        color="#102A43",
        pad=12,
    )
    ax.set_xlabel(x_label, fontsize=10.5, fontweight="semibold", color="#243B53", labelpad=7)
    ax.set_ylabel(y_label, fontsize=10.5, fontweight="semibold", color="#243B53", labelpad=7)

    ax.grid(True, linestyle="--", linewidth=0.6, color="#CBD5E1", alpha=0.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#627D98")
    ax.spines["bottom"].set_color("#627D98")
    ax.tick_params(colors="#334E68", labelsize=9.5)

    legend_loc = "lower right" if reg["slope"] >= 0 else "lower left"
    ax.legend(
        loc=legend_loc,
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#D9E2EC",
        fontsize=8.8,
    )

    fig.tight_layout()
    return fig


def figure_to_png_bytes(fig: plt.Figure, dpi: int = 300) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight", facecolor=fig.get_facecolor())
    buf.seek(0)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Tamper-Proof PDF Report Generator (fpdf2)
# ---------------------------------------------------------------------------
def pdf_safe(text: Any) -> str:
    """Convert Unicode symbols cleanly to Latin-1-safe equivalents for core PDF fonts."""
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
        "’": "'",
        "‘": "'",
        "“": '"',
        "”": '"',
    }
    for src, dst in replacements.items():
        s = s.replace(src, dst)
    return s.encode("latin-1", "replace").decode("latin-1")


class CalibrationReportPDF(FPDF):
    def __init__(self, watermark_text: str, copyright_text: str) -> None:
        super().__init__(orientation="P", unit="mm", format="A4")
        self.watermark_text = pdf_safe(watermark_text)
        self.copyright_text = pdf_safe(copyright_text)
        self.set_auto_page_break(auto=True, margin=18)

    def header(self) -> None:
        # Subtle diagonal page watermark behind content
        self.set_font("Helvetica", "B", 26)
        self.set_text_color(230, 235, 240)
        with self.rotation(35, x=105, y=148):
            self.set_xy(15, 140)
            self.cell(180, 12, self.watermark_text, align="C")
        self.set_text_color(16, 42, 67)
        self.set_y(12)

    def footer(self) -> None:
        self.set_y(-14)
        self.set_draw_color(200, 212, 224)
        self.line(12, self.get_y(), 198, self.get_y())
        self.ln(1.5)
        self.set_font("Helvetica", "I", 7.5)
        self.set_text_color(95, 110, 125)
        self.cell(155, 5, self.copyright_text, align="L")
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

    pdf.set_fill_color(27, 73, 101)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 8.2)
    for h, w, a in zip(headers, col_widths, aligns):
        pdf.cell(w, 7, pdf_safe(h), border=1, align=a, fill=True)
    pdf.ln()

    pdf.set_font("Helvetica", "", 8.0)
    pdf.set_text_color(30, 41, 59)
    for r_idx, row in enumerate(rows):
        fill = r_idx % 2 == 1
        pdf.set_fill_color(244, 248, 251)
        for val, w, a in zip(row, col_widths, aligns):
            pdf.cell(w, 6.2, pdf_safe(val)[:28], border=1, align=a, fill=fill)
        pdf.ln()


def generate_pdf_report(
    assay_title: str,
    assay_mode: str,
    wavelength_nm: float,
    author_name: str,
    lab_name: str,
    reg: Dict[str, Any],
    calib_diag_df: pd.DataFrame,
    unknown_results_df: pd.DataFrame,
    plot_png_bytes: bytes,
    show_ic50: bool = False,
) -> bytes:
    watermark_text = f"{lab_name} - UV Calibrator"
    copyright_text = (
        f"© {COPYRIGHT_YEAR} {author_name}. All Rights Reserved. "
        "Generated for academic and research use."
    )

    pdf = CalibrationReportPDF(watermark_text=watermark_text, copyright_text=copyright_text)
    pdf.alias_nb_pages()
    pdf.add_page()

    # Title Banner
    pdf.set_fill_color(15, 41, 66)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, pdf_safe(f"  {assay_title}"), ln=True, fill=True)
    pdf.set_font("Helvetica", "", 8.8)
    pdf.set_fill_color(27, 73, 101)
    meta_line = (
        f"  Assay Mode: {assay_mode}  |  Wavelength: {wavelength_nm:.1f} nm  |  "
        f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    )
    pdf.cell(0, 6.5, pdf_safe(meta_line), ln=True, fill=True)
    pdf.ln(3)

    pdf.set_text_color(51, 78, 104)
    pdf.set_font("Helvetica", "", 8.8)
    pdf.cell(0, 5.5, pdf_safe(f"Prepared by: {author_name}   |   Lab / Affiliation: {lab_name}"), ln=True)
    pdf.ln(2)

    # Section 1: Regression Summary
    pdf.set_font("Helvetica", "B", 10.5)
    pdf.set_text_color(15, 41, 66)
    pdf.cell(0, 7, "1. Linear Regression Parameters & Linearity Diagnostics", ln=True)

    r2_val = reg["r_squared"]
    if r2_val >= R2_EXCELLENT_THRESHOLD:
        lin_status = "PASS - Excellent Linearity (R² >= 0.995)"
    elif r2_val >= R2_ACCEPTABLE_THRESHOLD:
        lin_status = "CAUTION - Moderate Linearity (0.980 <= R² < 0.995)"
    else:
        lin_status = "WARNING - Poor Linearity (R² < 0.980)"

    summary_rows = [
        ["Regression Equation", reg["equation"], "Coefficient of Determination (R²)", f"{r2_val:.5f}"],
        ["Slope (m)", f"{reg['slope']:.5f}", "Y-Intercept (c)", f"{reg['intercept']:.5f}"],
        ["Standards Count (n)", str(reg["n"]), "Flagged Outlier Points", str(reg["outlier_count"])],
        ["Linearity Status", lin_status, "Predicted Next Step", f"X={reg['next_x']:.2f} -> Y={reg['next_y_pred']:.4f}"],
    ]
    if show_ic50 and reg["ic50"] is not None and reg["ic50"] > 0:
        summary_rows.append(
            ["Estimated IC50", f"{reg['ic50']:.2f} µg/mL", "Residual Std. Error", f"{reg['s_err']:.5f}"]
        )

    _draw_pdf_table(
        pdf,
        headers=["Parameter", "Value", "Parameter", "Value"],
        rows=summary_rows,
        col_widths=[40, 53, 48, 45],
        aligns=["L", "L", "L", "L"],
    )
    pdf.ln(4)

    # Section 2: Calibration Curve Plot
    pdf.set_font("Helvetica", "B", 10.5)
    pdf.set_text_color(15, 41, 66)
    pdf.cell(0, 7, "2. Calibration Curve", ln=True)
    img_stream = io.BytesIO(plot_png_bytes)
    pdf.image(img_stream, x=15, w=180)
    pdf.ln(3)

    # Section 3: Input Calibration Data Table
    if pdf.get_y() > 220:
        pdf.add_page()
    pdf.set_font("Helvetica", "B", 10.5)
    pdf.set_text_color(15, 41, 66)
    pdf.cell(0, 7, "3. Calibration Standards & Residual Check", ln=True)

    diag_headers = list(calib_diag_df.columns)
    n_cols = len(diag_headers)
    total_w = 186.0
    col_w = [total_w / n_cols] * n_cols
    diag_rows = [
        [f"{v:.4f}" if isinstance(v, (float, np.floating)) else str(v) for v in row]
        for row in calib_diag_df.to_numpy()
    ]
    _draw_pdf_table(pdf, headers=diag_headers, rows=diag_rows, col_widths=col_w)
    pdf.ln(4)

    # Section 4: Unknown Sample Results
    if pdf.get_y() > 235:
        pdf.add_page()
    pdf.set_font("Helvetica", "B", 10.5)
    pdf.set_text_color(15, 41, 66)
    pdf.cell(0, 7, "4. Unknown Sample Calculations", ln=True)

    if not unknown_results_df.empty:
        unk_headers = list(unknown_results_df.columns)
        unk_w = [186.0 / len(unk_headers)] * len(unk_headers)
        unk_rows = [
            [
                "-" if pd.isna(v) else (f"{v:.4f}" if isinstance(v, (float, np.floating)) else str(v))
                for v in row
            ]
            for row in unknown_results_df.to_numpy()
        ]
        _draw_pdf_table(pdf, headers=unk_headers, rows=unk_rows, col_widths=unk_w)
    else:
        pdf.set_font("Helvetica", "I", 8.8)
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
        st.session_state["calib_tables"] = {
            name: cfg["sample_data"].copy() for name, cfg in ASSAY_PRESETS.items()
        }
    if "unknown_tables" not in st.session_state:
        st.session_state["unknown_tables"] = {
            name: cfg["sample_unknowns"].copy() for name, cfg in ASSAY_PRESETS.items()
        }
    if "active_assay" not in st.session_state:
        st.session_state["active_assay"] = "General UV-Vis Calibration"


# ---------------------------------------------------------------------------
# Main Streamlit Application
# ---------------------------------------------------------------------------
def main() -> None:
    st.set_page_config(
        page_title="UV-Vis Calibration & Unknown Finder",
        page_icon="🔬",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_custom_css()
    init_session_state()

    # --- Sidebar Navigation & Settings ---
    with st.sidebar:
        st.markdown("## 🔬 UV-Vis Calibrator")
        st.caption("Pharmaceutical & Biochemical Assay Suite")

        tool_mode = st.radio(
            "Navigation",
            options=["1. Live UV Calibration", "2. Unknown Sample Calculator"],
            index=0,
        )

        st.divider()

        assay_name = st.selectbox(
            "Assay Preset",
            options=list(ASSAY_PRESETS.keys()),
            index=list(ASSAY_PRESETS.keys()).index(st.session_state["active_assay"]),
        )
        st.session_state["active_assay"] = assay_name
        preset = ASSAY_PRESETS[assay_name]
        st.caption(preset["description"])

        assay_title = st.text_input(
            "Assay / Compound Title",
            value=f"{preset['short_name']} Calibration Curve",
        )
        wavelength_nm = st.number_input(
            "Detection Wavelength λmax (nm)",
            min_value=190.0,
            max_value=1100.0,
            value=float(preset["default_wavelength"]),
            step=1.0,
        )

        use_raw_abs = True
        control_abs = float(preset.get("default_control_abs", 0.850))
        if preset["supports_control_abs"]:
            st.markdown("##### Scavenging Assay Settings")
            input_choice = st.radio(
                "Standard Table Y-Input",
                options=["Raw Absorbance (AU)", f"Direct {preset['y_label']}"],
                index=0,
                help="Enter raw absorbance to auto-calculate % Inhibition/Scavenging from Control A0, or enter percentages directly.",
            )
            use_raw_abs = input_choice == "Raw Absorbance (AU)"
            control_abs = st.number_input(
                "Control Absorbance (A₀)",
                min_value=0.001,
                max_value=5.000,
                value=control_abs,
                step=0.010,
                format="%.3f",
            )

        st.divider()
        st.markdown("##### Attribution & Watermark")
        author_name = st.text_input("Author / Copyright Name", value=DEFAULT_AUTHOR)
        lab_name = st.text_input("Watermark Label (Name / Lab)", value=DEFAULT_LAB)

        st.divider()
        st.markdown("##### Linearity Check Thresholds")
        z_thresh = st.slider(
            "Std. Residual Flag Threshold (σ)",
            min_value=1.5,
            max_value=3.5,
            value=2.0,
            step=0.1,
        )
        pct_thresh = st.slider(
            "Relative Deviation Flag (%)",
            min_value=2.0,
            max_value=15.0,
            value=5.0,
            step=0.5,
        )

    # --- Hero Header ---
    st.markdown(
        f"""
        <div class="app-hero">
            <h1>UV-Vis Spectrophotometry Calibration &amp; Unknown Concentration Finder</h1>
            <p>Active Preset: <strong>{assay_name}</strong> &nbsp;|&nbsp; λ = {wavelength_nm:.1f} nm &nbsp;|&nbsp; Live OLS Regression &amp; Tamper-Proof Exports</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # --- Sync Standard Table Columns if Scavenging Y-Mode Changes ---
    current_calib_df = st.session_state["calib_tables"][assay_name]
    expected_y_col = "Absorbance (AU)" if (not preset["supports_control_abs"] or use_raw_abs) else preset["y_label"]
    if len(current_calib_df.columns) >= 2 and current_calib_df.columns[1] != expected_y_col:
        renamed_df = current_calib_df.copy()
        renamed_df.columns = [preset["x_label"], expected_y_col]
        if preset["supports_control_abs"] and not use_raw_abs and control_abs > 0:
            # Convert existing absorbance values to % inhibition for convenience
            vals = pd.to_numeric(renamed_df[expected_y_col], errors="coerce")
            if vals.max(skipna=True) <= 5.0:
                renamed_df[expected_y_col] = np.round(((control_abs - vals) / control_abs) * 100.0, 2)
        st.session_state["calib_tables"][assay_name] = renamed_df
        current_calib_df = renamed_df

    # Compute current regression from stored calibration table
    clean_df, x_vals, y_vals, x_label, y_label = prepare_calibration_series(
        st.session_state["calib_tables"][assay_name],
        assay_name=assay_name,
        use_raw_abs_for_scavenging=use_raw_abs,
        control_abs=control_abs,
    )
    reg = compute_linear_regression(
        x_vals,
        y_vals,
        outlier_z_threshold=z_thresh,
        rel_dev_threshold_pct=pct_thresh,
    )

    watermark_text = f"{lab_name.strip() or DEFAULT_LAB} - UV Calibrator"

    # Build calibration diagnostic table & figure whenever regression is valid
    calib_diag_df = pd.DataFrame()
    fig: Optional[plt.Figure] = None
    plot_png_bytes: Optional[bytes] = None
    if reg is not None:
        calib_diag_df = pd.DataFrame(
            {
                x_label: np.round(x_vals, 4),
                y_label: np.round(y_vals, 4),
                f"Predicted {y_label}": np.round(reg["y_pred"], 4),
                "Residual": np.round(reg["residuals"], 4),
                "Dev (%)": np.round(reg["pct_dev"], 2),
                "Linearity Check": ["⚠ Deviates" if f else "✓ Linear" for f in reg["outlier_flags"]],
            }
        )
        fig = build_calibration_figure(
            x_vals=x_vals,
            y_vals=y_vals,
            reg=reg,
            assay_title=assay_title,
            x_label=x_label,
            y_label=y_label,
            wavelength_nm=wavelength_nm,
            watermark_text=watermark_text,
            show_ic50=preset["supports_ic50"],
        )
        plot_png_bytes = figure_to_png_bytes(fig, dpi=300)

    # Sidebar live calibration status summary
    with st.sidebar:
        st.divider()
        st.markdown("##### Active Curve Status")
        if reg is not None:
            st.code(f"{reg['equation']}\nR² = {reg['r_squared']:.5f}", language=None)
        else:
            st.warning("Enter at least 2 valid standard points.")

    # =======================================================================
    # TOOL 1: LIVE UV CALIBRATION
    # =======================================================================
    if tool_mode == "1. Live UV Calibration":
        left_col, right_col = st.columns([1.02, 1.25], gap="large")

        with left_col:
            st.subheader("Calibration Standards Input")
            btn_c1, btn_c2 = st.columns(2)
            with btn_c1:
                if st.button("Load Preset Example", use_container_width=True):
                    st.session_state["calib_tables"][assay_name] = preset["sample_data"].copy()
                    st.rerun()
            with btn_c2:
                if st.button("Clear Table", use_container_width=True):
                    st.session_state["calib_tables"][assay_name] = pd.DataFrame(
                        columns=[preset["x_label"], expected_y_col]
                    )
                    st.rerun()

            edited_calib_df = st.data_editor(
                st.session_state["calib_tables"][assay_name],
                num_rows="dynamic",
                use_container_width=True,
                key=f"calib_editor_{assay_name}_{expected_y_col}",
                column_config={
                    preset["x_label"]: st.column_config.NumberColumn(format="%.4f"),
                    expected_y_col: st.column_config.NumberColumn(format="%.4f"),
                },
            )
            st.session_state["calib_tables"][assay_name] = edited_calib_df

            # Recompute live immediately from edited table
            clean_df, x_vals, y_vals, x_label, y_label = prepare_calibration_series(
                edited_calib_df,
                assay_name=assay_name,
                use_raw_abs_for_scavenging=use_raw_abs,
                control_abs=control_abs,
            )
            reg = compute_linear_regression(
                x_vals,
                y_vals,
                outlier_z_threshold=z_thresh,
                rel_dev_threshold_pct=pct_thresh,
            )

            if reg is not None:
                calib_diag_df = pd.DataFrame(
                    {
                        x_label: np.round(x_vals, 4),
                        y_label: np.round(y_vals, 4),
                        f"Predicted {y_label}": np.round(reg["y_pred"], 4),
                        "Residual": np.round(reg["residuals"], 4),
                        "Dev (%)": np.round(reg["pct_dev"], 2),
                        "Linearity Check": [
                            "⚠ Deviates" if f else "✓ Linear" for f in reg["outlier_flags"]
                        ],
                    }
                )
                fig = build_calibration_figure(
                    x_vals=x_vals,
                    y_vals=y_vals,
                    reg=reg,
                    assay_title=assay_title,
                    x_label=x_label,
                    y_label=y_label,
                    wavelength_nm=wavelength_nm,
                    watermark_text=watermark_text,
                    show_ic50=preset["supports_ic50"],
                )
                plot_png_bytes = figure_to_png_bytes(fig, dpi=300)

                st.markdown("#### Live Linearity & Next-Step Predictor")
                custom_next_x = st.number_input(
                    f"Predict {y_label} at {x_label}:",
                    value=float(round(reg["next_x"], 3)),
                    step=float(round(max(reg["step_x"], 0.1), 3)),
                    format="%.3f",
                )
                custom_next_y = reg["slope"] * custom_next_x + reg["intercept"]
                st.info(
                    f"**Predicted {y_label}** at **{custom_next_x:.3f} {preset['x_unit']}**: "
                    f"**{custom_next_y:.4f} {preset['y_unit']}**  "
                    f"*(auto next-step Δx = {reg['step_x']:.2f})*"
                )

                if reg["outlier_count"] > 0:
                    st.warning(
                        f"**Linearity Alert:** {reg['outlier_count']} point(s) deviate from the linear trend "
                        f"(|σ| > {z_thresh:.1f} or |Dev| > {pct_thresh:.1f}%). Inspect the table below or check cuvette/dilution accuracy."
                    )
                else:
                    st.success("All entered calibration points conform cleanly to the linear trend.")

                with st.expander("Point-by-Point Linearity & Residual Table", expanded=True):
                    st.dataframe(calib_diag_df, use_container_width=True, hide_index=True)
            else:
                st.info("Add at least **2 distinct concentration points** with valid numeric readings to compute live regression.")

        with right_col:
            st.subheader("Live Regression & Publication Plot")
            if reg is not None and fig is not None and plot_png_bytes is not None:
                r2 = reg["r_squared"]
                if r2 >= R2_EXCELLENT_THRESHOLD:
                    badge_html = (
                        f'<span class="status-badge badge-green">'
                        f"✓ Excellent Linearity (R² = {r2:.5f} ≥ 0.995)</span>"
                    )
                elif r2 >= R2_ACCEPTABLE_THRESHOLD:
                    badge_html = (
                        f'<span class="status-badge badge-amber">'
                        f"⚠ Moderate Linearity (R² = {r2:.5f} — Check Outliers)</span>"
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
                        <div style="margin-top: 0.5rem;">{badge_html}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                m1, m2, m3 = st.columns(3)
                m1.metric("Slope (m)", f"{reg['slope']:.5f}")
                m2.metric("Y-Intercept (c)", f"{reg['intercept']:.5f}")
                if preset["supports_ic50"] and reg["ic50"] is not None and reg["ic50"] > 0:
                    m3.metric("Estimated IC₅₀", f"{reg['ic50']:.2f} µg/mL")
                else:
                    m3.metric("R² Value", f"{r2:.5f}")

                st.pyplot(fig, use_container_width=True)
                plt.close(fig)

                # Evaluate unknown samples for inclusion in PDF report
                unk_results_for_pdf = evaluate_unknown_samples(
                    st.session_state["unknown_tables"][assay_name],
                    reg=reg,
                    assay_name=assay_name,
                    control_abs=control_abs,
                )

                pdf_bytes = generate_pdf_report(
                    assay_title=assay_title,
                    assay_mode=assay_name,
                    wavelength_nm=wavelength_nm,
                    author_name=author_name.strip() or DEFAULT_AUTHOR,
                    lab_name=lab_name.strip() or DEFAULT_LAB,
                    reg=reg,
                    calib_diag_df=calib_diag_df,
                    unknown_results_df=unk_results_for_pdf,
                    plot_png_bytes=plot_png_bytes,
                    show_ic50=preset["supports_ic50"],
                )

                dl1, dl2 = st.columns(2)
                safe_stem = "".join(c if c.isalnum() or c in "-_" else "_" for c in assay_title).strip("_") or "uv_calibration"
                with dl1:
                    st.download_button(
                        label="📥 Download Graph (PNG, 300 DPI)",
                        data=plot_png_bytes,
                        file_name=f"{safe_stem}_curve.png",
                        mime="image/png",
                        use_container_width=True,
                    )
                with dl2:
                    st.download_button(
                        label="📄 Download Report (PDF)",
                        data=pdf_bytes,
                        file_name=f"{safe_stem}_report.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                    )
            else:
                st.warning("Calibration plot and exports will appear once at least 2 valid data points are entered.")

    # =======================================================================
    # TOOL 2: UNKNOWN SAMPLE CALCULATOR
    # =======================================================================
    else:
        st.subheader("Unknown Sample Calculator")

        if reg is None:
            st.error(
                "No active calibration curve found. Switch to **1. Live UV Calibration** in the sidebar "
                "and enter at least 2 valid standard points first."
            )
        else:
            # Active calibration reference bar
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Active Equation", reg["equation"])
            c2.metric("Slope (m)", f"{reg['slope']:.5f}")
            c3.metric("Y-Intercept (c)", f"{reg['intercept']:.5f}")
            c4.metric("R²", f"{reg['r_squared']:.5f}")

            ee_method = "Indirect (Free Drug in Supernatant)"
            if preset["supports_ee_dl"]:
                ee_method = st.radio(
                    "Entrapment Calculation Method",
                    options=[
                        "Indirect (Free Drug in Supernatant)",
                        "Direct (Extracted / Lysed Entrapped Drug)",
                    ],
                    horizontal=True,
                    help="Indirect subtracts measured free drug from Total Drug; Direct uses measured drug as Entrapped Drug.",
                )

            st.markdown("#### Enter Unknown Test Sample Readings")
            ub1, ub2, _ = st.columns([1, 1, 2])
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
                use_container_width=True,
                key=f"unknown_editor_{assay_name}",
            )
            st.session_state["unknown_tables"][assay_name] = edited_unk_df

            unk_results_df = evaluate_unknown_samples(
                edited_unk_df,
                reg=reg,
                assay_name=assay_name,
                control_abs=control_abs,
                ee_method=ee_method,
            )

            st.markdown("#### Computed Unknown Sample Results")
            if not unk_results_df.empty:
                st.dataframe(unk_results_df, use_container_width=True, hide_index=True)

                # Batch summary statistics
                numeric_summary_col = (
                    "% EE"
                    if preset["supports_ee_dl"]
                    else (
                        preset["y_label"]
                        if preset["supports_control_abs"]
                        else f"Final Conc. ({preset['x_unit']})"
                    )
                )
                valid_series = pd.to_numeric(unk_results_df[numeric_summary_col], errors="coerce").dropna()
                if len(valid_series) >= 1:
                    s1, s2, s3 = st.columns(3)
                    mean_val = float(valid_series.mean())
                    sd_val = float(valid_series.std(ddof=1)) if len(valid_series) > 1 else 0.0
                    rsd_val = (sd_val / mean_val * 100.0) if (len(valid_series) > 1 and abs(mean_val) > 1e-12) else 0.0
                    s1.metric(f"Mean {numeric_summary_col}", f"{mean_val:.3f}")
                    s2.metric("Std. Deviation (SD)", f"{sd_val:.3f}")
                    s3.metric("% RSD", f"{rsd_val:.2f}%")

                # Exports directly from Unknown Calculator as well
                if fig is not None and plot_png_bytes is not None:
                    plt.close(fig)
                    pdf_bytes = generate_pdf_report(
                        assay_title=assay_title,
                        assay_mode=assay_name,
                        wavelength_nm=wavelength_nm,
                        author_name=author_name.strip() or DEFAULT_AUTHOR,
                        lab_name=lab_name.strip() or DEFAULT_LAB,
                        reg=reg,
                        calib_diag_df=calib_diag_df,
                        unknown_results_df=unk_results_df,
                        plot_png_bytes=plot_png_bytes,
                        show_ic50=preset["supports_ic50"],
                    )
                    safe_stem = "".join(c if c.isalnum() or c in "-_" else "_" for c in assay_title).strip("_") or "uv_calibration"
                    e1, e2, e3 = st.columns(3)
                    with e1:
                        st.download_button(
                            label="📄 Download Full Report (PDF)",
                            data=pdf_bytes,
                            file_name=f"{safe_stem}_report.pdf",
                            mime="application/pdf",
                            use_container_width=True,
                        )
                    with e2:
                        st.download_button(
                            label="📥 Download Graph (PNG, 300 DPI)",
                            data=plot_png_bytes,
                            file_name=f"{safe_stem}_curve.png",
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

    # --- Tamper-Proof Copyright Footer ---
    display_author = author_name.strip() or DEFAULT_AUTHOR
    st.markdown(
        f"""
        <div class="footer-bar">
            © {COPYRIGHT_YEAR} {display_author}. All Rights Reserved. Generated for academic and research use.
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()