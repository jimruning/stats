#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
表22 不良事件发生率组间比较
- 读取 ADAE.xpt，合并 ADSL.xpt 获取各组总人数
- 事件分类: 所有事件；肯定有关；无关；可能有关；很可能有关（依据 AEOPREL）
- 输出 HTML 与三线表 RTF，列: 事件类别 | 对照组 | 试验组 | 合计 | p-value
  每格显示: 受试者例数 (百分比%) 事件条数
  P值: Fisher精确检验（按有/无事件的受试者构造2x2）
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from scipy.stats import norm, fisher_exact

BASE_DIR = Path(__file__).resolve().parent
ADAE_PATH = BASE_DIR / "adam" / "ADAE.xpt"
ADSL_PATH = BASE_DIR / "adam" / "ADSL.xpt"
OUT_HTML = BASE_DIR / "output" / "table22_adae.html"
OUT_RTF = BASE_DIR / "output" / "table22_adae.rtf"

GROUP_ORDER = ["对照组", "试验组"]


def _decode_if_bytes(val):
    return val.decode("utf-8") if isinstance(val, (bytes, bytearray)) else val


def load_adsl() -> pd.DataFrame:
    df = pd.read_sas(ADSL_PATH, format="xport")
    df["ARM"] = df["ARM"].apply(_decode_if_bytes)
    return df


def load_adae() -> pd.DataFrame:
    df = pd.read_sas(ADAE_PATH, format="xport")
    for col in ["ARM", "AEOPREL", "SUBJID"]:
        if col in df.columns:
            df[col] = df[col].apply(_decode_if_bytes)
    return df


def _fisher_p(y1: int, n1: int, y2: int, n2: int) -> float:
    cont = np.array([[y1, n1 - y1], [y2, n2 - y2]])
    if cont.min() < 0:
        return math.nan
    _, p = fisher_exact(cont)
    return p


def summarize_category(adae: pd.DataFrame, adsl_counts: Dict[str, int],
                       cat_name: str, aeoprel_value: str | None) -> Tuple[List[str], float]:
    """返回行数据 [类别, ctrl_text, trt_text, total_text, p]"""
    rows = []
    p_val = math.nan

    def counts_for_arm(arm: str) -> Tuple[int, float, int]:
        n_total = adsl_counts.get(arm, 0)
        sub_df = adae if aeoprel_value is None else adae[adae["AEOPREL"] == aeoprel_value]
        sub_df = sub_df[sub_df["ARM"] == arm]
        subj_n = sub_df["SUBJID"].nunique()
        events = len(sub_df)
        pct = subj_n / n_total * 100 if n_total else 0
        return subj_n, pct, events

    ctrl = counts_for_arm(GROUP_ORDER[0])
    trt = counts_for_arm(GROUP_ORDER[1])
    total_subj = ctrl[0] + trt[0]
    total_events = (adae if aeoprel_value is None else adae[adae["AEOPREL"] == aeoprel_value])
    total_text = f"{total_subj} ({(total_subj/(sum(adsl_counts.values()))*100 if sum(adsl_counts.values()) else 0):.1f}%) {len(total_events)}"

    # fisher on subjects with >=1 event
    p_val = _fisher_p(ctrl[0], adsl_counts.get(GROUP_ORDER[0], 0),
                      trt[0], adsl_counts.get(GROUP_ORDER[1], 0))

    ctrl_text = f"{ctrl[0]} ({ctrl[1]:.1f}%) {ctrl[2]}"
    trt_text = f"{trt[0]} ({trt[1]:.1f}%) {trt[2]}"

    row = [cat_name, ctrl_text, trt_text, total_text, p_val]
    return row, p_val


def build_rows(adsl: pd.DataFrame, adae: pd.DataFrame) -> Tuple[List[str], List[List[str]]]:
    adsl_counts = adsl["ARM"].value_counts().to_dict()
    header = [
        "事件类别",
        f"{GROUP_ORDER[0]}\n(N={adsl_counts.get(GROUP_ORDER[0],0)})",
        f"{GROUP_ORDER[1]}\n(N={adsl_counts.get(GROUP_ORDER[1],0)})",
        f"Total\n(N={adsl_counts.get(GROUP_ORDER[0],0)+adsl_counts.get(GROUP_ORDER[1],0)})",
        "p-value"
    ]
    categories = [
        ("所有事件", None),
        ("肯定有关", "1肯定有关"),
        ("无关", "5无关"),
        ("可能有关", "3可能有关"),
        ("很可能有关", "2很可能有关"),
    ]
    rows = []
    for cat_name, val in categories:
        row, _ = summarize_category(adae, adsl_counts, cat_name, val)
        rows.append(row)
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


def generate_rtf(header: List[str], rows: List[List[str]]) -> str:
    col_widths = [2500, 2500, 2500, 2500, 1800]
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
        r"\pard\qc\f0\fs20\b " + _rtf_encode("表22 总不良事件发生率（按是否手术相关分层）") + r"\b0\par",
        r"\pard\sa200\f0\fs20"
    ]
    lines.append(row_to_rtf(header, top=True, header_row=True))
    for i, r in enumerate(rows):
        cells = [r[0], r[1], r[2], r[3], _format_p(r[4])]
        lines.append(row_to_rtf(cells, bottom=(i == len(rows) - 1)))
    lines.append("}")
    return "\n".join(lines)


def main():
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    adsl = load_adsl()
    adae = load_adae()
    header, rows = build_rows(adsl, adae)
    OUT_HTML.write_text(generate_html(header, rows), encoding="utf-8")
    OUT_RTF.write_text(generate_rtf(header, rows), encoding="utf-8")
    print(f"✓ 表22 HTML已生成: {OUT_HTML}")
    print(f"✓ 表22 RTF已生成: {OUT_RTF}")


if __name__ == "__main__":
    main()
