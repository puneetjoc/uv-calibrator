"""
UV-Vis Calibrator — Official Research Application
Department of Pharmaceutical Sciences (KUDOPS), Kumaun University, Bhimtal
"""

from __future__ import annotations

import base64
import io
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.ticker import AutoMinorLocator
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from fpdf import FPDF

try:
    import qrcode

    HAS_QRCODE = True
except ImportError:
    HAS_QRCODE = False

matplotlib.use("Agg")

# Safe cache_data wrapper (show_spinner=False keeps reruns completely silent & smooth)
st_cache_data = getattr(st, "cache_data", lambda **kw: (lambda fn: fn))

# ---------------------------------------------------------------------------
# Institutional Branding, Citation & Constants
# ---------------------------------------------------------------------------
INSTITUTION_NAME = "Kumaun University, Bhimtal"
DEPARTMENT_NAME = "Department of Pharmaceutical Sciences (KUDOPS)"
DEVELOPER_NAME = "Puneet Joshi"
GUIDE_NAME = "Dr. Rajeshwar Kamal Kant Arya"
AUTHOR_EMAIL = "puneetjoc@gmail.com"
AUTHOR_LINKEDIN = "https://www.linkedin.com/in/puneetjoc/"
COPYRIGHT_YEAR = 2026

APP_URL = "https://kudops-uv-calibrator.streamlit.app"

APA_CITATION = (
    "Joshi, P., & Arya, R. K. K. (2026). UV-Vis Calibrator Tool: Official Research "
    "Application for Spectrophotometry Calibration & Unknown Concentration Analysis "
    "(Version 1.0) [Computer software]. Department of Pharmaceutical Sciences (KUDOPS), "
    f"Kumaun University, Bhimtal. {APP_URL}"
)

GRAPH_ATTRIBUTION_TEXT = (
    f"Developed by {DEVELOPER_NAME} | KUDOPS, {INSTITUTION_NAME} - UV Calibrator"
)
COPYRIGHT_LINE_1 = f"© {COPYRIGHT_YEAR} {DEVELOPER_NAME} & {GUIDE_NAME}"
COPYRIGHT_LINE_2 = ""

# Purely scientific & institutional intro (no personal contact details)
APP_INTRO_TEXT = (
    "An analytical UV-Vis spectrophotometry tool for building publication-ready "
    "calibration curves, checking point-by-point linearity, predicting absorbances, "
    "and calculating unknown sample concentrations with instant high-resolution PNG and PDF exports."
)

ACK_WEB_TEXT = (
    "With gratitude to Almighty God, we thank the "
    "Department of Pharmaceutical Sciences, Bhimtal, Kumaun University, "
    f"and {GUIDE_NAME} for their guidance and academic support in developing this tool."
)

ACK_PDF_TEXT = ACK_WEB_TEXT

# Crisp Inline SVG Icons (Email & LinkedIn)
EMAIL_SVG_ICON = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" '
    'fill="none" stroke="#1B365D" stroke-width="2.1" stroke-linecap="round" '
    'stroke-linejoin="round" style="vertical-align:middle;margin-right:6px;">'
    '<rect x="2" y="4" width="20" height="16" rx="2.5"></rect>'
    '<path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"></path>'
    "</svg>"
)

LINKEDIN_SVG_ICON = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" '
    'style="vertical-align:middle;margin-right:6px;">'
    '<rect width="24" height="24" rx="4" fill="#0A66C2"/>'
    '<path fill="#FFFFFF" d="M6.94 8.5a1.56 1.56 0 1 1 0-3.12 1.56 1.56 0 0 1 0 3.12z'
    'M5.56 9.85h2.76V18.5H5.56V9.85zm4.49 0h2.64v1.18h.04c.37-.7 1.27-1.43 2.61-1.43 '
    '2.79 0 3.31 1.84 3.31 4.23v4.67h-2.76v-4.14c0-.99-.02-2.26-1.38-2.26-1.38 0-1.59 '
    '1.08-1.59 2.19v4.21H10.05V9.85z"/>'
    "</svg>"
)

GRID_ROWS = 10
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
    """Render official local Kumaun University logo if present, else a formal KUDOPS crest."""
    logo_path = get_local_logo_path()
    if logo_path is not None:
        mime = "image/png" if logo_path.suffix.lower() == ".png" else "image/jpeg"
        b64 = base64.b64encode(logo_path.read_bytes()).decode("ascii")
        return (
            f'<img class="ku-header-logo ku-header-logo-raster" '
            f'src="data:{mime};base64,{b64}" alt="Kumaun University Logo" />'
        )

    svg = """
    <svg xmlns="http://www.w3.org/2000/svg" width="108" height="108" viewBox="0 0 120 120">
      <circle cx="60" cy="60" r="56" fill="#FFFFFF" stroke="#B45309" stroke-width="3.2"/>
      <circle cx="60" cy="60" r="49" fill="#1B365D" stroke="#8B2635" stroke-width="2.2"/>
      <circle cx="60" cy="60" r="43" fill="none" stroke="#D4AF37" stroke-width="1" stroke-dasharray="3,2"/>
      <text x="60" y="33" text-anchor="middle" fill="#F8FAFC" font-family="Georgia, serif" font-size="9.2" font-weight="bold" letter-spacing="1.1">KU · BHIMTAL</text>
      <path d="M34 50 L60 40 L86 50 L60 60 Z" fill="#D4AF37"/>
      <rect x="57" y="59" width="6" height="17" rx="2" fill="#F8FAFC"/>
      <circle cx="60" cy="79" r="3.5" fill="#8B2635"/>
      <text x="60" y="96" text-anchor="middle" fill="#D4AF37" font-family="Arial, sans-serif" font-size="11.5" font-weight="bold" letter-spacing="1.4">KUDOPS</text>
    </svg>
    """
    b64_svg = base64.b64encode(svg.strip().encode("utf-8")).decode("ascii")
    return f'<img class="ku-header-logo" src="data:image/svg+xml;base64,{b64_svg}" alt="Kumaun University KUDOPS Crest" />'


def generate_qr_png_bytes(
    url: str,
    box_size: int = 6,
    border: int = 2,
) -> Optional[bytes]:
    if not HAS_QRCODE:
        return None
    qr = qrcode.QRCode(version=None, box_size=box_size, border=border)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#1B365D", back_color="#FFFFFF")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Bidirectional Excel-Like Spreadsheet Component (Pure HTML/JS, Zero Blink)
# ---------------------------------------------------------------------------
EXCEL_GRID_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    background: transparent;
    color: #1E293B;
    overflow: hidden;
  }
  .sheet-wrap {
    width: 100%;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    overflow: hidden;
    background: #FFFFFF;
  }
  table.sheet {
    width: 100%;
    border-collapse: collapse;
    table-layout: fixed;
  }
  table.sheet thead th {
    background-color: #1B365D;
    color: #FFFFFF;
    font-size: 13px;
    font-weight: 700;
    padding: 9px 10px;
    text-align: left;
    border-right: 1px solid rgba(255, 255, 255, 0.18);
    user-select: none;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  table.sheet thead th:last-child { border-right: none; }
  table.sheet thead th.col-num { text-align: right; }
  table.sheet thead th.row-idx-hdr {
    width: 34px;
    text-align: center;
    padding: 9px 4px;
    color: #CBD5E1;
    font-weight: 600;
    font-size: 11px;
  }
  table.sheet tbody tr {
    background-color: #FFFFFF;
    transition: background-color 0.08s ease;
  }
  table.sheet tbody tr:nth-child(even) {
    background-color: #F8FAFC;
  }
  table.sheet tbody td {
    border-top: 1px solid #E2E8F0;
    border-right: 1px solid #E2E8F0;
    padding: 0;
    height: 33px;
    vertical-align: middle;
  }
  table.sheet tbody td:last-child { border-right: none; }
  table.sheet tbody td.row-idx {
    width: 34px;
    text-align: center;
    font-size: 11px;
    font-weight: 600;
    color: #94A3B8;
    background-color: #F1F5F9;
    user-select: none;
  }
  table.sheet tbody td input.cell-input {
    width: 100%;
    height: 33px;
    border: 2px solid transparent;
    outline: none;
    background: transparent;
    padding: 4px 10px;
    font-size: 13.5px;
    font-family: inherit;
    color: #0F172A;
    font-variant-numeric: tabular-nums;
  }
  table.sheet tbody td input.cell-input.num-cell {
    text-align: right;
  }
  table.sheet tbody td input.cell-input::placeholder {
    color: #CBD5E1;
  }
  table.sheet tbody td input.cell-input:focus {
    border-color: #1B365D;
    background-color: #EFF6FF;
  }
  .sheet-hint {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 5px 10px;
    background-color: #F8FAFC;
    border-top: 1px solid #E2E8F0;
    font-size: 11px;
    color: #64748B;
  }
  .add-row-btn {
    border: 1px solid #CBD5E1;
    background: #FFFFFF;
    color: #1B365D;
    font-size: 11px;
    font-weight: 600;
    padding: 3px 9px;
    border-radius: 5px;
    cursor: pointer;
    white-space: nowrap;
    flex-shrink: 0;
  }
  @media (max-width: 520px) {
    .sheet-hint {
      gap: 8px;
      font-size: 10.5px;
      padding: 6px 8px;
    }
    table.sheet thead th {
      font-size: 12px;
      white-space: normal;
      word-break: break-word;
      overflow: visible;
      text-overflow: unset;
      padding: 8px 6px;
      line-height: 1.25;
    }
    table.sheet tbody td input.cell-input {
      font-size: 13px;
      padding: 4px 7px;
    }
  }
  .add-row-btn:hover {
    background: #F1F5F9;
    border-color: #1B365D;
  }
</style>
</head>
<body>
  <div class="sheet-wrap">
    <table class="sheet" id="sheetTable">
      <thead><tr id="headerRow"></tr></thead>
      <tbody id="sheetBody"></tbody>
    </table>
    <div class="sheet-hint">
      <span>Tip: Use Arrow keys, Tab, Enter, or paste directly from Excel</span>
      <button type="button" class="add-row-btn" id="addRowBtn">+ Add Row</button>
    </div>
  </div>
<script>
(function() {
  let isInitialized = false;
  let colCount = 2;
  let colTypes = [];
  let colPlaceholders = [];
  let lastSentJson = "";

  function sendMsg(type, payload) {
    window.parent.postMessage(
      Object.assign({ isStreamlitMessage: true, type: type }, payload || {}),
      "*"
    );
  }

  function syncHeight() {
    const h = document.documentElement.scrollHeight || document.body.scrollHeight;
    sendMsg("streamlit:setFrameHeight", { height: Math.max(h + 2, 160) });
  }

  function collectRows() {
    const tbody = document.getElementById("sheetBody");
    const out = [];
    for (let r = 0; r < tbody.rows.length; r++) {
      const inputs = tbody.rows[r].querySelectorAll("input.cell-input");
      const rowVals = [];
      for (let c = 0; c < inputs.length; c++) {
        rowVals.push(inputs[c].value.trim());
      }
      out.push(rowVals);
    }
    return out;
  }

  function sanitizeNumeric(val) {
    let s = String(val || "").replace(/[^0-9.\-]/g, "");
    const neg = s.startsWith("-");
    s = s.replace(/-/g, "");
    const firstDot = s.indexOf(".");
    if (firstDot !== -1) {
      s = s.slice(0, firstDot + 1) + s.slice(firstDot + 1).replace(/\./g, "");
    }
    return (neg ? "-" : "") + s;
  }

  function isNumericStr(s) {
    if (!s || s === "-" || s === "." || s === "-.") return false;
    const n = Number(s);
    return !Number.isNaN(n) && Number.isFinite(n);
  }

  function effectiveSignature(rows) {
    const eff = [];
    for (let r = 0; r < rows.length; r++) {
      const row = rows[r];
      if (colCount === 2) {
        if (isNumericStr(row[0]) && isNumericStr(row[1])) {
          eff.push([row[0], row[1]]);
        }
      } else if (colCount === 3) {
        if (isNumericStr(row[1])) {
          eff.push([row[0], row[1], row[2]]);
        }
      } else {
        eff.push(row);
      }
    }
    return JSON.stringify(eff);
  }

  function emitIfChanged() {
    const rows = collectRows();
    const sig = effectiveSignature(rows);
    if (sig !== lastSentJson) {
      lastSentJson = sig;
      sendMsg("streamlit:setComponentValue", { value: rows, dataType: "json" });
    }
  }

  function focusCell(r, c) {
    const tbody = document.getElementById("sheetBody");
    if (r < 0) return;
    while (r >= tbody.rows.length) {
      appendRow(Array(colCount).fill(""));
    }
    if (c < 0 || c >= colCount) return;
    const inp = tbody.rows[r].querySelectorAll("input.cell-input")[c];
    if (inp) {
      inp.focus();
    }
  }

  function appendRow(values) {
    const tbody = document.getElementById("sheetBody");
    const rIdx = tbody.rows.length;
    const tr = document.createElement("tr");

    const idxTd = document.createElement("td");
    idxTd.className = "row-idx";
    idxTd.textContent = String(rIdx + 1);
    tr.appendChild(idxTd);

    for (let c = 0; c < colCount; c++) {
      const td = document.createElement("td");
      const inp = document.createElement("input");
      inp.type = "text";
      inp.autocomplete = "off";
      inp.spellcheck = false;
      const isNum = colTypes[c] === "number";
      inp.className = isNum ? "cell-input num-cell" : "cell-input";
      if (isNum) {
        inp.setAttribute("inputmode", "decimal");
      }
      if (colPlaceholders[c]) {
        inp.placeholder = colPlaceholders[c];
      }
      inp.value = (values && values[c] !== undefined && values[c] !== null) ? String(values[c]) : "";

      if (isNum) {
        inp.addEventListener("input", function() {
          const cleaned = sanitizeNumeric(inp.value);
          if (inp.value !== cleaned) {
            inp.value = cleaned;
          }
        });
      }

      inp.addEventListener("blur", function() {
        if (isNum) {
          inp.value = sanitizeNumeric(inp.value);
        }
        emitIfChanged();
      });

      inp.addEventListener("keydown", function(e) {
        const curTr = inp.closest("tr");
        const curR = Array.prototype.indexOf.call(tbody.rows, curTr);
        const curInputs = curTr.querySelectorAll("input.cell-input");
        const curC = Array.prototype.indexOf.call(curInputs, inp);

        if (e.key === "Enter") {
          e.preventDefault();
          emitIfChanged();
          if (e.shiftKey) {
            focusCell(curR - 1, curC);
          } else {
            focusCell(curR + 1, curC);
          }
        } else if (e.key === "ArrowDown") {
          e.preventDefault();
          emitIfChanged();
          focusCell(curR + 1, curC);
        } else if (e.key === "ArrowUp") {
          e.preventDefault();
          emitIfChanged();
          focusCell(curR - 1, curC);
        } else if (e.key === "ArrowRight") {
          const atEnd = inp.selectionStart === inp.value.length && inp.selectionEnd === inp.value.length;
          const allSel = inp.selectionStart === 0 && inp.selectionEnd === inp.value.length;
          if ((atEnd || allSel) && curC + 1 < colCount) {
            e.preventDefault();
            emitIfChanged();
            focusCell(curR, curC + 1);
          }
        } else if (e.key === "ArrowLeft") {
          const atStart = inp.selectionStart === 0 && inp.selectionEnd === 0;
          const allSel = inp.selectionStart === 0 && inp.selectionEnd === inp.value.length;
          if ((atStart || allSel) && curC - 1 >= 0) {
            e.preventDefault();
            emitIfChanged();
            focusCell(curR, curC - 1);
          }
        } else if (e.key === "Tab" && !e.shiftKey) {
          if (curR === tbody.rows.length - 1 && curC === colCount - 1) {
            e.preventDefault();
            emitIfChanged();
            focusCell(curR + 1, 0);
          }
        }
      });

      inp.addEventListener("paste", function(e) {
        const text = (e.clipboardData || window.clipboardData).getData("text");
        if (!text || (text.indexOf("\t") === -1 && text.indexOf("\n") === -1)) {
          return;
        }
        e.preventDefault();
        const curTr = inp.closest("tr");
        const startR = Array.prototype.indexOf.call(tbody.rows, curTr);
        const curInputs = curTr.querySelectorAll("input.cell-input");
        const startC = Array.prototype.indexOf.call(curInputs, inp);

        const pastedLines = text.replace(/\r\n/g, "\n").replace(/\r/g, "\n").split("\n");
        while (pastedLines.length > 0 && pastedLines[pastedLines.length - 1].trim() === "") {
          pastedLines.pop();
        }
        pastedLines.forEach(function(line, rOff) {
          const targetR = startR + rOff;
          while (targetR >= tbody.rows.length) {
            appendRow(Array(colCount).fill(""));
          }
          const rowInputs = tbody.rows[targetR].querySelectorAll("input.cell-input");
          const parts = line.split("\t");
          parts.forEach(function(val, cOff) {
            const targetC = startC + cOff;
            if (targetC < colCount && rowInputs[targetC]) {
              const rawVal = val.trim();
              rowInputs[targetC].value = colTypes[targetC] === "number" ? sanitizeNumeric(rawVal) : rawVal;
            }
          });
        });
        syncHeight();
        emitIfChanged();
      });

      td.appendChild(inp);
      tr.appendChild(td);
    }

    tbody.appendChild(tr);
    syncHeight();
  }

  function updateHeaders(columns, types, widths) {
    const headerRow = document.getElementById("headerRow");
    headerRow.innerHTML = "";
    const idxTh = document.createElement("th");
    idxTh.className = "row-idx-hdr";
    idxTh.textContent = "#";
    headerRow.appendChild(idxTh);

    for (let c = 0; c < columns.length; c++) {
      const th = document.createElement("th");
      if (types[c] === "number") th.className = "col-num";
      if (widths && widths[c]) th.style.width = widths[c];
      th.textContent = columns[c];
      headerRow.appendChild(th);
    }
  }

  document.getElementById("addRowBtn").addEventListener("click", function() {
    appendRow(Array(colCount).fill(""));
    const tbody = document.getElementById("sheetBody");
    focusCell(tbody.rows.length - 1, 0);
  });

  window.addEventListener("message", function(event) {
    if (!event.data || event.data.type !== "streamlit:render") return;
    const args = event.data.args || {};
    const columns = args.columns || ["Column 1", "Column 2"];
    const types = args.col_types || columns.map(() => "number");
    const widths = args.col_widths || [];
    const placeholders = args.col_placeholders || [];
    const initialRows = args.initial_rows || [];
    const minRows = args.min_rows || 10;

    colCount = columns.length;
    colTypes = types;
    colPlaceholders = placeholders;

    updateHeaders(columns, types, widths);

    if (!isInitialized) {
      isInitialized = true;
      const tbody = document.getElementById("sheetBody");
      tbody.innerHTML = "";
      const totalRows = Math.max(minRows, initialRows.length);
      for (let r = 0; r < totalRows; r++) {
        appendRow(initialRows[r] || Array(colCount).fill(""));
      }
      lastSentJson = effectiveSignature(collectRows());
      syncHeight();
    }
  });

  sendMsg("streamlit:componentReady", { apiVersion: 1 });
})();
</script>
</body>
</html>
"""


def _get_excel_grid_component():
    comp_dir = Path(tempfile.gettempdir()) / "kudops_excel_grid_v1"
    comp_dir.mkdir(parents=True, exist_ok=True)
    index_file = comp_dir / "index.html"
    if not index_file.exists() or index_file.read_text(encoding="utf-8") != EXCEL_GRID_HTML:
        index_file.write_text(EXCEL_GRID_HTML, encoding="utf-8")
    return components.declare_component("kudops_excel_grid", path=str(comp_dir))


_EXCEL_GRID_COMPONENT = _get_excel_grid_component() if hasattr(components, "declare_component") else None


def render_excel_grid(
    columns: List[str],
    col_types: List[str],
    initial_rows: List[List[str]],
    key: str,
    min_rows: int = GRID_ROWS,
    col_widths: Optional[List[str]] = None,
    col_placeholders: Optional[List[str]] = None,
) -> List[List[str]]:
    if _EXCEL_GRID_COMPONENT is None:
        return initial_rows
    val = _EXCEL_GRID_COMPONENT(
        columns=columns,
        col_types=col_types,
        col_widths=col_widths or [],
        col_placeholders=col_placeholders or [""] * len(columns),
        initial_rows=initial_rows,
        min_rows=min_rows,
        key=key,
        default=initial_rows,
    )
    return val if isinstance(val, list) else initial_rows


# ---------------------------------------------------------------------------
# Formal Academic Color Palette & Responsive CSS
# Primary Navy: #1B365D | Slate: #334155 | Tint: #F8FAFC/#F1F5F9 | Accent: #8B2635 / #B45309
# ---------------------------------------------------------------------------
def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
            /* Hide sidebar only */
            [data-testid="stSidebar"],
            [data-testid="collapsedControl"] {
                display: none !important;
            }
            /* Prevent Streamlit rerun dimming, white flashes, and scroll-to-top jumps */
            [data-stale="true"],
            [data-stale="true"] * {
                opacity: 1 !important;
                transition: none !important;
            }
            /* Prevent Streamlit top toolbar from overlapping the official header */
            .block-container {
                padding-top: 3.4rem !important;
                padding-bottom: 2.2rem !important;
                max-width: 1180px;
            }
            /* Formal University Institutional Header (Desktop: optically centered text with plain logo on left) */
            .official-header {
                background-color: #1B365D;
                color: #FFFFFF;
                padding: 1.35rem 1.8rem;
                border-radius: 12px;
                border-bottom: 4px solid #8B2635;
                margin-bottom: 0.95rem;
                box-shadow: 0 6px 20px rgba(27, 54, 93, 0.16);
                display: grid;
                grid-template-columns: 96px 1fr 96px;
                grid-template-rows: auto auto auto;
                column-gap: 1.25rem;
                row-gap: 0.12rem;
                align-items: center;
                box-sizing: border-box;
                width: 100%;
            }
            .header-logo-wrap {
                grid-column: 1;
                grid-row: 1 / span 3;
                align-self: center;
            }
            .ku-header-logo {
                width: 96px;
                height: 96px;
                flex-shrink: 0;
                display: block;
            }
            .ku-header-logo-raster {
                object-fit: contain;
                background: transparent;
                padding: 0;
                border: none;
                box-sizing: border-box;
            }
            .header-inst {
                grid-column: 2;
                grid-row: 1;
                text-align: center;
                font-size: clamp(0.80rem, 2.4vw, 0.98rem);
                text-transform: uppercase;
                letter-spacing: 0.06em;
                color: #FDE68A;
                font-weight: 700;
                margin-bottom: 0.18rem;
                word-break: normal;
                overflow-wrap: break-word;
                hyphens: none;
            }
            .header-title {
                grid-column: 2;
                grid-row: 2;
                text-align: center;
                font-size: clamp(1.5rem, 4.5vw, 2.3rem);
                font-weight: 800;
                color: #FFFFFF;
                margin: 0;
                line-height: 1.18;
                letter-spacing: -0.01em;
                word-break: normal;
                overflow-wrap: break-word;
                hyphens: none;
            }
            .header-credits {
                grid-column: 2;
                grid-row: 3;
                text-align: center;
                display: flex;
                justify-content: center;
                align-items: center;
                gap: 0.5rem;
                margin-top: 0.36rem;
                font-size: clamp(0.80rem, 2.2vw, 0.94rem);
                color: #E2E8F0;
                line-height: 1.45;
                word-break: normal;
                overflow-wrap: break-word;
            }
            .header-credits strong {
                color: #FFFFFF;
            }
            /* Academic Intro Card Below Header */
            .intro-card {
                background-color: #F8FAFC;
                border: 1px solid #CBD5E1;
                border-left: 4px solid #1B365D;
                border-radius: 8px;
                padding: 0.9rem 1.2rem;
                margin-bottom: 1.1rem;
            }
            .intro-card p {
                margin: 0;
                font-size: 0.91rem;
                color: #334155;
                line-height: 1.58;
                text-align: justify;
            }
            /* Formal Section Subheader */
            .sec-heading {
                background-color: #F1F5F9;
                border-left: 4px solid #1B365D;
                color: #1B365D;
                padding: 0.45rem 0.85rem;
                border-radius: 6px;
                font-size: 1.0rem;
                font-weight: 700;
                margin: 0.2rem 0 0.7rem 0;
            }
            /* Spacious Non-Clipping Tab Highlight Box */
            div[data-baseweb="tab-list"] {
                gap: 12px !important;
                border-bottom: 2px solid #CBD5E1 !important;
                padding-bottom: 6px !important;
                margin-bottom: 1.05rem !important;
                background: transparent !important;
                overflow: visible !important;
            }
            button[data-baseweb="tab"] {
                width: auto !important;
                min-width: max-content !important;
                padding: 10px 24px !important;
                border-radius: 10px !important;
                background-color: #F1F5F9 !important;
                color: #1E293B !important;
                font-weight: 600 !important;
                border: 1px solid #CBD5E1 !important;
                height: auto !important;
                overflow: visible !important;
                white-space: nowrap !important;
                transition: background-color 0.18s ease, color 0.18s ease !important;
            }
            button[data-baseweb="tab"] p {
                overflow: visible !important;
                text-overflow: unset !important;
                white-space: nowrap !important;
                font-size: 0.95rem !important;
                font-weight: 600 !important;
            }
            button[data-baseweb="tab"]:hover {
                background-color: #E2E8F0 !important;
                color: #1B365D !important;
            }
            button[data-baseweb="tab"][aria-selected="true"] {
                background-color: #1B365D !important;
                color: #FFFFFF !important;
                border-color: #1B365D !important;
            }
            button[data-baseweb="tab"][aria-selected="true"] p {
                color: #FFFFFF !important;
            }
            div[data-baseweb="tab-highlight"] {
                display: none !important;
            }
            /* Academic Metric Cards */
            [data-testid="stMetric"] {
                background-color: #F8FAFC;
                border: 1px solid #CBD5E1;
                border-top: 3px solid #1B365D;
                border-radius: 8px;
                padding: 0.7rem 0.9rem;
            }
            [data-testid="stMetricLabel"] {
                color: #334155 !important;
                font-weight: 600 !important;
            }
            [data-testid="stMetricValue"] {
                color: #1B365D !important;
                font-weight: 700 !important;
            }
            /* Primary Navy Download Buttons & Muted Burgundy Clear Button */
            [data-testid="stDownloadButton"] button {
                background-color: #1B365D !important;
                color: #FFFFFF !important;
                border: 1px solid #1B365D !important;
                border-radius: 8px !important;
                font-weight: 600 !important;
                white-space: normal !important;
                word-break: break-word !important;
                height: auto !important;
                min-height: 2.75rem !important;
                line-height: 1.3 !important;
                padding: 0.5rem 0.85rem !important;
                transition: background-color 0.15s ease !important;
            }
            [data-testid="stDownloadButton"] button:hover {
                background-color: #142847 !important;
                border-color: #142847 !important;
            }
            [data-testid="stButton"] button {
                border-radius: 8px !important;
                font-weight: 600 !important;
                border: 1px solid #8B2635 !important;
                background-color: #FFFFFF !important;
                color: #8B2635 !important;
                white-space: nowrap !important;
                padding: 0.45rem 0.9rem !important;
            }
            [data-testid="stButton"] button:hover {
                background-color: #FDF2F4 !important;
            }
            .eq-card {
                background-color: #F8FAFC;
                border: 1px solid #CBD5E1;
                border-left: 4px solid #1B365D;
                border-radius: 8px;
                padding: 0.85rem 1.05rem;
                margin-bottom: 0.85rem;
                display: flex;
                justify-content: space-between;
                align-items: center;
                gap: 0.9rem;
            }
            .eq-left {
                min-width: 0;
                flex: 1 1 auto;
            }
            .eq-right {
                flex-shrink: 0;
                text-align: right;
                padding-left: 0.95rem;
                border-left: 1px solid #CBD5E1;
            }
            .eq-card .eq-title {
                font-size: 0.74rem;
                text-transform: uppercase;
                letter-spacing: 0.06em;
                color: #334155;
                font-weight: 700;
                margin-bottom: 0.18rem;
            }
            .eq-card .eq-formula {
                font-size: clamp(0.95rem, 2.8vw, 1.20rem);
                font-weight: 800;
                color: #1B365D;
                font-family: "Courier New", monospace;
            }
            .eq-card .eq-r2-val {
                font-size: clamp(1.15rem, 3.6vw, 1.55rem);
                font-weight: 800;
                color: #1B365D;
                line-height: 1.15;
                font-variant-numeric: tabular-nums;
            }
            .status-badge {
                display: inline-block;
                padding: 0.26rem 0.72rem;
                border-radius: 999px;
                font-size: 0.79rem;
                font-weight: 600;
            }
            .badge-green {
                background-color: #E6F4EA;
                color: #137333;
                border: 1px solid #A8DAB5;
            }
            .badge-amber {
                background-color: #FEF7E0;
                color: #B45309;
                border: 1px solid #FDE68A;
            }
            .badge-red {
                background-color: #FDF2F4;
                color: #8B2635;
                border: 1px solid #F5C2C7;
            }
            .simple-box {
                background-color: #F8FAFC;
                border: 1px solid #CBD5E1;
                border-left: 4px solid #1B365D;
                border-radius: 8px;
                padding: 0.75rem 1.0rem;
                margin-bottom: 0.75rem;
                font-size: 0.93rem;
                color: #1E293B;
            }
            .simple-box-warn {
                background-color: #FEF7E0;
                border: 1px solid #FDE68A;
                border-left: 4px solid #B45309;
                border-radius: 8px;
                padding: 0.75rem 1.0rem;
                margin-bottom: 0.75rem;
                font-size: 0.93rem;
                color: #78350F;
            }
            .simple-box-ok {
                background-color: #E6F4EA;
                border: 1px solid #A8DAB5;
                border-left: 4px solid #137333;
                border-radius: 8px;
                padding: 0.75rem 1.0rem;
                margin-bottom: 0.75rem;
                font-size: 0.93rem;
                color: #137333;
            }
            .helper-note {
                background-color: #F8FAFC;
                border: 1px solid #CBD5E1;
                border-left: 4px solid #334155;
                padding: 0.7rem 0.95rem;
                border-radius: 6px;
                font-size: 0.85rem;
                color: #334155;
                margin-bottom: 1.0rem;
                line-height: 1.55;
                text-align: justify;
            }
            /* Citation Card */
            .cite-header {
                margin-top: 2.0rem;
                background-color: #1B365D;
                color: #FFFFFF;
                padding: 0.55rem 1.05rem;
                border-radius: 8px 8px 0 0;
                border-bottom: 2px solid #B45309;
                font-size: 0.96rem;
                font-weight: 700;
            }
            /* Compact Acknowledgements & Author Contact Card */
            .ack-box {
                margin-top: 0.85rem;
                background-color: #F8FAFC;
                border: 1px solid #CBD5E1;
                border-left: 4px solid #8B2635;
                border-radius: 8px;
                padding: 0.58rem 0.95rem;
            }
            .ack-box h4 {
                margin: 0 0 0.14rem 0;
                color: #1B365D;
                font-size: 0.84rem;
                font-weight: 700;
                line-height: 1.2;
                letter-spacing: 0.01em;
            }
            .ack-box p {
                margin: 0;
                color: #334155;
                font-size: 0.85rem;
                line-height: 1.48;
                text-align: justify;
            }
            .ack-contact {
                margin-top: 0.5rem;
                padding-top: 0.42rem;
                border-top: 1px dashed #CBD5E1;
                font-size: 0.83rem;
                color: #1E293B;
                display: flex;
                flex-wrap: wrap;
                gap: 0.45rem 1.05rem;
                align-items: center;
            }
            .ack-links {
                display: inline-flex;
                flex-wrap: wrap;
                align-items: center;
                gap: 0.4rem 0.95rem;
            }
            .ack-contact a {
                color: #1B365D;
                font-weight: 600;
                text-decoration: none;
                display: inline-flex;
                align-items: center;
            }
            .ack-contact a:hover {
                text-decoration: underline;
            }
            .footer-bar {
                margin-top: 1.2rem;
                padding-top: 0.8rem;
                border-top: 1px solid #CBD5E1;
                text-align: center;
                color: #475569;
                font-size: 0.82rem;
                line-height: 1.5;
            }
            [data-testid="stDataFrame"] {
                width: 100% !important;
                max-width: 100% !important;
            }
            /* Mobile & small-screen responsive layout (Android / <= 768px — Desktop untouched) */
            @media (max-width: 768px) {
                .block-container {
                    padding-top: 2.9rem !important;
                    padding-bottom: 4.5rem !important;
                    padding-left: 0.65rem !important;
                    padding-right: 0.65rem !important;
                }
                /* Compact Android header: Symmetric 3-col grid (Logo left, optically dead-center single-line Dept + Title, matching right spacer), centered Credits below */
                .official-header {
                    display: grid !important;
                    grid-template-columns: clamp(42px, 11.5vw, 54px) 1fr clamp(42px, 11.5vw, 54px) !important;
                    grid-template-rows: auto auto auto !important;
                    column-gap: 0.25rem !important;
                    row-gap: 0.12rem !important;
                    align-items: center !important;
                    text-align: center !important;
                    padding: 0.65rem 0.6rem !important;
                    margin-bottom: 0.55rem !important;
                    border-radius: 10px !important;
                }
                .header-logo-wrap {
                    grid-column: 1 !important;
                    grid-row: 1 / span 2 !important;
                    justify-self: start !important;
                    align-self: center !important;
                    margin: 0 !important;
                }
                .ku-header-logo {
                    width: clamp(42px, 11.5vw, 54px) !important;
                    height: clamp(42px, 11.5vw, 54px) !important;
                    margin: 0 !important;
                }
                .header-inst {
                    grid-column: 2 !important;
                    grid-row: 1 !important;
                    justify-self: center !important;
                    text-align: center !important;
                    white-space: nowrap !important;
                    font-size: clamp(0.40rem, 1.95vw, 0.72rem) !important;
                    line-height: 1.25 !important;
                    letter-spacing: 0.01em !important;
                    margin-bottom: 0 !important;
                }
                .header-title {
                    grid-column: 2 !important;
                    grid-row: 2 !important;
                    justify-self: center !important;
                    font-size: clamp(0.95rem, 4.5vw, 1.38rem) !important;
                    line-height: 1.15 !important;
                    margin: 0.08rem 0 0 0 !important;
                    padding: 0 !important;
                    text-align: center !important;
                    white-space: nowrap !important;
                }
                .header-credits {
                    grid-column: 1 / -1 !important;
                    grid-row: 3 !important;
                    display: flex !important;
                    flex-direction: row !important;
                    flex-wrap: nowrap !important;
                    justify-content: center !important;
                    align-items: center !important;
                    gap: 0.28rem !important;
                    text-align: center !important;
                    white-space: nowrap !important;
                    font-size: clamp(0.50rem, 2.4vw, 0.68rem) !important;
                    letter-spacing: -0.015em !important;
                    line-height: 1.25 !important;
                    margin-top: 0.28rem !important;
                    padding-top: 0.28rem !important;
                    border-top: 1px solid rgba(255, 255, 255, 0.18) !important;
                }
                .credit-sep {
                    display: inline !important;
                    opacity: 0.65;
                }
                /* Keep Regression Equation + R² side-by-side cleanly on Android */
                .eq-card {
                    padding: 0.7rem 0.85rem !important;
                    gap: 0.65rem !important;
                }
                .eq-right {
                    padding-left: 0.7rem !important;
                }
                /* Compact intro card */
                .intro-card {
                    padding: 0.56rem 0.76rem !important;
                    margin-bottom: 0.6rem !important;
                }
                .intro-card p {
                    font-size: 0.79rem !important;
                    line-height: 1.42 !important;
                }
                /* Single-line mobile navigation tabs (zero wrapping, zero clipping) */
                div[data-baseweb="tab-list"],
                [data-testid="stTabs"] [role="tablist"] {
                    display: flex !important;
                    flex-direction: row !important;
                    flex-wrap: nowrap !important;
                    justify-content: space-between !important;
                    align-items: center !important;
                    gap: 4px !important;
                    border-bottom: 1px solid #CBD5E1 !important;
                    padding-bottom: 4px !important;
                    margin-bottom: 0.7rem !important;
                    overflow: visible !important;
                }
                button[data-baseweb="tab"],
                [data-testid="stTabs"] [role="tab"] {
                    flex: 1 1 auto !important;
                    width: auto !important;
                    min-width: 0 !important;
                    padding: 6px 3px !important;
                    border-radius: 7px !important;
                    white-space: nowrap !important;
                    text-align: center !important;
                    justify-content: center !important;
                    line-height: 1.2 !important;
                }
                button[data-baseweb="tab"] p,
                [data-testid="stTabs"] [role="tab"] p {
                    font-size: 0.65rem !important;
                    letter-spacing: -0.015em !important;
                    line-height: 1.2 !important;
                    white-space: nowrap !important;
                    text-align: center !important;
                }
                /* Force all horizontal column blocks to stack cleanly at 100% width on mobile */
                [data-testid="stHorizontalBlock"] {
                    flex-direction: column !important;
                    gap: 0.75rem !important;
                }
                [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
                [data-testid="stHorizontalBlock"] > [data-testid="column"] {
                    width: 100% !important;
                    flex: 1 1 100% !important;
                    min-width: 100% !important;
                }
                /* Prevent metric values and labels from truncating with ellipsis */
                [data-testid="stMetric"] {
                    padding: 0.6rem 0.85rem !important;
                }
                [data-testid="stMetricLabel"],
                [data-testid="stMetricValue"] {
                    white-space: normal !important;
                    overflow: visible !important;
                    text-overflow: unset !important;
                }
                [data-testid="stCheckbox"] label p {
                    font-size: 0.88rem !important;
                    white-space: normal !important;
                }
                /* Compact equation card & full-width wrapping buttons */
                .eq-card {
                    padding: 0.72rem 0.9rem !important;
                    margin-bottom: 0.65rem !important;
                }
                .eq-card .eq-formula {
                    font-size: 1.05rem !important;
                    overflow-wrap: break-word;
                }
                .status-badge {
                    font-size: 0.76rem !important;
                    padding: 0.24rem 0.65rem !important;
                }
                [data-testid="stDownloadButton"] button,
                [data-testid="stButton"] button {
                    width: 100% !important;
                    white-space: normal !important;
                    word-break: break-word !important;
                    height: auto !important;
                    padding: 0.6rem 0.9rem !important;
                    font-size: 0.90rem !important;
                }
                /* Wrap APA 7th citation cleanly with no horizontal clipping */
                [data-testid="stCode"] pre,
                [data-testid="stCode"] code {
                    white-space: pre-wrap !important;
                    word-break: break-word !important;
                    font-size: 0.75rem !important;
                    line-height: 1.45 !important;
                }
                .ack-box {
                    padding: 0.62rem 0.78rem !important;
                    margin-top: 0.75rem !important;
                }
                .ack-box h4 {
                    font-size: 0.90rem !important;
                    margin-bottom: 0.22rem !important;
                }
                .ack-box p {
                    font-size: 0.78rem !important;
                    line-height: 1.42 !important;
                }
                .ack-contact {
                    flex-direction: column !important;
                    align-items: flex-start !important;
                    gap: 0.28rem !important;
                    margin-top: 0.42rem !important;
                    padding-top: 0.36rem !important;
                    font-size: 0.77rem !important;
                }
                .ack-links {
                    display: flex !important;
                    flex-wrap: nowrap !important;
                    align-items: center !important;
                    justify-content: space-between !important;
                    width: 100% !important;
                    gap: 0.5rem !important;
                }
                .footer-bar {
                    font-size: 0.74rem !important;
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
    return f"y = {slope:.4f}x {sign} {abs(intercept):.4f}"


def compute_linear_regression(
    x_vals: np.ndarray,
    y_vals: np.ndarray,
    outlier_z_threshold: float = 2.0,
    rel_dev_threshold_pct: float = 5.0,
) -> Optional[Dict[str, Any]]:
    if len(x_vals) < 2 or len(y_vals) < 2 or len(x_vals) != len(y_vals):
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


def extract_xy_from_grid_rows(rows: List[List[str]]) -> Tuple[np.ndarray, np.ndarray]:
    xs: List[float] = []
    ys: List[float] = []
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) < 2:
            continue
        c_raw = str(row[0]).strip() if row[0] is not None else ""
        a_raw = str(row[1]).strip() if row[1] is not None else ""
        if not c_raw or not a_raw:
            continue
        try:
            x_num = round(float(c_raw), 2)
            y_num = float(a_raw)
        except ValueError:
            continue
        if np.isfinite(x_num) and np.isfinite(y_num):
            xs.append(x_num)
            ys.append(y_num)
    if not xs:
        return np.array([]), np.array([])
    return np.array(xs, dtype=float), np.array(ys, dtype=float)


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
    valid_idx = 0
    for _, row in unknown_df.iterrows():
        abs_val = pd.to_numeric(row.get("Absorbance (AU)"), errors="coerce")
        if pd.isna(abs_val):
            continue
        valid_idx += 1
        raw_id = row.get("Sample ID", None)
        sample_id = str(raw_id).strip() if (raw_id is not None and not pd.isna(raw_id)) else ""
        if not sample_id:
            sample_id = f"Sample-{valid_idx}"

        df_factor = pd.to_numeric(row.get("Dilution Factor"), errors="coerce")
        df_factor = 1.0 if (pd.isna(df_factor) or df_factor <= 0) else float(df_factor)
        abs_val = float(abs_val)

        diluted_conc = (abs_val - intercept) / slope if abs(slope) > 1e-12 else np.nan
        final_conc = diluted_conc * df_factor if not np.isnan(diluted_conc) else np.nan

        if reg.get("is_custom", False):
            range_status = "Custom Eq."
        elif abs_val < y_min:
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
            x_vals[flags], y_vals[flags], facecolors="#FFFFFF", edgecolors="#8B2635",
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
            x_vals[flags], res[flags], facecolors="#FFFFFF", edgecolors="#8B2635",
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
# Clean Academic PDF Report Generator (15 mm Margins, Zero Overlap, Bhimtal)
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
    """Academic A4 PDF with consistent 15 mm margins (180 mm content width) and clean footer."""

    CONTENT_W = 180.0

    def __init__(self) -> None:
        super().__init__(orientation="P", unit="mm", format="A4")
        self.set_margins(15, 15, 15)
        self.set_auto_page_break(auto=True, margin=22)

    def footer(self) -> None:
        self.set_y(-18)
        self.set_draw_color(203, 213, 225)
        self.line(15, self.get_y(), 195, self.get_y())
        self.ln(1.8)
        self.set_font("Helvetica", "I", 7.0)
        self.set_text_color(71, 85, 105)
        self.cell(145, 4.5, pdf_safe(COPYRIGHT_LINE_1), align="L")
        self.set_font("Helvetica", "B", 7.2)
        self.cell(35, 4.5, f"Page {self.page_no()} of {{nb}}", align="R")


def _draw_pdf_section_heading(pdf: KUDOPSReportPDF, title: str) -> None:
    pdf.set_fill_color(241, 245, 249)
    pdf.set_draw_color(27, 54, 93)
    pdf.set_text_color(27, 54, 93)
    pdf.set_font("Helvetica", "B", 9.8)
    pdf.cell(pdf.CONTENT_W, 7.0, pdf_safe(f"  {title}"), border="L", ln=True, fill=True)
    pdf.ln(2.0)


def _draw_pdf_header(
    pdf: KUDOPSReportPDF,
    report_title: str,
) -> None:
    """1. Institutional Header Banner matching the Web Header (Centered Text, Left Logo, Right QR)."""
    logo_path = get_local_logo_path()
    header_qr_bytes = generate_qr_png_bytes(APP_URL, box_size=6, border=2)
    top_y = 15.0
    banner_h = 31.5
    pdf.set_fill_color(27, 54, 93)
    pdf.rect(15, top_y, pdf.CONTENT_W, banner_h, style="F")
    # Muted burgundy bottom accent rule matching web .official-header
    pdf.set_fill_color(139, 38, 53)
    pdf.rect(15, top_y + banner_h, pdf.CONTENT_W, 1.4, style="F")

    has_logo = False
    if logo_path is not None:
        try:
            pdf.image(str(logo_path), x=18.0, y=top_y + 4.7, w=22.0, h=22.0)
            has_logo = True
        except Exception:
            has_logo = False

    has_qr = False
    if header_qr_bytes is not None:
        qr_x = 171.5
        qr_y = top_y + 3.2
        pdf.set_fill_color(255, 255, 255)
        pdf.rect(qr_x - 0.6, qr_y - 0.6, 21.2, 21.2, style="F")
        pdf.image(io.BytesIO(header_qr_bytes), x=qr_x, y=qr_y, w=20.0, h=20.0)
        pdf.set_xy(qr_x - 1.0, qr_y + 21.1)
        pdf.set_font("Helvetica", "", 5.8)
        pdf.set_text_color(226, 232, 240)
        pdf.cell(22.0, 3.2, "Scan Web App", align="C")
        has_qr = True

    # Symmetric side clearance so centered text sits optically dead-center like the web header
    side_pad = 27.0 if (has_logo or has_qr) else 6.0
    text_x = 15.0 + side_pad
    text_w = pdf.CONTENT_W - 2.0 * side_pad

    pdf.set_xy(text_x, top_y + 3.0)
    pdf.set_text_color(253, 230, 138)
    pdf.set_font("Helvetica", "B", 7.6)
    pdf.cell(text_w, 4.4, pdf_safe(DEPARTMENT_NAME.upper()), align="C", ln=True)

    pdf.set_x(text_x)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 13.5)
    pdf.cell(text_w, 6.8, pdf_safe("UV-Vis Calibrator Tool"), align="C", ln=True)

    pdf.set_x(text_x)
    pdf.set_font("Helvetica", "B", 7.4)
    pdf.set_text_color(226, 232, 240)
    pdf.cell(
        text_w,
        4.6,
        pdf_safe(f"Developed by: {DEVELOPER_NAME}  |  Guide: {GUIDE_NAME}"),
        align="C",
        ln=True,
    )

    pdf.set_x(text_x)
    pdf.set_font("Helvetica", "", 6.7)
    pdf.set_text_color(203, 213, 225)
    pdf.cell(
        text_w,
        4.2,
        pdf_safe(f"{report_title}  |  {datetime.now().strftime('%Y-%m-%d %H:%M')}  |  {APP_URL}"),
        align="C",
        ln=True,
        link=APP_URL,
    )

    pdf.set_y(top_y + banner_h + 4.8)


def _draw_pdf_intro_box(pdf: KUDOPSReportPDF) -> None:
    """Intro Card matching the Web .intro-card (Soft Slate Box + Oxford Navy Left Accent Bar)."""
    box_y = pdf.get_y()
    box_h = 15.5
    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(203, 213, 225)
    pdf.rect(15.0, box_y, pdf.CONTENT_W, box_h, style="DF")
    # Oxford Navy left accent bar matching web .intro-card
    pdf.set_fill_color(27, 54, 93)
    pdf.rect(15.0, box_y, 1.5, box_h, style="F")

    pdf.set_xy(19.0, box_y + 2.4)
    pdf.set_font("Helvetica", "", 8.1)
    pdf.set_text_color(51, 65, 85)
    pdf.multi_cell(pdf.CONTENT_W - 6.5, 4.4, pdf_safe(APP_INTRO_TEXT))
    pdf.set_y(box_y + box_h + 4.0)


def _draw_pdf_table(
    pdf: KUDOPSReportPDF,
    headers: List[str],
    rows: List[List[str]],
    col_widths: List[float],
    aligns: Optional[List[str]] = None,
    highlight_col_idx: Optional[int] = None,
) -> None:
    if aligns is None:
        aligns = ["C"] * len(headers)

    # Header row
    pdf.set_fill_color(27, 54, 93)
    pdf.set_draw_color(203, 213, 225)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 8.0)
    for h, w, a in zip(headers, col_widths, aligns):
        pdf.cell(w, 7.2, pdf_safe(h)[:28], border=1, align=a, fill=True)
    pdf.ln()

    # Alternating light-slate data rows
    for r_idx, row in enumerate(rows):
        if pdf.get_y() > 266:
            pdf.add_page()
            pdf.set_fill_color(27, 54, 93)
            pdf.set_text_color(255, 255, 255)
            pdf.set_font("Helvetica", "B", 8.0)
            for h, w, a in zip(headers, col_widths, aligns):
                pdf.cell(w, 7.2, pdf_safe(h)[:28], border=1, align=a, fill=True)
            pdf.ln()

        is_alt = r_idx % 2 == 1
        for c_idx, (val, w, a) in enumerate(zip(row, col_widths, aligns)):
            if highlight_col_idx is not None and c_idx == highlight_col_idx:
                pdf.set_fill_color(230, 244, 234)
                pdf.set_text_color(19, 115, 51)
                pdf.set_font("Helvetica", "B", 8.0)
                fill = True
            else:
                if is_alt:
                    pdf.set_fill_color(248, 250, 252)
                else:
                    pdf.set_fill_color(255, 255, 255)
                pdf.set_text_color(30, 41, 59)
                pdf.set_font("Helvetica", "", 8.0)
                fill = True
            pdf.cell(w, 6.4, pdf_safe(val)[:28], border=1, align=a, fill=fill)
        pdf.ln()


def _draw_pdf_summary_box(
    pdf: KUDOPSReportPDF,
    calib_name: str,
    wavelength_nm: float,
    reg: Dict[str, Any],
    extra_rows: Optional[List[List[str]]] = None,
) -> None:
    """2. Summary Box with Assay Type, Analyte Name, Wavelength, Equation, Slope, Intercept, R²."""
    _draw_pdf_section_heading(pdf, "Assay & Regression Summary")
    analyte = calib_name.strip() or "Not Specified"
    if reg.get("is_custom", False):
        rows = [
            ["Assay Type", "UV-Vis Spectrophotometry", "Analyte Name", analyte],
            ["Wavelength (lambda max)", f"{wavelength_nm:.1f} nm", "Equation Source", "Custom (y = mx + c)"],
            ["Custom Equation", reg["equation"], "Slope / Intercept", f"m={reg['slope']:.5f}, c={reg['intercept']:.5f}"],
        ]
    else:
        r2 = reg["r_squared"]
        status = "PASS (R² >= 0.995)" if r2 >= R2_EXCELLENT_THRESHOLD else ("MODERATE" if r2 >= R2_ACCEPTABLE_THRESHOLD else "LOW (R² < 0.980)")
        rows = [
            ["Assay Type", "UV-Vis Spectrophotometry", "Analyte Name", analyte],
            ["Wavelength (lambda max)", f"{wavelength_nm:.1f} nm", "Standards (n)", str(reg["n"])],
            ["Regression Equation", reg["equation"], "R² Value", f"{r2:.5f} ({status})"],
        ]
    if extra_rows:
        rows.extend(extra_rows)
    _draw_pdf_table(
        pdf,
        headers=["Parameter", "Value", "Parameter", "Value"],
        rows=rows,
        col_widths=[38.0, 52.0, 36.0, 54.0],
        aligns=["L", "L", "L", "L"],
    )
    pdf.ln(4.0)


def _draw_pdf_citation_and_ack(pdf: KUDOPSReportPDF) -> None:
    """5. How to Cite (APA 7th) & 6. Acknowledgements styled identically to the Web Cards."""
    if pdf.get_y() > 210:
        pdf.add_page()
    pdf.ln(2.0)

    # 5. How to Cite (APA 7th Edition) — Navy header bar + Gold accent + Soft Slate box (matches web .cite-header)
    cite_y = pdf.get_y()
    pdf.set_fill_color(27, 54, 93)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 8.8)
    pdf.cell(pdf.CONTENT_W, 6.6, "  How to Cite This Tool (APA 7th Edition)", ln=True, fill=True)
    # Gold accent rule
    pdf.set_fill_color(180, 83, 9)
    pdf.rect(15.0, cite_y + 6.6, pdf.CONTENT_W, 0.8, style="F")
    pdf.set_y(cite_y + 7.4)

    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(203, 213, 225)
    pdf.set_font("Helvetica", "", 7.9)
    pdf.set_text_color(30, 41, 59)
    pdf.multi_cell(pdf.CONTENT_W, 4.4, pdf_safe(APA_CITATION), border=1, fill=True)
    pdf.ln(4.0)

    # 6. Acknowledgements Card — Soft Slate box + Burgundy left accent bar + Compact single-row Author Contact
    if pdf.get_y() > 236:
        pdf.add_page()

    box_y = pdf.get_y()
    box_h = 22.5
    text_w = pdf.CONTENT_W - 6.5

    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(203, 213, 225)
    pdf.rect(15.0, box_y, pdf.CONTENT_W, box_h, style="DF")
    # Muted burgundy left accent bar matching web .ack-box
    pdf.set_fill_color(139, 38, 53)
    pdf.rect(15.0, box_y, 1.5, box_h, style="F")

    pdf.set_xy(19.0, box_y + 1.5)
    pdf.set_font("Helvetica", "B", 8.1)
    pdf.set_text_color(27, 54, 93)
    pdf.cell(text_w, 3.6, "Acknowledgements", ln=True)

    pdf.set_x(19.0)
    pdf.set_font("Helvetica", "", 7.8)
    pdf.set_text_color(51, 65, 85)
    pdf.multi_cell(text_w, 3.9, pdf_safe(ACK_PDF_TEXT))

    # Subtle separator line above compact Author Contact row
    sep_y = box_y + 15.6
    pdf.set_draw_color(203, 213, 225)
    pdf.line(19.0, sep_y, 192.0, sep_y)

    pdf.set_xy(19.0, sep_y + 1.2)
    pdf.set_font("Helvetica", "B", 7.8)
    pdf.set_text_color(30, 41, 59)
    pdf.cell(48, 4.4, pdf_safe(f"Author Contact: {DEVELOPER_NAME}"))
    pdf.set_text_color(27, 54, 93)
    pdf.cell(11, 4.4, "Email: ")
    pdf.set_font("Helvetica", "U", 7.8)
    pdf.cell(44, 4.4, pdf_safe(AUTHOR_EMAIL), link=f"mailto:{AUTHOR_EMAIL}")
    pdf.set_font("Helvetica", "B", 7.8)
    pdf.cell(15, 4.4, "LinkedIn: ")
    pdf.set_font("Helvetica", "U", 7.8)
    pdf.cell(54, 4.4, pdf_safe(AUTHOR_LINKEDIN), link=AUTHOR_LINKEDIN)

    pdf.set_y(box_y + box_h + 2.0)


def generate_calibration_pdf(
    calib_name: str,
    conc_unit: str,
    wavelength_nm: float,
    reg: Dict[str, Any],
    x_vals: np.ndarray,
    y_vals: np.ndarray,
    plot_png_bytes: bytes,
    unknown_results_df: Optional[pd.DataFrame] = None,
) -> bytes:
    """Calibration Curve PDF Report following the exact 6-section academic layout."""
    pdf = KUDOPSReportPDF()
    pdf.alias_nb_pages()
    pdf.add_page()

    # 1. Institutional Header
    _draw_pdf_header(pdf, "Calibration Curve Report")
    _draw_pdf_intro_box(pdf)

    # 2. Summary Box
    _draw_pdf_summary_box(pdf, calib_name, wavelength_nm, reg)

    # 3. High-Resolution Calibration Curve Graph FIRST (centered w=165, safe page-break check)
    if pdf.get_y() > 155:
        pdf.add_page()
    _draw_pdf_section_heading(pdf, "GraphPad Prism Style Graph")
    pdf.image(io.BytesIO(plot_png_bytes), x=22.5, w=165)
    pdf.ln(4.0)

    # 4. Calibration Standards Table (& Unknown Sample Results Table if entered)
    _draw_pdf_section_heading(pdf, f"Calibration Standards ({conc_unit} vs. Absorbance)")
    std_rows = [[f"{float(xv):.2f}", f"{float(yv):.4f}"] for xv, yv in zip(x_vals, y_vals)]
    _draw_pdf_table(
        pdf,
        headers=[f"Concentration ({conc_unit})", "Absorbance (AU)"],
        rows=std_rows,
        col_widths=[90.0, 90.0],
    )
    pdf.ln(4.0)

    if unknown_results_df is not None and not unknown_results_df.empty:
        _draw_pdf_section_heading(pdf, "Unknown Sample Results")
        headers = list(unknown_results_df.columns)
        col_w = [pdf.CONTENT_W / len(headers)] * len(headers)
        final_col_idx = next((i for i, h in enumerate(headers) if "Final Conc" in h), None)
        unk_rows = []
        for row in unknown_results_df.to_numpy():
            fmt_row = []
            for idx_c, v in enumerate(row):
                if pd.isna(v):
                    fmt_row.append("-")
                elif isinstance(v, (float, np.floating)):
                    fmt_row.append(f"{v:.4f}" if idx_c == 1 else f"{v:.2f}")
                else:
                    fmt_row.append(str(v))
            unk_rows.append(fmt_row)
        _draw_pdf_table(pdf, headers=headers, rows=unk_rows, col_widths=col_w, highlight_col_idx=final_col_idx)
        pdf.ln(4.0)

    # 5. Citation & 6. Acknowledgements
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
    """Linearity & Predictor PDF Report with 15 mm margins and safe chart pagination."""
    pdf = KUDOPSReportPDF()
    pdf.alias_nb_pages()
    pdf.add_page()

    _draw_pdf_header(pdf, "Linearity & Predictor Report")
    _draw_pdf_intro_box(pdf)
    _draw_pdf_summary_box(
        pdf,
        calib_name,
        wavelength_nm,
        reg,
        extra_rows=[
            ["Std. Residual Cutoff", f"{z_thresh:.1f} sigma", "Relative Dev. Cutoff", f"{pct_thresh:.1f}%"],
            ["Target Concentration", f"{target_x:.2f} {conc_unit}", "Predicted Absorbance", f"{pred_y:.4f} AU"],
        ],
    )

    if pdf.get_y() > 155:
        pdf.add_page()
    _draw_pdf_section_heading(pdf, "Residual Plot")
    pdf.image(io.BytesIO(res_png_bytes), x=22.5, w=165)
    pdf.ln(4.0)

    _draw_pdf_section_heading(pdf, "Point-by-Point Linearity & Residual Table")
    headers = list(diag_df.columns)
    col_w = [pdf.CONTENT_W / len(headers)] * len(headers)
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
    pdf.ln(4.0)

    _draw_pdf_citation_and_ack(pdf)

    out = pdf.output()
    return bytes(out) if isinstance(out, (bytes, bytearray)) else out.encode("latin-1")


def generate_unknowns_pdf(
    calib_name: str,
    conc_unit: str,
    wavelength_nm: float,
    reg: Dict[str, Any],
    x_vals: np.ndarray,
    y_vals: np.ndarray,
    unknown_results_df: pd.DataFrame,
    plot_png_bytes: Optional[bytes] = None,
) -> bytes:
    """Unknown Sample Concentration PDF Report with 15 mm margins and complete structure."""
    pdf = KUDOPSReportPDF()
    pdf.alias_nb_pages()
    pdf.add_page()

    _draw_pdf_header(pdf, "Unknown Sample Concentration Report")
    _draw_pdf_intro_box(pdf)
    _draw_pdf_summary_box(pdf, calib_name, wavelength_nm, reg)

    if plot_png_bytes is not None:
        if pdf.get_y() > 155:
            pdf.add_page()
        _draw_pdf_section_heading(pdf, "GraphPad Prism Style Graph")
        pdf.image(io.BytesIO(plot_png_bytes), x=22.5, w=165)
        pdf.ln(4.0)

    _draw_pdf_section_heading(pdf, "Unknown Sample Results")
    if not unknown_results_df.empty:
        headers = list(unknown_results_df.columns)
        col_w = [pdf.CONTENT_W / len(headers)] * len(headers)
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
                    col_widths=[70.0, 55.0, 55.0],
                )
    else:
        pdf.set_font("Helvetica", "I", 8.5)
        pdf.set_text_color(71, 85, 105)
        pdf.cell(0, 6, "No unknown sample readings were entered.", ln=True)
    pdf.ln(4.0)

    _draw_pdf_citation_and_ack(pdf)

    out = pdf.output()
    return bytes(out) if isinstance(out, (bytes, bytearray)) else out.encode("latin-1")


# ---------------------------------------------------------------------------
# Session State Initialization
# ---------------------------------------------------------------------------
def init_session_state() -> None:
    if "cal_reset_ver" not in st.session_state:
        st.session_state["cal_reset_ver"] = 0
    if "unk_reset_ver" not in st.session_state:
        st.session_state["unk_reset_ver"] = 0
    if "z_thresh" not in st.session_state:
        st.session_state["z_thresh"] = 2.0
    if "pct_thresh" not in st.session_state:
        st.session_state["pct_thresh"] = 5.0
    if "shared_cal_state" not in st.session_state:
        st.session_state["shared_cal_state"] = {
            "x_vals": np.array([]),
            "y_vals": np.array([]),
            "conc_unit": "µg/mL",
            "wavelength_nm": 272.0,
            "show_ci_band": True,
            "show_deviations": True,
            "plot_png_bytes": None,
        }
    if "latest_unk_results" not in st.session_state:
        st.session_state["latest_unk_results"] = pd.DataFrame()


@st_cache_data(show_spinner=False, max_entries=32)
def _cached_calib_png_and_pdf(
    x_tuple: Tuple[float, ...],
    y_tuple: Tuple[float, ...],
    calib_name: str,
    conc_unit: str,
    wavelength_nm: float,
    show_ci_band: bool,
    show_deviations: bool,
    z_thresh: float,
    pct_thresh: float,
    unk_csv_key: str,
) -> Tuple[bytes, bytes]:
    x_arr = np.array(x_tuple, dtype=float)
    y_arr = np.array(y_tuple, dtype=float)
    reg_local = compute_linear_regression(
        x_arr,
        y_arr,
        outlier_z_threshold=z_thresh,
        rel_dev_threshold_pct=pct_thresh,
    )
    conc_col = f"Concentration ({conc_unit})"
    fig = build_prism_calibration_figure(
        x_vals=x_arr,
        y_vals=y_arr,
        reg=reg_local,
        calib_name=calib_name,
        x_label=conc_col,
        wavelength_nm=wavelength_nm,
        show_ci_band=show_ci_band,
        show_deviations=show_deviations,
    )
    png_bytes = figure_to_png_bytes(fig, dpi=300)
    plt.close(fig)
    unk_df = pd.read_csv(io.StringIO(unk_csv_key)) if unk_csv_key else None
    pdf_bytes = generate_calibration_pdf(
        calib_name=calib_name,
        conc_unit=conc_unit,
        wavelength_nm=wavelength_nm,
        reg=reg_local,
        x_vals=x_arr,
        y_vals=y_arr,
        plot_png_bytes=png_bytes,
        unknown_results_df=unk_df,
    )
    return png_bytes, pdf_bytes


# ---------------------------------------------------------------------------
# Live Excel-Like Spreadsheet Sections (Zero-Blink Custom HTML/JS Grid)
# ---------------------------------------------------------------------------
def render_calibration_section(calib_name: str, safe_stem: str) -> None:
    left_col, right_col = st.columns([0.95, 1.25], gap="large")

    with left_col:
        st.markdown('<div class="sec-heading">Calibration Standards</div>', unsafe_allow_html=True)
        cal_ver = int(st.session_state["cal_reset_ver"])

        ctrl1, ctrl2, ctrl3 = st.columns([1.0, 1.0, 1.05], gap="small", vertical_alignment="bottom")
        with ctrl1:
            conc_unit = st.selectbox(
                "Conc. Unit",
                options=CONCENTRATION_UNITS,
                index=0,
                key="conc_unit_select",
            )
        with ctrl2:
            wavelength_nm = st.number_input(
                "λmax (nm)",
                min_value=190.0,
                max_value=1100.0,
                value=272.0,
                step=1.0,
                format="%.1f",
                key="wavelength_nm_input",
            )
        with ctrl3:
            if st.button("Clear Table", use_container_width=True, key="btn_clear_calib"):
                st.session_state["cal_reset_ver"] = cal_ver + 1
                st.session_state["shared_cal_state"]["x_vals"] = np.array([])
                st.session_state["shared_cal_state"]["y_vals"] = np.array([])
                st.session_state["shared_cal_state"]["plot_png_bytes"] = None
                st.rerun()

        conc_col_name = f"Concentration ({conc_unit})"
        init_cal_rows: List[List[str]] = [["", ""] for _ in range(GRID_ROWS)]

        cal_grid_rows = render_excel_grid(
            columns=[conc_col_name, "Absorbance (AU)"],
            col_types=["number", "number"],
            col_widths=["50%", "50%"],
            col_placeholders=["", ""],
            initial_rows=init_cal_rows,
            min_rows=GRID_ROWS,
            key=f"cal_excel_grid_{cal_ver}",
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

    x_vals, y_vals = extract_xy_from_grid_rows(cal_grid_rows)
    reg = compute_linear_regression(
        x_vals,
        y_vals,
        outlier_z_threshold=float(st.session_state["z_thresh"]),
        rel_dev_threshold_pct=float(st.session_state["pct_thresh"]),
    )

    plot_png_bytes: Optional[bytes] = None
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
                    <div class="eq-left">
                        <div class="eq-title">Regression Equation</div>
                        <div class="eq-formula">{reg["equation"]}</div>
                        <div style="margin-top: 0.45rem;">{badge_html}</div>
                    </div>
                    <div class="eq-right">
                        <div class="eq-title">R² Value</div>
                        <div class="eq-r2-val">{r2:.5f}</div>
                    </div>
                </div>
                <div class="sec-heading" style="margin-top: 0.1rem; margin-bottom: 0.45rem;">GraphPad Prism Style Graph</div>
                """,
                unsafe_allow_html=True,
            )

            latest_unk = st.session_state.get("latest_unk_results")
            unk_csv_key = latest_unk.to_csv(index=False) if (latest_unk is not None and not latest_unk.empty) else ""
            plot_png_bytes, calib_pdf_bytes = _cached_calib_png_and_pdf(
                x_tuple=tuple(float(v) for v in x_vals),
                y_tuple=tuple(float(v) for v in y_vals),
                calib_name=calib_name,
                conc_unit=conc_unit,
                wavelength_nm=float(wavelength_nm),
                show_ci_band=bool(show_ci_band),
                show_deviations=bool(show_deviations),
                z_thresh=float(st.session_state["z_thresh"]),
                pct_thresh=float(st.session_state["pct_thresh"]),
                unk_csv_key=unk_csv_key,
            )
            st.image(plot_png_bytes, use_container_width=True)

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
            st.info(
                "Enter at least 2 Concentration and Absorbance pairs in the table to generate the calibration curve automatically."
            )

    st.session_state["shared_cal_state"] = {
        "x_vals": x_vals,
        "y_vals": y_vals,
        "conc_unit": conc_unit,
        "wavelength_nm": wavelength_nm,
        "show_ci_band": show_ci_band,
        "show_deviations": show_deviations,
        "plot_png_bytes": plot_png_bytes,
    }


def render_unknowns_section(calib_name: str, safe_stem: str) -> None:
    cal_state = st.session_state["shared_cal_state"]
    x_vals = cal_state["x_vals"]
    y_vals = cal_state["y_vals"]
    conc_unit = cal_state["conc_unit"]
    wavelength_nm = cal_state["wavelength_nm"]
    plot_png_bytes = cal_state["plot_png_bytes"]

    use_custom_eq = st.toggle(
        "Use Custom Equation (y = mx + c)",
        value=False,
        help="Turn ON to enter your own Slope (m) and Y-Intercept (c). Turn OFF to use the Calibration Curve from Section 1.",
        key="toggle_custom_eq_unknowns",
    )

    if use_custom_eq:
        default_unit_idx = CONCENTRATION_UNITS.index(conc_unit) if conc_unit in CONCENTRATION_UNITS else 0
        c1, c2, c3 = st.columns(3)
        with c1:
            custom_slope = st.number_input(
                "Slope (m)",
                value=0.05000,
                step=0.001,
                format="%.5f",
                key="custom_slope_input",
            )
        with c2:
            custom_intercept = st.number_input(
                "Y-Intercept (c)",
                value=0.00000,
                step=0.001,
                format="%.5f",
                key="custom_intercept_input",
            )
        with c3:
            conc_unit = st.selectbox(
                "Conc. Unit",
                options=CONCENTRATION_UNITS,
                index=default_unit_idx,
                key="custom_conc_unit_select",
            )

        if abs(float(custom_slope)) <= 1e-12:
            st.warning("Slope (m) cannot be zero. Enter a non-zero slope to calculate unknown concentrations.")
            return

        reg = {
            "slope": float(custom_slope),
            "intercept": float(custom_intercept),
            "r_squared": np.nan,
            "equation": format_equation(float(custom_slope), float(custom_intercept)),
            "n": 0,
            "y_min": -np.inf,
            "y_max": np.inf,
            "is_custom": True,
        }
        plot_png_bytes = None

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Custom Equation", reg["equation"])
        k2.metric("Slope (m)", f"{reg['slope']:.5f}")
        k3.metric("Y-Intercept (c)", f"{reg['intercept']:.5f}")
        k4.metric("Source", "Custom y = mx + c")
    else:
        reg = compute_linear_regression(
            x_vals,
            y_vals,
            outlier_z_threshold=float(st.session_state["z_thresh"]),
            rel_dev_threshold_pct=float(st.session_state["pct_thresh"]),
        )

        if reg is None:
            st.warning(
                "Enter at least 2 valid standard points in **Calibration Curve** first, "
                "or turn ON **Use Custom Equation (y = mx + c)** above."
            )
            return

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Equation", reg["equation"])
        k2.metric("Slope (m)", f"{reg['slope']:.5f}")
        k3.metric("Y-Intercept (c)", f"{reg['intercept']:.5f}")
        k4.metric("R²", f"{reg['r_squared']:.5f}")

    unk_ver = int(st.session_state["unk_reset_ver"])
    hdr_col, btn_col = st.columns([2.6, 1.4], vertical_alignment="bottom")
    with hdr_col:
        st.markdown('<div class="sec-heading">Unknown Samples</div>', unsafe_allow_html=True)
    with btn_col:
        if st.button("Clear Table", use_container_width=True, key="btn_clear_unknowns"):
            st.session_state["unk_reset_ver"] = unk_ver + 1
            st.session_state["latest_unk_results"] = pd.DataFrame()
            st.rerun()

    init_unk_rows: List[List[str]] = [["", "", ""] for _ in range(GRID_ROWS)]
    unk_grid_rows = render_excel_grid(
        columns=["Sample ID", "Absorbance (AU)", "Dilution Factor"],
        col_types=["text", "number", "number"],
        col_widths=["38%", "34%", "28%"],
        col_placeholders=["", "", "1"],
        initial_rows=init_unk_rows,
        min_rows=GRID_ROWS,
        key=f"unk_excel_grid_{unk_ver}",
    )

    parsed_unk_rows: List[Dict[str, Any]] = []
    for row in unk_grid_rows:
        if not isinstance(row, (list, tuple)) or len(row) < 2:
            continue
        sid = str(row[0]).strip() if row[0] is not None else ""
        a_raw = str(row[1]).strip() if row[1] is not None else ""
        df_raw = str(row[2]).strip() if (len(row) > 2 and row[2] is not None) else ""
        if not a_raw:
            continue
        parsed_unk_rows.append(
            {
                "Sample ID": sid,
                "Absorbance (AU)": a_raw,
                "Dilution Factor": df_raw if df_raw else 1.0,
            }
        )

    unk_input_df = pd.DataFrame(parsed_unk_rows)
    unk_results_df = evaluate_unknown_samples(
        unk_input_df,
        reg=reg,
        conc_unit=conc_unit,
    )
    st.session_state["latest_unk_results"] = pd.DataFrame() if use_custom_eq else unk_results_df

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
                    "background-color": "#E6F4EA",
                    "color": "#137333",
                    "font-weight": "700",
                    "border-left": "3px solid #137333",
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
            x_vals=x_vals,
            y_vals=y_vals,
            unknown_results_df=unk_results_df,
            plot_png_bytes=plot_png_bytes,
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
        st.info("Enter unknown sample absorbance values in the table above to calculate concentrations automatically.")


# ---------------------------------------------------------------------------
# Main Streamlit Application
# ---------------------------------------------------------------------------
def main() -> None:
    st.set_page_config(
        page_title="UV-Vis Calibrator Tool | KUDOPS, Kumaun University, Bhimtal",
        page_icon="🔬",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inject_custom_css()
    init_session_state()

    # --- Official Kumaun University, Bhimtal / KUDOPS Header ---
    logo_html = get_ku_logo_html()
    st.markdown(
        f"""
        <div class="official-header">
            <div class="header-logo-wrap">{logo_html}</div>
            <div class="header-inst">{DEPARTMENT_NAME}</div>
            <div class="header-title">UV-Vis Calibrator Tool</div>
            <div class="header-credits">
                <span class="credit-item"><strong>Developed by:</strong> {DEVELOPER_NAME}</span>
                <span class="credit-sep">|</span>
                <span class="credit-item"><strong>Guide:</strong> {GUIDE_NAME}</span>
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
        placeholder="Enter drug or analyte name (e.g., Paracetamol)",
        key="calib_drug_name_input",
    )
    safe_stem = "".join(c if c.isalnum() or c in "-_" else "_" for c in (calib_name.strip() or "UV_Calibration")).strip("_")

    # --- Spacious Rounded Navigation Tabs ---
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
        render_calibration_section(calib_name=calib_name, safe_stem=safe_stem)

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

        cal_state = st.session_state["shared_cal_state"]
        x_vals = cal_state["x_vals"]
        y_vals = cal_state["y_vals"]
        conc_unit = cal_state["conc_unit"]
        wavelength_nm = cal_state["wavelength_nm"]
        show_deviations = cal_state["show_deviations"]
        conc_col_name = f"Concentration ({conc_unit})"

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
        render_unknowns_section(calib_name=calib_name, safe_stem=safe_stem)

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
            <p>{ACK_WEB_TEXT}</p>
            <div class="ack-contact">
                <span><strong>Author Contact:</strong> {DEVELOPER_NAME}</span>
                <div class="ack-links">
                    <a href="mailto:{AUTHOR_EMAIL}">{EMAIL_SVG_ICON}{AUTHOR_EMAIL}</a>
                    <a href="{AUTHOR_LINKEDIN}" target="_blank">{LINKEDIN_SVG_ICON}LinkedIn</a>
                </div>
            </div>
        </div>
        <div class="footer-bar">
            {COPYRIGHT_LINE_1}
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()