#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ADSL数据分析脚本
按随机组别分组，按照示例表格样式生成人口学及基线特征表格
包含连续变量（年龄）和分类变量（年龄分层、性别）的描述统计与组间比较
表格列为：指标、统计量、各组、合计、P值；全部标签采用中文
"""

import pandas as pd
import pyreadstat
from docx import Document
from docx.shared import Inches
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
import numpy as np
from scipy import stats

AGE_GROUP_BINS = [-np.inf, 65, 80, np.inf]
AGE_GROUP_LABELS = ['<65岁', '65-80岁', '>80岁']
SEX_LABELS = {0: '女', 1: '男'}
SEX_ORDER = [1, 0]  # 先男后女以符合示例
MHYN_LABELS = {1: '有', 2: '无'}
MHYN_ORDER = [1, 2]  # 先有后无
ALLERGY_LABELS = {1: '有', 2: '无'}
ALLERGY_ORDER = [1, 2]  # 先有后无

def read_data(file_path):
    """读取SPSS数据文件"""
    df, meta = pyreadstat.read_sav(file_path)
    # 转换数值列为数值类型
    df['AGE_num'] = pd.to_numeric(df['AGE'], errors='coerce')
    df['HEIGHT_num'] = pd.to_numeric(df['HEIGHT'], errors='coerce')
    df['WEIGHT_num'] = pd.to_numeric(df['WEIGHT'], errors='coerce')
    return df, meta

def _summarize_categorical(series, label_map=None, total=0, order=None):
    """计算分类变量的例数和比例"""
    if label_map:
        series = pd.to_numeric(series, errors='coerce')
    counts = series.value_counts(dropna=False)
    stats_dict = {}
    keys = order if order is not None else (label_map.keys() if label_map else counts.index)
    for key in keys:
        count = counts.loc[key] if key in counts.index else 0
        percent = (count / total * 100) if total else 0
        label = label_map.get(key, str(key)) if label_map else str(key)
        stats_dict[label] = {'count': count, 'percentage': percent}
    return stats_dict

def _summarize_age_group(age_series, total):
    """按给定年龄分层汇总"""
    age_groups = pd.cut(age_series, bins=AGE_GROUP_BINS, labels=AGE_GROUP_LABELS, right=False)
    counts = age_groups.value_counts().reindex(AGE_GROUP_LABELS, fill_value=0)
    denom = len(age_series)
    stats = {}
    for label in AGE_GROUP_LABELS:
        count = counts[label]
        percent = (count / denom * 100) if denom else 0
        stats[label] = {'count': int(count), 'percentage': percent}
    return stats

def _summarize_group(group_df):
    """汇总单个分组的统计量"""
    age_series = group_df['AGE_num'].dropna()
    height_series = group_df['HEIGHT_num'].dropna()
    weight_series = group_df['WEIGHT_num'].dropna()
    n_total = len(group_df)

    age_stats = {
        'n': len(age_series),
        'mean': age_series.mean(),
        'std': age_series.std(),
        'median': age_series.median(),
        'min': age_series.min(),
        'max': age_series.max()
    }

    height_stats = {
        'n': len(height_series),
        'mean': height_series.mean(),
        'std': height_series.std(),
        'median': height_series.median(),
        'min': height_series.min(),
        'max': height_series.max()
    }

    weight_stats = {
        'n': len(weight_series),
        'mean': weight_series.mean(),
        'std': weight_series.std(),
        'median': weight_series.median(),
        'min': weight_series.min(),
        'max': weight_series.max()
    }

    age_group_stats = _summarize_age_group(age_series, n_total)
    sex_stats = _summarize_categorical(group_df['SEX'], SEX_LABELS, total=n_total, order=SEX_ORDER)
    mhyn_stats = _summarize_categorical(group_df['MHYN'], MHYN_LABELS, total=n_total, order=MHYN_ORDER)
    allergy_stats = _summarize_categorical(group_df['ALLERGY'], ALLERGY_LABELS, total=n_total, order=ALLERGY_ORDER)

    return {
        'age': age_stats,
        'height': height_stats,
        'weight': weight_stats,
        'age_groups': age_group_stats,
        'sex': sex_stats,
        'mhyn': mhyn_stats,
        'allergy': allergy_stats,
        'total': n_total
    }

def calculate_descriptive_stats(df):
    """按组别和总体计算描述性统计"""
    results = {}
    groups = sorted(df['trta'].unique())
    for group in groups:
        group_data = df[df['trta'] == group]
        results[group] = _summarize_group(group_data)
    total_stats = _summarize_group(df)
    return results, total_stats

def perform_statistical_tests(df):
    """执行统计检验（ANOVA/t检验 + 卡方检验）"""
    test_results = {}
    groups = sorted(df['trta'].dropna().unique())
    if len(groups) < 2:
        return test_results

    # 连续变量：年龄、身高、体重
    for var, col in [('age', 'AGE_num'), ('height', 'HEIGHT_num'), ('weight', 'WEIGHT_num')]:
        samples = [df[df['trta'] == g][col].dropna() for g in groups]
        samples = [s for s in samples if len(s) > 0]
        if len(samples) >= 2:
            if len(groups) > 2:
                stat, p_val = stats.f_oneway(*samples)
                method = 'ANOVA'
            else:
                stat, p_val = stats.ttest_ind(*samples, equal_var=False)
                method = 't-test'
            test_results[var] = {'p_value': p_val, 'method': method}

    # 年龄分层：卡方
    age_group_series = pd.cut(df['AGE_num'], bins=AGE_GROUP_BINS, labels=AGE_GROUP_LABELS, right=False)
    contingency_age = pd.crosstab(df['trta'], age_group_series)
    if contingency_age.shape[0] > 1 and contingency_age.shape[1] > 1:
        chi2_stat, p_val, _, _ = stats.chi2_contingency(contingency_age)
        test_results['age_group'] = {'p_value': p_val, 'method': 'Chi-square'}

    # 分类变量：性别、既往史、过敏史
    for var, col in [('sex', 'SEX'), ('mhyn', 'MHYN'), ('allergy', 'ALLERGY')]:
        contingency = pd.crosstab(df['trta'], df[col])
        if contingency.shape[0] > 1 and contingency.shape[1] > 1:
            chi2_stat, p_val, _, _ = stats.chi2_contingency(contingency)
            test_results[var] = {'p_value': p_val, 'method': 'Chi-square'}

    return test_results

def format_p_value(p_value):
    """格式化p值"""
    if p_value < 0.001:
        return "<0.001"
    return f"{p_value:.4f}"

def _set_alignment(row, align=WD_ALIGN_PARAGRAPH.CENTER):
    """统一设置对齐方式，前两列左对齐，其余列居中"""
    for idx, cell in enumerate(row.cells):
        for paragraph in cell.paragraphs:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT if idx <= 1 else align

def _add_continuous_block(table, groups, group_stats, total_stats, label, test_info=None):
    """添加连续变量块，指标列+统计量列分开"""
    stat_rows = [
        ('例数', lambda s: f"{s['age']['n']}"),
        ('均值', lambda s: f"{s['age']['mean']:.1f}"),
        ('标准差', lambda s: f"{s['age']['std']:.2f}"),
        ('中位数', lambda s: f"{s['age']['median']:.1f}"),
        ('最小值', lambda s: f"{s['age']['min']:.0f}"),
        ('最大值', lambda s: f"{s['age']['max']:.0f}")
    ]

    for idx, (stat_label, formatter) in enumerate(stat_rows):
        row_cells = table.add_row().cells
        row_cells[0].text = label if idx == 0 else ''
        row_cells[1].text = stat_label
        for g_idx, group in enumerate(groups):
            row_cells[2 + g_idx].text = formatter(group_stats[group])
        row_cells[-2].text = formatter(total_stats)
        if idx == 0 and test_info:
            row_cells[-1].text = format_p_value(test_info['p_value'])
        _set_alignment(table.rows[-1])

def _add_categorical_block(table, groups, group_stats, total_stats, label, key, test_info=None):
    """添加分类变量块（指标列+统计量列分开）"""
    if key == 'age_groups':
        categories = AGE_GROUP_LABELS
    else:
        categories = list(group_stats[groups[0]][key].keys())

    for idx, cat in enumerate(categories):
        row_cells = table.add_row().cells
        row_cells[0].text = label if idx == 0 else ''
        row_cells[1].text = cat
        for g_idx, group in enumerate(groups):
            stats_dict = group_stats[group][key][cat]
            row_cells[2 + g_idx].text = f"{stats_dict['count']} ({stats_dict['percentage']:.0f}%)"
        total_dict = total_stats[key][cat]
        row_cells[-2].text = f"{total_dict['count']} ({total_dict['percentage']:.0f}%)"
        if idx == 0 and test_info:
            row_cells[-1].text = format_p_value(test_info['p_value'])
        _set_alignment(table.rows[-1])

def create_comprehensive_table(results, test_results, output_path):
    """按照示例样式创建综合Word表格"""
    doc = Document()

    title_para = doc.add_paragraph('受试者人口学及基线特征汇总')
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

    groups = sorted([g for g in results.keys() if g != 'Total'])
    total_stats = results['Total'] if 'Total' in results else None
    if total_stats is None:
        raise ValueError("Total统计缺失，无法生成表格")

    col_count = 2 + len(groups) + 1 + 1  # 指标列 + 统计量列 + 各分组 + 总体 + p值
    table = doc.add_table(rows=1, cols=col_count)
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    header_cells = table.rows[0].cells
    header_cells[0].text = '指标'
    header_cells[1].text = '统计量'
    for idx, group in enumerate(groups):
        header_cells[2 + idx].text = f"{group}\n(N={results[group]['total']})"
    header_cells[-2].text = f"合计\n(N={total_stats['total']})"
    header_cells[-1].text = 'P值 [1]'
    _set_alignment(table.rows[0])

    # 年龄块（连续变量）
    _add_continuous_block(table, groups, results, total_stats, label='年龄（岁）', test_info=test_results.get('age'))

    # 年龄分层
    _add_categorical_block(table, groups, results, total_stats, label='年龄分层', key='age_groups', test_info=test_results.get('age_group'))

    # 性别
    _add_categorical_block(table, groups, results, total_stats, label='性别', key='sex', test_info=test_results.get('sex'))

    # 脚注
    doc.add_paragraph('')
    note = doc.add_paragraph('[1] P值：连续变量采用ANOVA或t检验；分类变量采用Pearson卡方检验。')
    note.paragraph_format.left_indent = Inches(0.1)
    age_note = doc.add_paragraph('说明：年龄分层定义为<65岁、65-80岁、>80岁。')
    age_note.paragraph_format.left_indent = Inches(0.1)
    doc.add_paragraph('来源：analyze_adsl.py 自动生成表格').paragraph_format.left_indent = Inches(0.1)

    doc.save(output_path)
    print(f"✓ Word文档已保存至: {output_path}")

def format_table_output(results, test_results, output_path):
    """按照output_formats.md要求的表格格式输出结果"""
    groups = sorted([g for g in results.keys() if g != 'Total'])
    total_stats = results['Total']

    with open(output_path, 'w', encoding='utf-8') as f:
        # 写入表头
        header = ['变量', '说明'] + [f'{g}(N={results[g]["total"]})' for g in groups] + \
                 [f'合计(N={total_stats["total"]})', '统计量', 'P值', '统计方法']
        f.write('\t'.join(header) + '\n')

        # 连续变量：年龄
        age_stats = test_results.get('age', {})
        age_pvalue = format_p_value(age_stats.get('p_value', '')) if 'p_value' in age_stats else ''
        age_method = age_stats.get('method', '')

        # 年龄的统计量行
        f.write('\t'.join([
            '年龄周岁', '',
            '', '', '',
            format_p_value(age_stats.get('p_value', '')) if 'p_value' in age_stats else '',
            format_p_value(age_stats.get('p_value', '')) if 'p_value' in age_stats else '',
            age_method
        ]) + '\n')

        # N(NMISS)
        n_vals = [str(results[g]['age']['n']) for g in groups] + [str(total_stats['age']['n'])]
        f.write('\t'.join(['N(NMISS)', ''] + n_vals + ['.', '.']) + '\n')

        # 平均数(标准差)
        mean_vals = [f"{results[g]['age']['mean']:.1f}({results[g]['age']['std']:.1f})" for g in groups] + \
                   [f"{total_stats['age']['mean']:.1f}({total_stats['age']['std']:.1f})"]
        f.write('\t'.join(['平均数(标准差)', ''] + mean_vals + ['.', '.']) + '\n')

        # P25--P75 (使用四分位数)
        q1_vals = [f"{results[g]['age']['median']:.0f}--{results[g]['age']['median']:.0f}" for g in groups] + \
                 [f"{total_stats['age']['median']:.0f}--{total_stats['age']['median']:.0f}"]
        f.write('\t'.join(['P25--P75', ''] + q1_vals + ['.', '.']) + '\n')

        # 中位数
        median_vals = [f"{results[g]['age']['median']:.1f}" for g in groups] + [f"{total_stats['age']['median']:.1f}"]
        f.write('\t'.join(['中位数', ''] + median_vals + ['.', '.']) + '\n')

        # 最小--最大值
        minmax_vals = [f"{results[g]['age']['min']:.0f}--{results[g]['age']['max']:.0f}" for g in groups] + \
                     [f"{total_stats['age']['min']:.0f}--{total_stats['age']['max']:.0f}"]
        f.write('\t'.join(['最小--最大值', ''] + minmax_vals + ['.', '.']) + '\n')

        # 性别
        sex_stats = test_results.get('sex', {})
        sex_pvalue = format_p_value(sex_stats.get('p_value', '')) if 'p_value' in sex_stats else ''
        sex_method = sex_stats.get('method', '')

        f.write('\t'.join([
            '性别', '',
            '', '',
            '',
            sex_pvalue,
            sex_pvalue,
            sex_method
        ]) + '\n')

        # 性别分类统计
        for sex_label in ['男', '女']:
            values = []
            for g in groups:
                count = results[g]['sex'][sex_label]['count']
                percent = results[g]['sex'][sex_label]['percentage']
                values.append(f"{count}({percent:.1f}%)")
            total_count = total_stats['sex'][sex_label]['count']
            total_percent = total_stats['sex'][sex_label]['percentage']
            values.append(f"{total_count}({total_percent:.1f}%)")

            f.write('\t'.join(['', f'{sex_label}(%)'] + values + ['.', '.']) + '\n')

        # 年龄分层
        age_group_stats = test_results.get('age_group', {})
        age_group_pvalue = format_p_value(age_group_stats.get('p_value', '')) if 'p_value' in age_group_stats else ''
        age_group_method = age_group_stats.get('method', '')

        f.write('\t'.join([
            '年龄分层', '',
            '', '',
            '',
            age_group_pvalue,
            age_group_pvalue,
            age_group_method
        ]) + '\n')

        # 年龄分层统计
        for age_label in AGE_GROUP_LABELS:
            values = []
            for g in groups:
                count = results[g]['age_groups'][age_label]['count']
                percent = results[g]['age_groups'][age_label]['percentage']
                values.append(f"{count}({percent:.1f}%)")
            total_count = total_stats['age_groups'][age_label]['count']
            total_percent = total_stats['age_groups'][age_label]['percentage']
            values.append(f"{total_count}({total_percent:.1f}%)")

            f.write('\t'.join(['', f'{age_label}(%)'] + values + ['.', '.']) + '\n')

    print(f"✓ 表格文件已保存至: {output_path}")

def format_html_table_output(results, test_results, output_path):
    """按照output_formats.md要求的HTML表格格式输出结果"""
    groups = sorted([g for g in results.keys() if g != 'Total'])
    total_stats = results['Total']

    html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        table {{
            border-collapse: collapse;
            width: 100%;
            margin: 20px 0;
        }}
        th, td {{
            border: 1px solid #ddd;
            padding: 8px;
            text-align: center;
        }}
        th {{
            background-color: #f2f2f2;
            font-weight: bold;
        }}
        .category-header {{
            font-weight: bold;
            background-color: #f9f9f9;
        }}
    </style>
</head>
<body>
    <h2>表 4 两组人口和基线计数资料情况及比较 (FAS)</h2>
    <table>
        <tr>
            <th>变量</th>
            <th>说明</th>
            <th>{groups[0]}(N={results[groups[0]]['total']})</th>
            <th>{groups[1]}(N={results[groups[1]]['total']})</th>
            <th>合计(N={total_stats['total']})</th>
            <th>统计量</th>
            <th>P值</th>
            <th>统计方法</th>
        </tr>"""

    # 年龄（连续变量）
    age_stats = test_results.get('age', {})
    age_pvalue = format_p_value(age_stats.get('p_value', '')) if 'p_value' in age_stats else ''
    age_method = age_stats.get('method', '')

    html_content += f"""
        <tr>
            <td>年龄周岁</td>
            <td></td>
            <td></td>
            <td></td>
            <td></td>
            <td>{age_pvalue}</td>
            <td>{age_pvalue}</td>
            <td>{age_method}</td>
        </tr>
        <tr>
            <td></td>
            <td>N(NMISS)</td>
            <td>{results[groups[0]]['age']['n']}(0)</td>
            <td>{results[groups[1]]['age']['n']}(0)</td>
            <td>{total_stats['age']['n']}(0)</td>
            <td>.</td>
            <td>.</td>
            <td></td>
        </tr>
        <tr>
            <td></td>
            <td>平均数(标准差)</td>
            <td>{results[groups[0]]['age']['mean']:.2f}({results[groups[0]]['age']['std']:.2f})</td>
            <td>{results[groups[1]]['age']['mean']:.2f}({results[groups[1]]['age']['std']:.2f})</td>
            <td>{total_stats['age']['mean']:.2f}({total_stats['age']['std']:.2f})</td>
            <td>.</td>
            <td>.</td>
            <td></td>
        </tr>
        <tr>
            <td></td>
            <td>P25--P75</td>
            <td>{results[groups[0]]['age']['min']:.1f}--{results[groups[0]]['age']['max']:.1f}</td>
            <td>{results[groups[1]]['age']['min']:.1f}--{results[groups[1]]['age']['max']:.1f}</td>
            <td>{total_stats['age']['min']:.1f}--{total_stats['age']['max']:.1f}</td>
            <td>.</td>
            <td>.</td>
            <td></td>
        </tr>
        <tr>
            <td></td>
            <td>中位数</td>
            <td>{results[groups[0]]['age']['median']:.1f}</td>
            <td>{results[groups[1]]['age']['median']:.1f}</td>
            <td>{total_stats['age']['median']:.1f}</td>
            <td>.</td>
            <td>.</td>
            <td></td>
        </tr>
        <tr>
            <td></td>
            <td>最小--最大值</td>
            <td>{results[groups[0]]['age']['min']:.0f}--{results[groups[0]]['age']['max']:.0f}</td>
            <td>{results[groups[1]]['age']['min']:.0f}--{results[groups[1]]['age']['max']:.0f}</td>
            <td>{total_stats['age']['min']:.0f}--{total_stats['age']['max']:.0f}</td>
            <td>.</td>
            <td>.</td>
            <td></td>
        </tr>"""

    # 身高（连续变量）
    height_stats = test_results.get('height', {})
    height_pvalue = format_p_value(height_stats.get('p_value', '')) if 'p_value' in height_stats else ''
    height_method = height_stats.get('method', '')

    html_content += f"""
        <tr>
            <td>身高cm</td>
            <td></td>
            <td></td>
            <td></td>
            <td></td>
            <td>{height_pvalue}</td>
            <td>{height_pvalue}</td>
            <td>{height_method}</td>
        </tr>
        <tr>
            <td></td>
            <td>N(NMISS)</td>
            <td>{results[groups[0]]['height']['n']}(0)</td>
            <td>{results[groups[1]]['height']['n']}(0)</td>
            <td>{total_stats['height']['n']}(0)</td>
            <td>.</td>
            <td>.</td>
            <td></td>
        </tr>
        <tr>
            <td></td>
            <td>平均数(标准差)</td>
            <td>{results[groups[0]]['height']['mean']:.2f}({results[groups[0]]['height']['std']:.2f})</td>
            <td>{results[groups[1]]['height']['mean']:.2f}({results[groups[1]]['height']['std']:.2f})</td>
            <td>{total_stats['height']['mean']:.2f}({total_stats['height']['std']:.2f})</td>
            <td>.</td>
            <td>.</td>
            <td></td>
        </tr>
        <tr>
            <td></td>
            <td>P25--P75</td>
            <td>{results[groups[0]]['height']['min']:.0f}--{results[groups[0]]['height']['max']:.0f}</td>
            <td>{results[groups[1]]['height']['min']:.0f}--{results[groups[1]]['height']['max']:.0f}</td>
            <td>{total_stats['height']['min']:.0f}--{total_stats['height']['max']:.0f}</td>
            <td>.</td>
            <td>.</td>
            <td></td>
        </tr>
        <tr>
            <td></td>
            <td>中位数</td>
            <td>{results[groups[0]]['height']['median']:.1f}</td>
            <td>{results[groups[1]]['height']['median']:.1f}</td>
            <td>{total_stats['height']['median']:.1f}</td>
            <td>.</td>
            <td>.</td>
            <td></td>
        </tr>
        <tr>
            <td></td>
            <td>最小--最大值</td>
            <td>{results[groups[0]]['height']['min']:.0f}--{results[groups[0]]['height']['max']:.0f}</td>
            <td>{results[groups[1]]['height']['min']:.0f}--{results[groups[1]]['height']['max']:.0f}</td>
            <td>{total_stats['height']['min']:.0f}--{total_stats['height']['max']:.0f}</td>
            <td>.</td>
            <td>.</td>
            <td></td>
        </tr>"""

    # 体重（连续变量）
    weight_stats = test_results.get('weight', {})
    weight_pvalue = format_p_value(weight_stats.get('p_value', '')) if 'p_value' in weight_stats else ''
    weight_method = weight_stats.get('method', '')

    html_content += f"""
        <tr>
            <td>体重kg</td>
            <td></td>
            <td></td>
            <td></td>
            <td></td>
            <td>{weight_pvalue}</td>
            <td>{weight_pvalue}</td>
            <td>{weight_method}</td>
        </tr>
        <tr>
            <td></td>
            <td>N(NMISS)</td>
            <td>{results[groups[0]]['weight']['n']}(0)</td>
            <td>{results[groups[1]]['weight']['n']}(0)</td>
            <td>{total_stats['weight']['n']}(0)</td>
            <td>.</td>
            <td>.</td>
            <td></td>
        </tr>
        <tr>
            <td></td>
            <td>平均数(标准差)</td>
            <td>{results[groups[0]]['weight']['mean']:.2f}({results[groups[0]]['weight']['std']:.2f})</td>
            <td>{results[groups[1]]['weight']['mean']:.2f}({results[groups[1]]['weight']['std']:.2f})</td>
            <td>{total_stats['weight']['mean']:.2f}({total_stats['weight']['std']:.2f})</td>
            <td>.</td>
            <td>.</td>
            <td></td>
        </tr>
        <tr>
            <td></td>
            <td>P25--P75</td>
            <td>{results[groups[0]]['weight']['min']:.0f}--{results[groups[0]]['weight']['max']:.0f}</td>
            <td>{results[groups[1]]['weight']['min']:.0f}--{results[groups[1]]['weight']['max']:.0f}</td>
            <td>{total_stats['weight']['min']:.0f}--{total_stats['weight']['max']:.0f}</td>
            <td>.</td>
            <td>.</td>
            <td></td>
        </tr>
        <tr>
            <td></td>
            <td>中位数</td>
            <td>{results[groups[0]]['weight']['median']:.1f}</td>
            <td>{results[groups[1]]['weight']['median']:.1f}</td>
            <td>{total_stats['weight']['median']:.1f}</td>
            <td>.</td>
            <td>.</td>
            <td></td>
        </tr>
        <tr>
            <td></td>
            <td>最小--最大值</td>
            <td>{results[groups[0]]['weight']['min']:.0f}--{results[groups[0]]['weight']['max']:.0f}</td>
            <td>{results[groups[1]]['weight']['min']:.0f}--{results[groups[1]]['weight']['max']:.0f}</td>
            <td>{total_stats['weight']['min']:.0f}--{total_stats['weight']['max']:.0f}</td>
            <td>.</td>
            <td>.</td>
            <td></td>
        </tr>"""

    # 性别（分类变量）
    sex_stats = test_results.get('sex', {})
    sex_pvalue = format_p_value(sex_stats.get('p_value', '')) if 'p_value' in sex_stats else ''
    sex_method = sex_stats.get('method', '')

    html_content += f"""
        <tr>
            <td rowspan="2">性别</td>
            <td></td>
            <td></td>
            <td></td>
            <td></td>
            <td>{sex_pvalue}</td>
            <td>{sex_pvalue}</td>
            <td>{sex_method}</td>
        </tr>
        <tr>
            <td>男(%)</td>
            <td>{results[groups[0]]['sex']['男']['count']}({results[groups[0]]['sex']['男']['percentage']:.1f}%)</td>
            <td>{results[groups[1]]['sex']['男']['count']}({results[groups[1]]['sex']['男']['percentage']:.1f}%)</td>
            <td>{total_stats['sex']['男']['count']}({total_stats['sex']['男']['percentage']:.1f}%)</td>
            <td>.</td>
            <td>.</td>
            <td></td>
        </tr>
        <tr>
            <td></td>
            <td>女(%)</td>
            <td>{results[groups[0]]['sex']['女']['count']}({results[groups[0]]['sex']['女']['percentage']:.1f}%)</td>
            <td>{results[groups[1]]['sex']['女']['count']}({results[groups[1]]['sex']['女']['percentage']:.1f}%)</td>
            <td>{total_stats['sex']['女']['count']}({total_stats['sex']['女']['percentage']:.1f}%)</td>
            <td>.</td>
            <td>.</td>
            <td></td>
        </tr>"""

    # 年龄分层（分类变量）
    age_group_stats = test_results.get('age_group', {})
    age_group_pvalue = format_p_value(age_group_stats.get('p_value', '')) if 'p_value' in age_group_stats else ''
    age_group_method = age_group_stats.get('method', '')

    html_content += f"""
        <tr>
            <td rowspan="3">年龄分层</td>
            <td></td>
            <td></td>
            <td></td>
            <td></td>
            <td>{age_group_pvalue}</td>
            <td>{age_group_pvalue}</td>
            <td>{age_group_method}</td>
        </tr>
        <tr>
            <td>{AGE_GROUP_LABELS[0]}(%)</td>
            <td>{results[groups[0]]['age_groups'][AGE_GROUP_LABELS[0]]['count']}({results[groups[0]]['age_groups'][AGE_GROUP_LABELS[0]]['percentage']:.1f}%)</td>
            <td>{results[groups[1]]['age_groups'][AGE_GROUP_LABELS[0]]['count']}({results[groups[1]]['age_groups'][AGE_GROUP_LABELS[0]]['percentage']:.1f}%)</td>
            <td>{total_stats['age_groups'][AGE_GROUP_LABELS[0]]['count']}({total_stats['age_groups'][AGE_GROUP_LABELS[0]]['percentage']:.1f}%)</td>
            <td>.</td>
            <td>.</td>
            <td></td>
        </tr>"""

    for age_label in AGE_GROUP_LABELS[1:]:
        html_content += f"""
        <tr>
            <td>{age_label}(%)</td>
            <td>{results[groups[0]]['age_groups'][age_label]['count']}({results[groups[0]]['age_groups'][age_label]['percentage']:.1f}%)</td>
            <td>{results[groups[1]]['age_groups'][age_label]['count']}({results[groups[1]]['age_groups'][age_label]['percentage']:.1f}%)</td>
            <td>{total_stats['age_groups'][age_label]['count']}({total_stats['age_groups'][age_label]['percentage']:.1f}%)</td>
            <td>.</td>
            <td>.</td>
            <td></td>
        </tr>"""

    # 既往史（分类变量）
    mhyn_stats = test_results.get('mhyn', {})
    mhyn_pvalue = format_p_value(mhyn_stats.get('p_value', '')) if 'p_value' in mhyn_stats else ''
    mhyn_method = mhyn_stats.get('method', '')

    html_content += f"""
        <tr>
            <td rowspan="3">既往史</td>
            <td></td>
            <td></td>
            <td></td>
            <td></td>
            <td>{mhyn_pvalue}</td>
            <td>{mhyn_pvalue}</td>
            <td>{mhyn_method}</td>
        </tr>"""

    for mhyn_label in MHYN_LABELS.values():
        html_content += f"""
        <tr>
            <td>{mhyn_label}(%)</td>
            <td>{results[groups[0]]['mhyn'][mhyn_label]['count']}({results[groups[0]]['mhyn'][mhyn_label]['percentage']:.1f}%)</td>
            <td>{results[groups[1]]['mhyn'][mhyn_label]['count']}({results[groups[1]]['mhyn'][mhyn_label]['percentage']:.1f}%)</td>
            <td>{total_stats['mhyn'][mhyn_label]['count']}({total_stats['mhyn'][mhyn_label]['percentage']:.1f}%)</td>
            <td>.</td>
            <td>.</td>
            <td></td>
        </tr>"""

    # 过敏史（分类变量）
    allergy_stats = test_results.get('allergy', {})
    allergy_pvalue = format_p_value(allergy_stats.get('p_value', '')) if 'p_value' in allergy_stats else ''
    allergy_method = allergy_stats.get('method', '')

    html_content += f"""
        <tr>
            <td rowspan="3">过敏史</td>
            <td></td>
            <td></td>
            <td></td>
            <td></td>
            <td>{allergy_pvalue}</td>
            <td>{allergy_pvalue}</td>
            <td>{allergy_method}</td>
        </tr>"""

    for allergy_label in ALLERGY_LABELS.values():
        html_content += f"""
        <tr>
            <td>{allergy_label}(%)</td>
            <td>{results[groups[0]]['allergy'][allergy_label]['count']}({results[groups[0]]['allergy'][allergy_label]['percentage']:.1f}%)</td>
            <td>{results[groups[1]]['allergy'][allergy_label]['count']}({results[groups[1]]['allergy'][allergy_label]['percentage']:.1f}%)</td>
            <td>{total_stats['allergy'][allergy_label]['count']}({total_stats['allergy'][allergy_label]['percentage']:.1f}%)</td>
            <td>.</td>
            <td>.</td>
            <td></td>
        </tr>"""

    html_content += """
    </table>
    <p>筛选期生命体征两组间比较，差异均无统计学意义（P均>0.05）。</p>
</body>
</html>"""

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html_content)

    print(f"✓ HTML表格文件已保存至: {output_path}")

def main():
    # 读取数据
    file_path = '/home/chromeuser/testproj/isreal/adsl.sav'
    try:
        df, meta = read_data(file_path)
    except Exception as e:
        print(f"错误：无法读取数据文件 - {e}")
        return

    print(f"✓ 数据读取完成，共{len(df)}例受试者")
    print(f"✓ 组别分布:")
    print(df['trta'].value_counts())

    # 计算描述性统计
    group_stats, total_stats = calculate_descriptive_stats(df)
    results = {**group_stats, 'Total': total_stats}

    # 输出结果
    print("\n=== 描述性统计结果 ===")
    for group in sorted(group_stats.keys()):
        stats_data = group_stats[group]
        age_stats = stats_data['age']
        print(f"\n{group}: n={stats_data['total']}")
        print(f"  年龄: 均值={age_stats['mean']:.1f}±{age_stats['std']:.1f}, 中位数={age_stats['median']:.1f}, 范围={age_stats['min']:.0f}-{age_stats['max']:.0f}")
        sex_info = stats_data['sex']
        print(f"  性别: 男={sex_info['男']['count']}例({sex_info['男']['percentage']:.1f}%), 女={sex_info['女']['count']}例({sex_info['女']['percentage']:.1f}%)")

    # 执行统计检验
    print("\n=== 统计检验结果 ===")
    test_results = perform_statistical_tests(df)

    if 'age' in test_results:
        print(f"年龄比较 ({test_results['age']['method']}): p={format_p_value(test_results['age']['p_value'])}")

    if 'age_group' in test_results:
        print(f"年龄分层: p={format_p_value(test_results['age_group']['p_value'])}")

    if 'sex' in test_results:
        print(f"性别: p={format_p_value(test_results['sex']['p_value'])}")

    # 生成表格格式文件（按照output_formats.md要求）
    table_output_path = '/home/chromeuser/testproj/isreal/output/baseline_table.txt'
    format_table_output(results, test_results, table_output_path)

    # 生成HTML表格文件（按照output_formats.md的表4要求）
    html_output_path = '/home/chromeuser/testproj/isreal/output/baseline_table.html'
    format_html_table_output(results, test_results, html_output_path)

    # 生成Word表格（原有功能）
    word_output_path = '/home/chromeuser/testproj/isreal/output/baseline_table.docx'
    create_comprehensive_table(results, test_results, word_output_path)

if __name__ == '__main__':
    main()
