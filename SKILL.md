---
name: csv-excel-sav-xpt-analyzer
description: CSV/Excel/sav/xpt-文件是临床试验数据描述性统计分析生成表格工具。支持读取CSV和Excel文件，按干预组别分组计算数值型变量的描述性统计（例数、均值、标准差、最大值、最小值、p25分位数、p75分位数等）和分类型变量的频数（百分比%）分析，变量属性定量指标计算组间t检验统计量与P值，定性指标计算Fisher组间P值。按编号要求生成多种格式的分析表格（wtf, doc,docx）。当需要分析表格数据、快速了解数据分布、检查数据质量或生成数据分析报告时使用。
---

# CSV/Excel数据分析Skill

## 概述、

CSV/Excel数据分析Skill提供完整的表格数据分析功能，支持CSV和Excel文件格式，自动识别数值型和分类型变量，计算完整的描述性统计指标，并生成专业的三线表格。

**何时使用此Skill：**
- 分析临床试验或临床研究数据时的数据
- 快速了解数据集的基本统计特征
- 检查数据质量和缺失值情况
- 为决策提供数据支持
- 生成数据分析报告

## 快速开始

### 基本用法

**分析CSV文件：**
```
分析我的销售数据：python scripts/analyze_data.py sales.csv
```

**分析Excel文件：**
```
查看客户数据表：python scripts/analyze_data.py customer_data.xlsx
```

**指定输出格式：**
```python
# JSON格式（程序化处理）
python scripts/analyze_data.py data.csv json

# 表格格式（命令行美化输出）
python scripts/analyze_data.py data.xlsx table

# 文本格式（详细报告，默认）
python scripts/analyze_data.py data.csv text
```

### 典型用例

**用例1：销售数据分析**
- 用户输入："分析sales.csv文件，计算各产品的平均销售额、标准差和分布情况"
- 输出：包含销售额的均值、中位数、标准差、分位数的详细统计报告

**用例2：客户数据概览**
- 用户输入："查看customer_data.xlsx中客户年龄和收入的分布"
- 输出：年龄和收入列的描述性统计，包括集中趋势和离散程度

**用例3：数据质量检查**
- 用户输入："检查survey_data.csv中各列的缺失值情况"
- 输出：各列的缺失值数量和百分比，数据完整性评估

## 核心功能

### 1. 数值型变量分析

自动识别并分析数值型列，计算以下指标：

- **计数 (N)**：非缺失值的数量
- **均值 (mean)**：算术平均值
- **标准差 (std)**：数据离散程度
- **最小值 (min)**：数据范围下限
- **25%分位数**：四分位数下界
- **中位数 (median)**：数据中心位置
- **75%分位数**：四分位数上界
- **最大值 (max)**：数据范围上限


**示例输出：**
```
列: age
  计数: 950
  均值: 35.4567
  标准差: 12.3456
  最小值: 18
  25%分位数: 25
  中位数: 32
  75%分位数: 45
  最大值: 65
  缺失值: 50 (5.00%)
```

### 2. 分类型变量分析

自动识别并分析分类型列（包括文本、类别等），计算以下指标：


- **频次统计**：各值的出现次数
- **占比计算**：各值的百分比


**示例输出：**
```
列: gender
 
 Female (520, 52.0%)
 male   (450, 45.0%)
    Female: 520
    Male: 450
```

### 3. 数据概览

提供数据集的整体信息：

- 总行数和总列数
- 数值型列数和分类型列数
- 内存使用量（MB）
- 列名列表

### 4. 多格式输出

支持三种输出格式：

**文本格式 (text) - 默认**
- 人类可读的详细报告
- 适合快速查看和分析
- 终端环境优化显示

<!-- **JSON格式 (json)**
- 结构化数据输出
- 适合程序化处理
- 便于API集成和进一步分析 -->

**表格格式 (table)**
- 紧凑的表格视图
- 命令行工具美化输出
- 信息密度高

## 使用方法

### 命令行调用

```bash
# 基本分析
python scripts/analyze_data.py <文件路径>

# 指定输出格式
python scripts/analyze_data.py <文件路径> <格式>
# 格式选项: text, json, table

# 示例
python scripts/analyze_data.py sales.csv text
python scripts/analyze_data.py customers.xlsx json
python scripts/analyze_data.py survey_data.csv table
```

### Python脚本调用

```python
from pathlib import Path
import sys
sys.path.append('scripts')

# 导入分析模块
from analyze_data import analyze_file

# 分析数据文件
report = analyze_file('data.csv', output_format='text')
print(report)

# 获取JSON格式结果
json_results = analyze_file('data.xlsx', output_format='json')
```

### 自定义分析

```python
import pandas as pd
from scripts.analyze_data import (
    analyze_numerical_columns,
    analyze_categorical_columns,
    get_data_overview,
    format_analysis_report
)

# 读取数据
df = pd.read_csv('data.csv')

# 数据概览
overview = get_data_overview(df)

# 分析特定列
numerical_results = analyze_numerical_columns(df, columns=['age', 'income'])
categorical_results = analyze_categorical_columns(df, columns=['gender'])

# 汇总并格式化
results = {
    'overview': overview,
    'numerical': numerical_results,
    'categorical': categorical_results
}

report = format_analysis_report(results, output_format='text')
```

## 资源说明

### scripts/analyze_data.py
核心分析脚本，包含以下函数：
- `read_data_file()`: 读取CSV/Excel文件
- `analyze_numerical_columns()`: 数值列统计
- `analyze_categorical_columns()`: 分类型列统计
- `get_data_overview()`: 数据概览
- `format_analysis_report()`: 格式化输出
- `analyze_file()`: 完整分析流程

**依赖：** pandas, numpy, openpyxl

### references/statistics_guide.md
描述性统计指标完整指南，包含：
- 各种统计指标的定义、公式和用途
- 集中趋势指标（均值、中位数）
- 离散程度指标（标准差、分位数）
- 数据质量评估方法
- 常见分析场景和注意事项

### references/output_formats.md
输出格式详细说明，包含：
- 三种输出格式的特点和使用场景
- 格式示例和代码演示
- 选择输出格式的决策指南
- 高级用法和自定义方法

### assets/report_template.html
HTML报告模板，用于生成美观的网页报告，包含：
- 响应式设计，支持移动端
- 交互式表格展示
- 数据可视化元素
- 打印友好样式

## 数据质量检查

### 缺失值风险评估

- **低风险** (< 5%)：数据质量良好，可直接分析
- **中等风险** (5-20%)：需要注意，可能需要缺失值处理
- **高风险** (> 20%)：数据质量问题严重，建议检查数据源

### 异常值检测

关注以下情况：
- 标准差异常大（数据极度分散）
- 最小值/最大值明显偏离
- 存在不可能的数值（如负数年龄）

### 数据类型识别

自动识别：
- **数值型**：int, float等数字类型
- **分类型**：string, object, category等非数字类型

**注意：** 数字编码的分类变量（如性别编码为1/2）需要手动指定或转换

## 扩展用法

### 分析特定列

```python
# 只分析指定列
numerical = analyze_numerical_columns(df, columns=['age', 'income', 'score'])
categorical = analyze_categorical_columns(df, columns=['city', 'gender'])
```

### 组合分析结果

```python
# 构建自定义分析报告
results = {
    'file_info': {'file_path': 'data.csv'},
    'overview': get_data_overview(df),
    'numerical': analyze_numerical_columns(df),
    'categorical': analyze_categorical_columns(df)
}

# 输出到文件
with open('analysis_report.txt', 'w', encoding='utf-8') as f:
    f.write(format_analysis_report(results, 'text'))
```

### 批量处理

```python
import glob

# 批量分析多个文件
csv_files = glob.glob('*.csv')
for file in csv_files:
    print(f"\n分析文件: {file}")
    report = analyze_file(file, 'text')
    print(report)
```

## 注意事项

1. **文件编码**：CSV文件默认使用UTF-8编码，其他编码可能需要调整
2. **大文件处理**：对于超大文件（>100MB），建议先采样或分块处理
3. **内存使用**：大量数据可能消耗较多内存，注意系统资源
4. **数据类型**：确保列的数据类型正确，混合类型可能导致分析错误
5. **缺失值处理**：根据业务需求选择合适的缺失值处理策略

## 故障排除

**问题：无法读取Excel文件**
- 解决方案：安装openpyxl (`pip install openpyxl`)

**问题：中文列名显示异常**
- 解决方案：确保CSV文件使用UTF-8编码

**问题：数值分析结果为NaN**
- 解决方案：检查列是否为真正的数值类型，使用`pd.to_numeric()`转换

**问题：内存不足**
- 解决方案：分块读取大文件或使用`dtype`参数指定数据类型

## 相关资源

- **statistics_guide.md**: 统计指标详细说明
- **output_formats.md**: 输出格式指南
- **report_template.html**: HTML报告模板
- pandas官方文档: https://pandas.pydata.org/docs/
- numpy统计函数: https://numpy.org/doc/stable/reference/routines.statistics.html
