#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
使用 ADaM ADSL.xpt 生成“表4 两组人口和基线计数资料情况及比较 (FAS)”格式的汇总表
输出 HTML 与临床试验注册要求的三线表 RTF，两者列顺序一致：
变量 | 说明 | 对照组 | 试验组 | 合计 | 统计量 | P值 | 统计方法
"""

from __future__ import annotations

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple
import math
from statsmodels.stats.weightstats import ttest_ind
from statsmodels.stats.nonparametric import rank_compare_2indep
from statsmodels.stats.contingency_tables import Table
from scipy.stats import norm, fisher_exact

BASE_DIR = Path(__file__).resolve().parent
ADSL_PATH = BASE_DIR / "adam" / "ADSL.xpt"
OUTPUT_PATH = BASE_DIR / "output" / "table4_adsl.html"
RTF_PATH = BASE_DIR / "output" / "table4_adsl.rtf"

GROUP_ORDER = ["对照组", "试验组"]  # 与参考表一致
CAT_METHOD_CHI2 = "卡方"
CAT_METHOD_FISHER = "FISHER"


def _decode_if_bytes(val):
    return val.decode("utf-8") if isinstance(val, (bytes, bytearray)) else val


def load_adsl(path: Path) -> pd.DataFrame:
    """读取XPT并做基础清洗"""
    df = pd.read_sas(path, format="xport")
    # 解码字符列
    for col in ["ARM", "ARMCD", "SEX", "RACE", "OPYN", "MHYN"]:
        if col in df.columns:
            df[col] = df[col].apply(_decode_if_bytes)

    # 统一分组名称
    df["ARM"] = df["ARM"].replace({"试验组": "试验组", "对照组": "对照组"})

    # 数值列
    df["AGE"] = pd.to_numeric(df["AGE"], errors="coerce")
    df["HEIGHT"] = pd.to_numeric(df["HEIGHT"], errors="coerce")
    df["WEIGHT"] = pd.to_numeric(df["WEIGHT"], errors="coerce")
    # 明确缺失标记
    df["SEX"] = df["SEX"].fillna("缺失").replace({"": "缺失"})
    df["RACE"] = df["RACE"].fillna("缺失").replace({"": "缺失"})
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


def _ttest(group1: pd.Series, group2: pd.Series) -> Tuple[float, float]:
    stat, p, _ = ttest_ind(group1.dropna(), group2.dropna(), usevar="unequal")
    return stat, p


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


def _categorical_counts(series: pd.Series, levels: List[str]) -> Dict[str, Tuple[int, float]]:
    total = len(series)
    counts = series.value_counts(dropna=False)
    result = {}
    for lvl in levels:
        n = counts.get(lvl, 0)
        pct = n / total * 100 if total else 0
        result[lvl] = (int(n), pct)
    return result


def _cat_test(contingency: pd.DataFrame) -> Tuple[str, float, float]:
    """返回(方法, 统计量, p值)"""
    cont = contingency.loc[contingency.sum(axis=1) > 0, contingency.sum(axis=0) > 0]
    if cont.shape[0] < 2 or cont.shape[1] < 2:
        return CAT_METHOD_CHI2, math.nan, math.nan
    if cont.shape == (2, 2) and (cont.values < 5).any():
        stat, p = fisher_exact(cont)
        return CAT_METHOD_FISHER, stat, p
    chi2_res = Table(cont).test_nominal_association()
    return CAT_METHOD_CHI2, chi2_res.statistic, chi2_res.pvalue


def _build_cont_rows(var_label: str, desc_label: str, g1: pd.Series, g2: pd.Series, total: pd.Series,
                     method: str, test_func) -> List[List[str]]:
    stat, p = test_func(g1, g2)
    g1_sum = _continuous_summary(g1)
    g2_sum = _continuous_summary(g2)
    tot_sum = _continuous_summary(total)

    def fmt(summary, key, decimals=2):
        return _format_num(summary[key], decimals=decimals)

    rows = [
        [var_label, desc_label, "", "", "", f"{stat:.3f}", _format_p(p), method],
        [
            "", "N(NMISS)",
            f"{int(g1_sum['n'])}({int(g1_sum['missing'])})",
            f"{int(g2_sum['n'])}({int(g2_sum['missing'])})",
            f"{int(tot_sum['n'])}({int(tot_sum['missing'])})",
            ".", ".", ""
        ],
        [
            "", "平均数(标准差)",
            f"{fmt(g1_sum, 'mean')}({fmt(g1_sum, 'std')})",
            f"{fmt(g2_sum, 'mean')}({fmt(g2_sum, 'std')})",
            f"{fmt(tot_sum, 'mean')}({fmt(tot_sum, 'std')})",
            ".", ".", ""
        ],
        [
            "", "P25--P75",
            f"{fmt(g1_sum, 'q1')}--{fmt(g1_sum, 'q3')}",
            f"{fmt(g2_sum, 'q1')}--{fmt(g2_sum, 'q3')}",
            f"{fmt(tot_sum, 'q1')}--{fmt(tot_sum, 'q3')}",
            ".", ".", ""
        ],
        [
            "", "中位数",
            fmt(g1_sum, 'median', 2),
            fmt(g2_sum, 'median', 2),
            fmt(tot_sum, 'median', 2),
            ".", ".", ""
        ],
        [
            "", "最小--最大值",
            f"{fmt(g1_sum, 'min')}--{fmt(g1_sum, 'max')}",
            f"{fmt(g2_sum, 'min')}--{fmt(g2_sum, 'max')}",
            f"{fmt(tot_sum, 'min')}--{fmt(tot_sum, 'max')}",
            ".", ".", ""
        ],
    ]
    return rows


def _build_cat_rows(var_label: str, desc_label: str, series: pd.Series, levels: List[str]) -> List[List[str]]:
    g1 = series[series.index == GROUP_ORDER[0]]
    g2 = series[series.index == GROUP_ORDER[1]]
    total = series

    cont = pd.crosstab(series.index, series).reindex(index=GROUP_ORDER, columns=levels, fill_value=0)
    method, stat_val, p = _cat_test(cont)
    # 多分类优先卡方；仅2x2且期望值<5用Fisher
    if cont.shape != (2, 2):
        method = CAT_METHOD_CHI2

    stat_display = "." if math.isnan(stat_val) else f"{stat_val:.3f}"

    rows: List[List[str]] = [
        [var_label, desc_label, "", "", "", stat_display, _format_p(p), method],
    ]

    def format_counts(sub_series, lvl):
        counts = _categorical_counts(sub_series, levels)
        n, pct = counts[lvl]
        return f"{n}({pct:.1f}%)"

    for lvl in levels:
        rows.append([
            "",
            f"{lvl}(%)",
            format_counts(g1, lvl),
            format_counts(g2, lvl),
            format_counts(total, lvl),
            ".", ".", ""
        ])
    return rows


def build_rows(df: pd.DataFrame) -> Tuple[List[str], List[List[str]]]:
    """生成表头和所有数据行"""
    df = df.set_index("ARM", append=False)

    rows: List[List[str]] = []

    rows += _build_cont_rows("年龄周岁", "", df.loc[GROUP_ORDER[0], "AGE"], df.loc[GROUP_ORDER[1], "AGE"],
                             df["AGE"], "秩和检验", _wilcoxon_z)
    rows += _build_cont_rows("身高cm", "", df.loc[GROUP_ORDER[0], "HEIGHT"], df.loc[GROUP_ORDER[1], "HEIGHT"],
                             df["HEIGHT"], "t检验", _ttest)
    rows += _build_cont_rows("体重kg", "", df.loc[GROUP_ORDER[0], "WEIGHT"], df.loc[GROUP_ORDER[1], "WEIGHT"],
                             df["WEIGHT"], "t检验", _ttest)

    rows += _build_cat_rows("性别", "", df["SEX"], ["男", "女", "缺失"])
    rows += _build_cat_rows("汉族", "", df["RACE"], ["汉族", "其他", "缺失"])

    allergy_map = {1.0: "有", 2.0: "无"}
    df["ALLERGY"] = df["ALLGM"].map(allergy_map)
    rows += _build_cat_rows("过敏史", "", df["ALLERGY"], ["有", "无"])

    df["SURGERY"] = df["OPYN"].fillna("").apply(lambda x: "有" if isinstance(x, str) and x.startswith("有") else ("无" if x == "无" else "缺失"))
    rows += _build_cat_rows("手术史", "", df["SURGERY"], ["有", "无", "缺失"])

    df["HISTORY"] = df["MHYN"].fillna("").apply(lambda x: "有" if isinstance(x, str) and x.startswith("有") else ("无" if x == "无" else "缺失"))
    rows += _build_cat_rows("既往病史", "", df["HISTORY"], ["有", "无", "缺失"])

    n1 = df.index.value_counts().get(GROUP_ORDER[0], 0)
    n2 = df.index.value_counts().get(GROUP_ORDER[1], 0)
    nt = len(df)

    header = ["变量", "说明",
              f"{GROUP_ORDER[0]}(N={n1})",
              f"{GROUP_ORDER[1]}(N={n2})",
              f"合计(N={nt})",
              "统计量", "P值", "统计方法"]
    return header, rows


def generate_table(df: pd.DataFrame) -> str:
    """生成 HTML 表格字符串"""
    header, rows = build_rows(df)
    return generate_html_from_rows(header, rows)


def generate_html_from_rows(header: List[str], rows: List[List[str]]) -> str:
    html = ["<table>"]
    html.append("<tr>" + "".join(f"<td>{h}</td>" for h in header) + "</tr>")
    for r in rows:
        html.append("<tr>" + "".join(f"<td>{cell}</td>" for cell in r) + "</tr>")
    html.append("</table>")
    return "\n".join(html)


def _rtf_encode(text: str) -> str:
    """RTF编码，中文输出为\\uXXXX?，ASCII原样，特殊符号转义"""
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
    """生成三线表风格的RTF表格"""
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
            cell_border = ""
            if header_row:
                cell_border = "\\clbrdrb\\brdrs\\brdrw20"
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
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    # 表4
    df = load_adsl(ADSL_PATH)
    header4, rows4 = build_rows(df)
    OUTPUT_PATH.write_text(generate_html_from_rows(header4, rows4), encoding="utf-8")
    rtf4 = generate_rtf_from_rows("表4 两组人口和基线计数资料情况及比较（FAS）", header4, rows4,
                                  [2000, 2000, 2200, 2200, 2200, 1400, 1200, 1500])
    RTF_PATH.write_text(rtf4, encoding="utf-8")
    print(f"✓ 表4 HTML已生成: {OUTPUT_PATH}")
    print(f"✓ 表4 RTF已生成: {RTF_PATH}")


if __name__ == "__main__":
    main()
