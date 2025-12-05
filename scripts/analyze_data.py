#!/usr/bin/env python3
"""
CSV/Excel数据分析脚本
功能：读取CSV/Excel文件，计算描述性统计指标
"""

import pandas as pd
import numpy as np
import json
from pathlib import Path
from typing import Dict, List, Tuple, Optional


def read_data_file(file_path: str) -> Tuple[pd.DataFrame, str]:
    """
    读取CSV或Excel文件

    Args:
        file_path: 文件路径

    Returns:
        (DataFrame, file_type): 数据和文件类型
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"文件不存在: {file_path}")

    file_type = file_path.suffix.lower()

    try:
        if file_type == '.csv':
            df = pd.read_csv(file_path, encoding='utf-8')
        elif file_type in ['.xlsx', '.xls']:
            df = pd.read_excel(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {file_type}")

        return df, file_type

    except Exception as e:
        raise Exception(f"读取文件失败: {str(e)}")


def analyze_numerical_columns(df: pd.DataFrame, columns: Optional[List[str]] = None) -> Dict:
    """
    分析数值型列的描述性统计

    Args:
        df: DataFrame
        columns: 指定列名，如果为None则分析所有数值列

    Returns:
        统计结果字典
    """
    if columns is None:
        numerical_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    else:
        numerical_cols = [col for col in columns if col in df.columns and pd.api.types.is_numeric_dtype(df[col])]

    if not numerical_cols:
        return {"message": "没有找到数值型列"}

    results = {}

    for col in numerical_cols:
        data = df[col].dropna()

        if len(data) == 0:
            continue

        stats = {
            "count": len(data),
            "mean": float(data.mean()) if len(data) > 0 else None,
            "std": float(data.std()) if len(data) > 1 else None,
            "min": float(data.min()),
            "max": float(data.max()),
            "q25": float(data.quantile(0.25)),
            "median": float(data.median()),
            "q75": float(data.quantile(0.75)),
            "missing": int(df[col].isna().sum()),
            "missing_percent": float(df[col].isna().sum() / len(df) * 100)
        }

        results[col] = stats

    return results


def analyze_categorical_columns(df: pd.DataFrame, columns: Optional[List[str]] = None) -> Dict:
    """
    分析分类型列的统计信息

    Args:
        df: DataFrame
        columns: 指定列名，如果为None则分析所有分类型列

    Returns:
        统计结果字典
    """
    if columns is None:
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
    else:
        categorical_cols = [col for col in columns if col in df.columns and not pd.api.types.is_numeric_dtype(df[col])]

    if not categorical_cols:
        return {"message": "没有找到分类型列"}

    results = {}

    for col in categorical_cols:
        data = df[col].dropna()

        if len(data) == 0:
            continue

        value_counts = data.value_counts()

        results[col] = {
            "unique_count": int(data.nunique()),
            "top_value": str(value_counts.index[0]) if len(value_counts) > 0 else None,
            "top_count": int(value_counts.iloc[0]) if len(value_counts) > 0 else 0,
            "top_percent": float(value_counts.iloc[0] / len(data) * 100) if len(value_counts) > 0 else 0,
            "missing": int(df[col].isna().sum()),
            "missing_percent": float(df[col].isna().sum() / len(df) * 100),
            "value_counts": {str(k): int(v) for k, v in value_counts.head(10).items()}
        }

    return results


def get_data_overview(df: pd.DataFrame) -> Dict:
    """
    获取数据概览

    Args:
        df: DataFrame

    Returns:
        数据概览字典
    """
    return {
        "total_rows": len(df),
        "total_columns": len(df.columns),
        "numerical_columns": len(df.select_dtypes(include=[np.number]).columns),
        "categorical_columns": len(df.select_dtypes(include=['object', 'category']).columns),
        "memory_usage_mb": round(df.memory_usage(deep=True).sum() / 1024 / 1024, 2),
        "columns": df.columns.tolist()
    }


def format_analysis_report(analysis_results: Dict, output_format: str = "text") -> str:
    """
    格式化分析报告

    Args:
        analysis_results: 分析结果
        output_format: 输出格式 (text, json, table)

    Returns:
        格式化的报告
    """
    if output_format == "json":
        return json.dumps(analysis_results, indent=2, ensure_ascii=False)

    elif output_format == "table":
        # 表格格式用于CLI显示
        lines = []
        lines.append("=" * 80)
        lines.append(f"数据分析报告")
        lines.append("=" * 80)
        lines.append("")

        if "overview" in analysis_results:
            ov = analysis_results["overview"]
            lines.append("【数据概览】")
            lines.append(f"  总行数: {ov['total_rows']}")
            lines.append(f"  总列数: {ov['total_columns']}")
            lines.append(f"  数值列数: {ov['numerical_columns']}")
            lines.append(f"  分类型列数: {ov['categorical_columns']}")
            lines.append(f"  内存使用: {ov['memory_usage_mb']} MB")
            lines.append("")

        if "numerical" in analysis_results and analysis_results["numerical"]:
            lines.append("【数值型列统计】")
            for col, stats in analysis_results["numerical"].items():
                lines.append(f"\n  列: {col}")
                lines.append(f"    计数: {stats['count']}")
                lines.append(f"    均值: {stats['mean']:.4f}" if stats['mean'] is not None else "    均值: N/A")
                lines.append(f"    标准差: {stats['std']:.4f}" if stats['std'] is not None else "    标准差: N/A")
                lines.append(f"    最小值: {stats['min']}")
                lines.append(f"    25%分位数: {stats['q25']}")
                lines.append(f"    中位数: {stats['median']}")
                lines.append(f"    75%分位数: {stats['q75']}")
                lines.append(f"    最大值: {stats['max']}")
                lines.append(f"    缺失值: {stats['missing']} ({stats['missing_percent']:.2f}%)")

        if "categorical" in analysis_results and analysis_results["categorical"]:
            lines.append("\n【分类型列统计】")
            for col, stats in analysis_results["categorical"].items():
                lines.append(f"\n  列: {col}")
                lines.append(f"    唯一值数量: {stats['unique_count']}")
                lines.append(f"    最频繁值: {stats['top_value']} ({stats['top_count']}次, {stats['top_percent']:.2f}%)")
                lines.append(f"    缺失值: {stats['missing']} ({stats['missing_percent']:.2f}%)")
                lines.append(f"    前10个值分布:")
                for val, count in list(stats["value_counts"].items())[:5]:
                    lines.append(f"      {val}: {count}")

        return "\n".join(lines)

    else:  # text format
        return format_analysis_report(analysis_results, "table")


def analyze_file(file_path: str, output_format: str = "text", columns: Optional[List[str]] = None) -> str:
    """
    分析数据文件的完整流程

    Args:
        file_path: 文件路径
        output_format: 输出格式
        columns: 指定列名

    Returns:
        分析报告
    """
    try:
        # 读取数据
        df, file_type = read_data_file(file_path)

        # 数据概览
        overview = get_data_overview(df)

        # 数值列分析
        numerical = analyze_numerical_columns(df, columns)

        # 分类型列分析
        categorical = analyze_categorical_columns(df, columns)

        # 汇总结果
        results = {
            "file_info": {
                "file_path": file_path,
                "file_type": file_type
            },
            "overview": overview,
            "numerical": numerical,
            "categorical": categorical
        }

        # 格式化输出
        return format_analysis_report(results, output_format)

    except Exception as e:
        return f"分析失败: {str(e)}"


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("用法: python analyze_data.py <文件路径> [输出格式]")
        print("输出格式: text, json, table (默认: text)")
        sys.exit(1)

    file_path = sys.argv[1]
    output_format = sys.argv[2] if len(sys.argv) > 2 else "text"

    report = analyze_file(file_path, output_format)
    print(report)
