# `tfl_macros/` — 临床试验统计分析报告可重复运行（Idempotent）SAS 宏程序库

本目录包含经过幂等性（Idempotency）、跨版本兼容性与边界数据防御性审核加固的临床试验常规统计分析报告（TFL）核心 SAS 宏程序。

## 目录文件清单

| 文件名 | 宏名称 | 功能说明 |
| :--- | :--- | :--- |
| [`m_get_bign.sas`](./m_get_bign.sas) | `%m_get_bign` | 计算各组唯一受试者数（Big N），自动去除前导空格并写入全局变量 `&N_CTL`、`&N_TRT`、`&N_TOT` |
| [`m_cont_stat.sas`](./m_cont_stat.sas) | `%m_cont_stat` | 定量指标通用描述统计（`N(NMISS)`、`平均数(标准差)`、`P25--P75`、`中位数`、`最小--最大值`）及组间比较（自动按方差齐性选择 Equal/Satterthwaite `t检验`、`秩和检验`、`方差分析`） |
| [`m_cat_stat.sas`](./m_cat_stat.sas) | `%m_cat_stat` | 定性/等级指标频数百分比 `n(xx.x%)` 及组间比较（`卡方`、`FISHER`、`CMH`），内置单水平变量（如 100% 无）与零计数列防崩保护 |
| [`m_tbl_stack.sas`](./m_tbl_stack.sas) | `%m_tbl_stack` | 多变量（定量 `C` + 定性 `Q`）循环调用与纵向拼接宏，适用于人口学基线表（表4）、生命体征表（表5/表18-21）等 |
| [`m_tbl_disp.sas`](./m_tbl_disp.sas) | `%m_tbl_disp` | 受试者各中心入组分布、分析人群（FAS/PPS/SS）汇总及脱落剔除比较（表3） |
| [`m_eff_rate_cmh.sas`](./m_eff_rate_cmh.sas) | `%m_eff_rate_cmh` | 二分类疗效终点有效率、率差（强制锁定 `试验组 - 对照组` 方向）95% Wald/Exact CI 非劣效判定、中心分层 CMH 与 Breslow-Day 一致性检验（表11-13） |
| [`m_eff_ancova_mmrm.sas`](./m_eff_ancova_mmrm.sas) | `%m_eff_ancova_mmrm` | 连续型疗效终点协方差分析（ANCOVA，`PROC GLM` Type III SS + OM LSMEANS）与重复测量混合效应模型（MMRM，`PROC MIXED` KR + UN） |
| [`m_ae_summary.sas`](./m_ae_summary.sas) | `%m_ae_summary` | 不良事件受试者例数、发生率、事件例次数 `n (xx.x) 例次` 汇总及逐行 2×2 Fisher 精确检验（表22-30 & ICH E3 14-5） |
| [`m_lab_shift.sas`](./m_lab_shift.sas) | `%m_lab_shift` | 实验室检查疗前（基线）与疗后临床意义判断 4×4 完整网格移位表（表31-36 & ICH E3 14-6） |
| [`m_rtf_out.sas`](./m_rtf_out.sas) | `%m_rtf_out` | 基于 `ODS RTF` 与 `PROC REPORT` 的标准临床三线表输出宏 |
| [`master_tfl_driver.sas`](./master_tfl_driver.sas) | — | 串联表3～表36及日志审计 `%CheckLog` 的一键主控调用脚本 |

## 快速使用方法

在 SAS 会话或批处理脚本顶部挂载 `tfl_macros`、`sasmacros` 与 `sas-macros`：

```sas
filename mac_tfl  "/home/antigravity/jimruning/stats/tfl_macros";
filename mac_swen "/home/antigravity/jimruning/sasmacros";
filename mac_util "/home/antigravity/jimruning/sas-macros";
options validvarname=upcase nodate nonumber mprint mautosource
        sasautos=(mac_tfl mac_swen mac_util sasautos);
```
