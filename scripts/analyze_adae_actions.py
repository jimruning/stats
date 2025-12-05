#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
表28-30 不良事件分层分析
表28 按采取的措施（AEACT）
表29 按AE结局（AEOUT）
表30 按是否退出事件（AEDRP）
单元格：受试者例数(百分比%) 事件条数；P值：Fisher精确检验（按是否出现该类型AE的受试者构造2x2）
输出 HTML + 三线表 RTF
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact

BASE_DIR = Path(__file__).resolve().parent
ADAE_PATH = BASE_DIR / "adam" / "ADAE.xpt"
ADSL_PATH = BASE_DIR / "adam" / "ADSL.xpt"

OUTS = {
    "AEACT": ("表28 按采取的措施不良事件分析",
              BASE_DIR / "output" / "table28_adae_action.html",
              BASE_DIR / "output" / "table28_adae_action.rtf",
              ["所有事件", "0无", "1药物控制", "3门诊护理"]),
    "AEOUT": ("表29 按AE结局事件分析",
              BASE_DIR / "output" / "table29_adae_outcome.html",
              BASE_DIR / "output" / "table29_adae_outcome.rtf",
              ["所有事件", "1消失", "3缓解无后遗症", "4未恢复(持续)"]),
    "AEDRP": ("表30 按是否退出事件分析",
              BASE_DIR / "output" / "table30_adae_withdraw.html",
              BASE_DIR / "output" / "table30_adae_withdraw.rtf",
              ["所有事件", "是", "否"])
}

GROUP_ORDER = ["对照组", "试验组"]


def _decode_if_bytes(val):
    return val.decode("utf-8") if isinstance(val, (bytes, bytearray)) else val


def load_adsl() -> pd.DataFrame:
    df = pd.read_sas(ADSL_PATH, format="xport")
    df["ARM"] = df["ARM"].apply(_decode_if_bytes)
    return df


def load_adae() -> pd.DataFrame:
    df = pd.read_sas(ADAE_PATH, format="xport")
    for col in ["ARM", "AEACT", "AEOUT", "AEDRP", "SUBJID"]:
        if col in df.columns:
            df[col] = df[col].apply(_decode_if_bytes)
    # 标准化退出标记
    def norm_withdraw(x):
        s = "" if x is None or (isinstance(x, float) and math.isnan(x)) else str(x)
        if s.startswith("1") or "是" in s:
            return "是"
        return "否"
    df["AEDRP_STD"] = df.get("AEDRP", pd.Series(["否"] * len(df))).apply(norm_withdraw)
    return df


def _fisher_p(y1: int, n1: int, y2: int, n2: int) -> float:
    cont = np.array([[y1, n1 - y1], [y2, n2 - y2]])
    if cont.min() < 0:
        return math.nan
    _, p = fisher_exact(cont)
    return p


def summarize_category(adae: pd.DataFrame, adsl_counts: Dict[str, int],
                       column: str, level: str) -> List[str]:
    if column == "AEDRP":
        subset = adae[adae["AEDRP_STD"] == level]
    elif level == "所有事件":
        subset = adae
    else:
        subset = adae[adae[column] == level]

    def counts_for_arm(arm: str) -> Tuple[int, float, int]:
        n_total = adsl_counts.get(arm, 0)
        sub_df = subset[subset["ARM"] == arm]
        subj_n = sub_df["SUBJID"].nunique()
        events = len(sub_df)
        pct = subj_n / n_total * 100 if n_total else 0
        return subj_n, pct, events

    ctrl = counts_for_arm(GROUP_ORDER[0])
    trt = counts_for_arm(GROUP_ORDER[1])
    total_subj = ctrl[0] + trt[0]
    total_events = len(subset)
    total_n = adsl_counts.get(GROUP_ORDER[0], 0) + adsl_counts.get(GROUP_ORDER[1], 0)
    total_pct = total_subj / total_n * 100 if total_n else 0

    p_val = _fisher_p(ctrl[0], adsl_counts.get(GROUP_ORDER[0], 0),
                      trt[0], adsl_counts.get(GROUP_ORDER[1], 0))

    return [
        level,
        f"{ctrl[0]} ({ctrl[1]:.1f}%) {ctrl[2]}",
        f"{trt[0]} ({trt[1]:.1f}%) {trt[2]}",
        f"{total_subj} ({total_pct:.1f}%) {total_events}",
        p_val
    ]


def build_rows(adsl: pd.DataFrame, adae: pd.DataFrame, column: str, levels: List[str]) -> Tuple[List[str], List[List[str]]]:
    adsl_counts = adsl["ARM"].value_counts().to_dict()
    header = [
        "分层",
        f"{GROUP_ORDER[0]} (N={adsl_counts.get(GROUP_ORDER[0],0)})",
        f"{GROUP_ORDER[1]} (N={adsl_counts.get(GROUP_ORDER[1],0)})",
        f"合计 (N={adsl_counts.get(GROUP_ORDER[0],0)+adsl_counts.get(GROUP_ORDER[1],0)})",
        "p-value"
    ]
    rows = [summarize_category(adae, adsl_counts, column, lvl) for lvl in levels]
    return header, rows


def _format_p(p):
    if math.isnan(p):
        return "."
    if p < 0.001:
        return "<0.001"
    return f"{p:.3f}"


def generate_html(header: List[str], rows: List[List[str]]) -> str:
    lines = ["<table>"]
    lines.append("<tr>" + "".join(f"<td>{h}</td>" for h in header) + "</tr>")
    for r in rows:
        cells = [r[0], r[1], r[2], r[3], _format_p(r[4])]
        lines.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    lines.append("</table>")
    return "\n".join(lines)


def _rtf_encode(text: str) -> str:
    encoded = []
    for ch in str(text):
        code = ord(ch)
        if ch in ("\\", "{", "}"):
            encoded.append("\\" + ch)
        elif 0x20 <= code < 0x7f:
            encoded.append(ch)
        else:
            encoded.append(f"\\u{code}?")
    return "".join(encoded)


def generate_rtf(title: str, header: List[str], rows: List[List[str]]) -> str:
    col_widths = [2200, 2500, 2500, 2500, 1800]
    positions = []
    acc = 0
    for w in col_widths:
        acc += w
        positions.append(acc)

    def row_to_rtf(cells: List[str], top=False, bottom=False, header_row=False):
        parts = ["\\trowd"]
        if top:
            parts.append("\\trbrdrt\\brdrs\\brdrw20")
        if bottom:
            parts.append("\\trbrdrb\\brdrs\\brdrw20")
        for pos in positions:
            border = "\\clbrdrb\\brdrs\\brdrw20" if header_row else ""
            parts.append(f"\\cellx{pos}{border}")
        row_text = "".join(f"\\intbl {_rtf_encode(c)}\\cell" for c in cells)
        parts.append(row_text + "\\row")
        return "".join(parts)

    lines = [
        r"{\rtf1\ansi\ansicpg936\deff0{\fonttbl{\f0\fnil\fcharset134 SimSun;}}\uc1",
        r"\viewkind4",
        r"\pard\qc\f0\fs20\b " + _rtf_encode(title) + r"\b0\par",
        r"\pard\sa200\f0\fs20"
    ]
    lines.append(row_to_rtf(header, top=True, header_row=True))
    for i, r in enumerate(rows):
        cells = [r[0], r[1], r[2], r[3], _format_p(r[4])]
        lines.append(row_to_rtf(cells, bottom=(i == len(rows) - 1)))
    lines.append("}")
    return "\n".join(lines)


def main():
    adsl = load_adsl()
    adae = load_adae()
    for col, (title, html_path, rtf_path, levels) in OUTS.items():
        html_path.parent.mkdir(parents=True, exist_ok=True)
        header, rows = build_rows(adsl, adae, col, levels)
        html_path.write_text(generate_html(header, rows), encoding="utf-8")
        rtf_path.write_text(generate_rtf(title, header, rows), encoding="utf-8")
        print(f"✓ {title} HTML: {html_path}")
        print(f"✓ {title} RTF: {rtf_path}")


if __name__ == "__main__":
    main()
