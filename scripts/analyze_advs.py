#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成表5 访视1生命体征组间比较（筛选期），基于 ADVS.xpt。
输出：HTML 与三线表 RTF，列顺序同参考报告：指标 | 空白列 | 试验组 | 对照组 | 合计 | 统计量 | P值 | 统计方法。
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Tuple

import pandas as pd
import numpy as np
from scipy.stats import norm
from statsmodels.stats.nonparametric import rank_compare_2indep

BASE_DIR = Path(__file__).resolve().parent
ADVS_PATH = BASE_DIR / "adam" / "ADVS.xpt"
TABLE5_HTML = BASE_DIR / "output" / "table5_advs.html"
TABLE5_RTF = BASE_DIR / "output" / "table5_advs.rtf"

GROUP_ORDER = ["试验组", "对照组"]  # 表5要求顺序


def _decode_if_bytes(val):
    return val.decode("utf-8") if isinstance(val, (bytes, bytearray)) else val


def load_advs(path: Path) -> pd.DataFrame:
    """读取ADVS并过滤筛选期（VISIT == '筛选'）"""
    df = pd.read_sas(path, format="xport")
    for col in ["ARM", "VISIT"]:
        if col in df.columns:
            df[col] = df[col].apply(_decode_if_bytes)
    df = df[df["VISIT"] == "筛选"].copy()
    for col in ["HRATE", "BRETH", "TEMP", "SBP", "DBP"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def _continuous_summary(series: pd.Series) -> Dict[str, float]:
    clean = series.dropna()
    return {
        "n": len(clean),
        "missing": series.shape[0] - len(clean),
        "mean": clean.mean(),
        "std": clean.std(),
        "q1": clean.quantile(0.25),
        "median": clean.median(),
        "q3": clean.quantile(0.75),
        "min": clean.min(),
        "max": clean.max(),
    }


def _format_num(x, decimals=2):
    return "" if pd.isna(x) else f"{x:.{decimals}f}"


def _format_p(p):
    if pd.isna(p):
        return "."
    if p < 0.001:
        return "<0.001"
    return f"{p:.3f}"


def _wilcoxon_z(group1: pd.Series, group2: pd.Series) -> Tuple[float, float]:
    """Wilcoxon秩和检验（statsmodels rank_compare_2indep），P=1-CDF(|Z|)"""
    a = group1.dropna()
    b = group2.dropna()
    if len(a) == 0 or len(b) == 0:
        return float("nan"), float("nan")
    res = rank_compare_2indep(a, b, use_t=True)
    stat = res.statistic
    p = (1 - norm.cdf(abs(stat))) if not math.isnan(stat) else float("nan")
    return stat, p


def _build_cont_rows(var_label: str, g1: pd.Series, g2: pd.Series, total: pd.Series) -> List[List[str]]:
    z, p = _wilcoxon_z(g1, g2)
    g1_sum = _continuous_summary(g1)
    g2_sum = _continuous_summary(g2)
    tot_sum = _continuous_summary(total)

    def fmt(s, k, dec=2):
        return _format_num(s[k], dec)

    rows = [
        [var_label, "", "", "", "", f"{z:.3f}", _format_p(p), "秩和检验"],
        ["", "N (Missing)",
         f"{int(g1_sum['n'])}({int(g1_sum['missing'])})",
         f"{int(g2_sum['n'])}({int(g2_sum['missing'])})",
         f"{int(tot_sum['n'])}({int(tot_sum['missing'])})",
         ".", ".", ""],
        ["", "平均数(标准差)",
         f"{fmt(g1_sum, 'mean')}({fmt(g1_sum, 'std')})",
         f"{fmt(g2_sum, 'mean')}({fmt(g2_sum, 'std')})",
         f"{fmt(tot_sum, 'mean')}({fmt(tot_sum, 'std')})",
         ".", ".", ""],
        ["", "P25--P75",
         f"{fmt(g1_sum, 'q1')}--{fmt(g1_sum, 'q3')}",
         f"{fmt(g2_sum, 'q1')}--{fmt(g2_sum, 'q3')}",
         f"{fmt(tot_sum, 'q1')}--{fmt(tot_sum, 'q3')}",
         ".", ".", ""],
        ["", "中位数",
         fmt(g1_sum, 'median'),
         fmt(g2_sum, 'median'),
         fmt(tot_sum, 'median'),
         ".", ".", ""],
        ["", "最小--最大值",
         f"{fmt(g1_sum, 'min')}--{fmt(g1_sum, 'max')}",
         f"{fmt(g2_sum, 'min')}--{fmt(g2_sum, 'max')}",
         f"{fmt(tot_sum, 'min')}--{fmt(tot_sum, 'max')}",
         ".", ".", ""],
    ]
    return rows


def build_rows_vitals(df: pd.DataFrame) -> Tuple[List[str], List[List[str]]]:
    df = df.set_index("ARM", append=False)
    rows: List[List[str]] = []

    def add(var_label, col):
        rows.extend(_build_cont_rows(var_label,
                                     df.loc[GROUP_ORDER[0], col],
                                     df.loc[GROUP_ORDER[1], col],
                                     df[col]))

    add("静息心率", "HRATE")
    add("呼吸", "BRETH")
    add("体温", "TEMP")
    add("血压(收缩压)", "SBP")
    add("血压(舒张压)", "DBP")

    n1 = df.index.value_counts().get(GROUP_ORDER[0], 0)
    n2 = df.index.value_counts().get(GROUP_ORDER[1], 0)
    nt = len(df)

    header = ["指标", "",
              f"{GROUP_ORDER[0]} (N={n1})",
              f"{GROUP_ORDER[1]} (N={n2})",
              f"合计(N={nt})",
              "统计量", "P值", "统计方法"]
    return header, rows


def generate_html_from_rows(header: List[str], rows: List[List[str]]) -> str:
    html = ["<table>"]
    html.append("<tr>" + "".join(f"<td>{h}</td>" for h in header) + "</tr>")
    for r in rows:
        html.append("<tr>" + "".join(f"<td>{cell}</td>" for cell in r) + "</tr>")
    html.append("</table>")
    return "\n".join(html)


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


def generate_rtf_from_rows(title_text: str, header: List[str], rows: List[List[str]], col_widths: List[int]) -> str:
    col_positions = []
    acc = 0
    for w in col_widths:
        acc += w
        col_positions.append(acc)

    def rtf_row(cells: List[str], top=False, bottom=False, header_row=False) -> str:
        parts = ["\\trowd"]
        if top:
            parts.append("\\trbrdrt\\brdrs\\brdrw20")
        if bottom:
            parts.append("\\trbrdrb\\brdrs\\brdrw20")
        for pos in col_positions:
            cell_border = "\\clbrdrb\\brdrs\\brdrw20" if header_row else ""
            parts.append(f"\\cellx{pos}{cell_border}")
        row_text = ""
        for cell in cells:
            row_text += f"\\intbl {_rtf_encode(cell)}\\cell"
        parts.append(row_text + "\\row")
        return "".join(parts)

    rtf_lines = [
        r"{\rtf1\ansi\ansicpg936\deff0{\fonttbl{\f0\fnil\fcharset134 SimSun;}}\uc1",
        r"\viewkind4",
        r"\pard\qc\f0\fs20\b " + _rtf_encode(title_text) + r"\b0\par",
        r"\pard\sa200\f0\fs20"
    ]
    rtf_lines.append(rtf_row(header, top=True, header_row=True))
    for idx, r in enumerate(rows):
        rtf_lines.append(rtf_row(r, bottom=(idx == len(rows) - 1)))
    rtf_lines.append("}")
    return "\n".join(rtf_lines)


def main():
    TABLE5_HTML.parent.mkdir(parents=True, exist_ok=True)
    df = load_advs(ADVS_PATH)
    header5, rows5 = build_rows_vitals(df)
    TABLE5_HTML.write_text(generate_html_from_rows(header5, rows5), encoding="utf-8")
    rtf5 = generate_rtf_from_rows("表5 访视1生命体征【筛选期】", header5, rows5,
                                  [2000, 1600, 2000, 2000, 2000, 1400, 1200, 1500])
    TABLE5_RTF.write_text(rtf5, encoding="utf-8")
    print(f"✓ 表5 HTML已生成: {TABLE5_HTML}")
    print(f"✓ 表5 RTF已生成: {TABLE5_RTF}")


if __name__ == "__main__":
    main()
