#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
完整的FDA表格格式描述统计和统计检验分析脚本
包含：
- 描述统计量（均值、标准差、中位数、Q1/Q3、最小值、最大值）
- t检验（连续变量）
- 卡方检验（分类变量）
- 生成FDA标准格式的Word表格
"""

import pandas as pd
import pyreadstat
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import numpy as np
from scipy import stats
import sys

class DescriptiveStats:
    """描述统计分析类"""
    
    def __init__(self, file_path):
        self.file_path = file_path
        self.df = None
        self.results = {}
        self.test_results = {}
        
    def read_data(self):
        """读取SPSS数据文件"""
        try:
            self.df, _ = pyreadstat.read_sav(self.file_path)
            self.df['AGE_num'] = pd.to_numeric(self.df['AGE'], errors='coerce')
            return True
        except Exception as e:
            print(f"错误：无法读取数据文件 - {e}")
            return False
    
    def calculate_stats(self):
        """计算描述统计"""
        results = {}
        groups = sorted(self.df['trta'].unique())
        
        for group in groups:
            group_data = self.df[self.df['trta'] == group]
            
            # 年龄统计
            age_values = group_data['AGE_num'].dropna()
            age_stats = {
                'n': len(age_values),
                'mean': age_values.mean(),
                'std': age_values.std(),
                'q1': age_values.quantile(0.25),
                'median': age_values.median(),
                'q3': age_values.quantile(0.75),
                'min': age_values.min(),
                'max': age_values.max()
            }
            
            # 性别统计
            sex_counts = group_data['SEX'].value_counts()
            sex_total = len(group_data)
            sex_stats = {}
            for sex_value in [0, 1]:
                count = sex_counts.get(sex_value, 0)
                percentage = (count / sex_total * 100) if sex_total > 0 else 0
                sex_stats[sex_value] = {'count': count, 'percentage': percentage}
            
            results[group] = {
                'age': age_stats,
                'sex': sex_stats,
                'total': sex_total,
                'data': group_data
            }
        
        self.results = results
        return results
    
    def perform_tests(self):
        """执行统计检验"""
        test_results = {}
        groups = list(self.results.keys())
        
        if len(groups) < 2:
            return test_results
        
        group1, group2 = groups[0], groups[1]
        
        # t检验
        age_g1 = self.results[group1]['data']['AGE_num'].dropna()
        age_g2 = self.results[group2]['data']['AGE_num'].dropna()
        
        t_stat, t_pval = stats.ttest_ind(age_g1, age_g2)
        test_results['age'] = {
            't_stat': t_stat,
            'p_value': t_pval
        }
        
        # 卡方检验
        sex_data = []
        for group in [group1, group2]:
            sex_dist = self.results[group]['sex']
            sex_data.append([sex_dist[0]['count'], sex_dist[1]['count']])
        
        chi2_stat, chi2_pval, _, _ = stats.chi2_contingency(np.array(sex_data))
        test_results['sex'] = {
            'chi2_stat': chi2_stat,
            'p_value': chi2_pval
        }
        
        self.test_results = test_results
        return test_results
    
    @staticmethod
    def format_p(p):
        """格式化p值"""
        return "<0.001" if p < 0.001 else f"{p:.4f}"
    
    @staticmethod
    def set_cell_border(cell):
        """设置单元格边框"""
        tcPr = cell._element.get_or_add_tcPr()
        tcBorders = OxmlElement('w:tcBorders')
        for edge in ('top', 'left', 'bottom', 'right'):
            border = OxmlElement(f'w:{edge}')
            border.set(qn('w:val'), 'single')
            border.set(qn('w:sz'), '12')
            border.set(qn('w:space'), '0')
            border.set(qn('w:color'), '000000')
            tcBorders.append(border)
        tcPr.append(tcBorders)
    
    def generate_word_table(self, output_path):
        """生成Word表格"""
        doc = Document()
        
        # 标题
        title = doc.add_heading('表1  受试者基线人口学特征', level=1)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # 获取组别
        groups = sorted(list(self.results.keys()))
        g1_name, g2_name = groups[0], groups[1] if len(groups) > 1 else groups[0]
        g1_n = self.results[g1_name]['total']
        g2_n = self.results[g2_name]['total']
        
        # 创建表格
        table = doc.add_table(rows=1, cols=5)
        table.style = 'Table Grid'
        
        # 表头
        hdr = table.rows[0].cells
        hdr[0].text = '指标'
        hdr[1].text = f'试验组\n(N={g1_n})'
        hdr[2].text = f'对照组\n(N={g2_n})'
        hdr[3].text = '统计量'
        hdr[4].text = 'P值'
        
        for cell in hdr:
            self.set_cell_border(cell)
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in p.runs:
                    run.font.bold = True
                    run.font.size = Pt(11)
        
        # 年龄行
        row = table.add_row().cells
        row[0].text = '年龄（岁）'
        
        ag1 = self.results[g1_name]['age']
        ag2 = self.results[g2_name]['age']
        
        row[1].text = f"{ag1['n']}\n{ag1['mean']:.1f}±{ag1['std']:.1f}\n{ag1['median']:.0f} ({ag1['q1']:.0f}, {ag1['q3']:.0f})\n{ag1['min']:.0f}, {ag1['max']:.0f}"
        row[2].text = f"{ag2['n']}\n{ag2['mean']:.1f}±{ag2['std']:.1f}\n{ag2['median']:.0f} ({ag2['q1']:.0f}, {ag2['q3']:.0f})\n{ag2['min']:.0f}, {ag2['max']:.0f}"
        
        if 'age' in self.test_results:
            row[3].text = f"t={self.test_results['age']['t_stat']:.3f}"
            row[4].text = self.format_p(self.test_results['age']['p_value'])
        
        for i in range(5):
            self.set_cell_border(row[i])
            for p in row[i].paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # 性别行
        row = table.add_row().cells
        row[0].text = '性别，n(%)'
        
        sx1 = self.results[g1_name]['sex']
        sx2 = self.results[g2_name]['sex']
        
        row[1].text = f"女: {sx1[0]['count']} ({sx1[0]['percentage']:.1f}%)\n男: {sx1[1]['count']} ({sx1[1]['percentage']:.1f}%)"
        row[2].text = f"女: {sx2[0]['count']} ({sx2[0]['percentage']:.1f}%)\n男: {sx2[1]['count']} ({sx2[1]['percentage']:.1f}%)"
        
        if 'sex' in self.test_results:
            row[3].text = f"χ²={self.test_results['sex']['chi2_stat']:.3f}"
            row[4].text = self.format_p(self.test_results['sex']['p_value'])
        
        for i in range(5):
            self.set_cell_border(row[i])
            for p in row[i].paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # 列宽
        for row in table.rows:
            row.cells[0].width = Inches(1.5)
            row.cells[1].width = Inches(1.8)
            row.cells[2].width = Inches(1.8)
            row.cells[3].width = Inches(1.2)
            row.cells[4].width = Inches(1.0)
        
        # 说明
        doc.add_paragraph('')
        notes_title = doc.add_paragraph('表格说明：')
        notes_title.runs[0].font.bold = True
        
        notes = [
            '年龄数据以"例数、均数±标准差、中位数(Q1, Q3)、最小值, 最大值"表示；',
            '性别数据以"例数（百分比%）"表示；',
            '连续变量采用独立样本t检验，分类变量采用卡方检验（χ²）；',
            'P<0.05表示试验组与对照组间存在统计学差异。'
        ]
        
        for note in notes:
            p = doc.add_paragraph(note, style='List Number')
            p.paragraph_format.left_indent = Inches(0.25)
        
        doc.save(output_path)
        return output_path
    
    def print_summary(self):
        """打印统计摘要"""
        print("\n" + "="*60)
        print("描述统计与组间比较分析")
        print("="*60)
        
        for group, stats_data in self.results.items():
            print(f"\n【{group}】")
            ag = stats_data['age']
            print(f"  年龄 (N={ag['n']}): {ag['mean']:.1f}±{ag['std']:.1f} [{ag['min']:.0f}, {ag['max']:.0f}]")
            print(f"  性别: 女={stats_data['sex'][0]['count']}例({stats_data['sex'][0]['percentage']:.1f}%), 男={stats_data['sex'][1]['count']}例({stats_data['sex'][1]['percentage']:.1f}%)")
        
        print("\n【统计检验结果】")
        if 'age' in self.test_results:
            p = self.format_p(self.test_results['age']['p_value'])
            print(f"  年龄t检验: t={self.test_results['age']['t_stat']:.3f}, p={p}")
        
        if 'sex' in self.test_results:
            p = self.format_p(self.test_results['sex']['p_value'])
            print(f"  性别卡方检验: χ²={self.test_results['sex']['chi2_stat']:.3f}, p={p}")
        
        print("\n" + "="*60)

def main():
    file_path = '/home/chromeuser/testproj/isreal/adsl.sav'
    
    # 创建分析对象
    analysis = DescriptiveStats(file_path)
    
    # 读取数据
    if not analysis.read_data():
        return
    
    print(f"✓ 数据读取成功，共{len(analysis.df)}例受试者")
    print(f"✓ 组别分布: {dict(analysis.df['trta'].value_counts())}")
    
    # 计算统计
    analysis.calculate_stats()
    
    # 执行检验
    analysis.perform_tests()
    
    # 打印摘要
    analysis.print_summary()
    
    # 生成Word表格
    output_path = '/home/chromeuser/testproj/isreal/FDA_基线特征统计表_最终版.docx'
    result_path = analysis.generate_word_table(output_path)
    print(f"\n✓ Word文档已保存: {result_path}")

if __name__ == '__main__':
    main()
