# 输出格式说明

数据分析skill支持多种输出格式,默认table格式，满足不同场景的需求。

##  表格 (table) - 默认

适合快速查看和终端显示，提供详细的分析结果。

### 特点
表格输出
```
表 4 两组人口和基线计数资料情况及比较 (FAS)  

<table><tr><td>变量</td><td>说明</td><td>对照组(N=76)</td><td>试验组(N=153)</td><td>合计(N=229)</td><td>统计量</td><td>P值</td><td>统计方法</td></tr><tr><td>年龄周岁</td><td></td><td></td><td></td><td></td><td>0.379</td><td>0.704</td><td>秩和检验</td></tr><tr><td></td><td>N(NMISS)</td><td>76(0)</td><td>153(0)</td><td>229(0)</td><td>.</td><td>.</td><td></td></tr><tr><td></td><td>平均数(标准差)</td><td>31.07(8.73)</td><td>29.63(7.03)</td><td>30.11(7.64)</td><td>.</td><td>.</td><td></td></tr><tr><td></td><td>P25--P75</td><td>24.0--35.5</td><td>25.0--33.0</td><td>25.0--33.0</td><td>.</td><td>.</td><td></td></tr><tr><td></td><td>中位数</td><td>27.0</td><td>27.0</td><td>27.0</td><td>.</td><td>.</td><td></td></tr><tr><td></td><td>最小--最大值</td><td>22.0--55.0</td><td>20.0--60.0</td><td>20.0--60.0</td><td>.</td><td>.</td><td></td></tr><tr><td>身高cm</td><td></td><td></td><td></td><td></td><td>0.167</td><td>0.868</td><td>t检验</td></tr><tr><td></td><td>N(NMISS)</td><td>76(0)</td><td>153(0)</td><td>229(0)</td><td>.</td><td>.</td><td></td></tr><tr><td></td><td>平均数(标准差)</td><td>162.14(6.65)</td><td>161.99(6.39)</td><td>162.04(6.46)</td><td>.</td><td>.</td><td></td></tr><tr><td></td><td>P25--P75</td><td>158.00--165.50</td><td>158.00--165.00</td><td>158.00--165.00</td><td>.</td><td>.</td><td></td></tr><tr><td></td><td>中位数</td><td>161.00</td><td>161.00</td><td>161.00</td><td>.</td><td>.</td><td></td></tr><tr><td></td><td>最小--最大值</td><td>152.00--187.00</td><td>150.00--186.00</td><td>150.00--187.00</td><td>.</td><td>.</td><td></td></tr><tr><td>体重kg</td><td></td><td></td><td></td><td></td><td>0.518</td><td>0.605</td><td>t检验</td></tr><tr><td></td><td>N(NMISS)</td><td>76(0)</td><td>153(0)</td><td>229(0)</td><td>.</td><td>.</td><td></td></tr><tr><td></td><td>平均数(标准差)</td><td>56.49(9.20)</td><td>55.85(8.48)</td><td>56.06(8.71)</td><td>.</td><td>.</td><td></td></tr><tr><td rowspan="4">性别</td><td>P25--P75</td><td>51.00--60.00</td><td>50.00--60.00</td><td>50.00--60.00</td><td>.</td><td>.</td><td></td></tr><tr><td>中位数</td><td>54.50</td><td>55.00</td><td>55.00</td><td>.</td><td>.</td><td colspan="1"></td></tr><tr><td>最小--最大值</td><td>40.00--86.00</td><td>41.00--95.00</td><td>40.00--95.00</td><td>.</td><td>.</td><td colspan="1"></td></tr><tr><td></td><td></td><td></td><td></td><td>0.000</td><td>0.989</td><td colspan="1">卡方</td></tr><tr><td rowspan="5">汉族</td><td>男(%)</td><td>6(7.9%)</td><td>12(7.8%)</td><td>18(7.9%)</td><td>.</td><td>.</td><td></td></tr><tr><td>女(%)</td><td>70(92.1%)</td><td>141(92.2%)</td><td>211(92.1%)</td><td>.</td><td>.</td><td colspan="1"></td></tr><tr><td></td><td></td><td></td><td></td><td>.</td><td>0.332</td><td colspan="1">FISHER</td></tr><tr><td>汉族(%)</td><td>75(98.7%)</td><td>153(100.0%)</td><td>228(99.6%)</td><td>.</td><td>.</td><td colspan="1"></td></tr><tr><td>其他(%)</td><td>1(1.3%)</td><td>0(0.0%)</td><td>1(0.4%)</td><td>.</td><td>.</td><td colspan="1"></td></tr><tr><td rowspan="3">过敏史</td><td></td><td></td><td></td><td></td><td>1.600</td><td>0.206</td><td>卡方</td></tr><tr><td>有(%)</td><td>1(1.3%)</td><td>7(4.6%)</td><td>8(3.5%)</td><td>.</td><td>.</td><td colspan="1"></td></tr><tr><td>无(%)</td><td>75(98.7%)</td><td>146(95.4%)</td><td>221(96.5%)</td><td>.</td><td>.</td><td colspan="1"></td></tr><tr><td rowspan="3">手术史</td><td></td><td></td><td></td><td></td><td></td><td></td><td></td></tr><tr><td>无(%)</td><td>76(100.0%)</td><td>153(100.0%)</td><td>229(100.0%)</td><td>.</td><td>.</td><td colspan="1"></td></tr><tr><td></td><td></td><td></td><td></td><td>0.532</td><td>0.466</td><td colspan="1">卡方</td></tr><tr><td rowspan="2">既往病史</td><td></td><td></td><td></td><td></td><td></td><td></td><td></td></tr><tr><td>有(%)</td><td>17(22.4%)</td><td>28(18.3%)</td><td>45(19.7%)</td><td>.</td><td>.</td><td colspan="1"></td></tr><tr><td></td><td>无(%)</td><td>59(77.6%)</td><td>125(81.7%)</td><td>184(80.3%)</td><td>.</td><td></td><td></td></tr></table>

筛选期生命体征两组间比较，差异均无统计学意义（P均>0.05）。

表5 访视1生命体征【筛选期】  

<table><tr><td>指标</td><td></td><td>试验组 (N=153)</td><td>对照组 (N=76)</td><td>合计(N=229)</td><td>统计量</td><td>P值</td><td>统计方法</td></tr><tr><td rowspan="5">静息心率</td><td>N (Missing)</td><td>153(0)</td><td>76(0)</td><td>229(0)</td><td>1.160.124</td><td>秩和检验</td><td></td></tr><tr><td>平均数(标准差)</td><td>78.62(6.81)</td><td>79.86(6.80)</td><td>79.03(6.82)</td><td></td><td></td><td></td></tr><tr><td>P25--P75</td><td>75.00--83.00</td><td>75.00--84.00</td><td>75.00--83.00</td><td></td><td></td><td></td></tr><tr><td>中位数</td><td>78.00</td><td>80.00</td><td>79.00</td><td></td><td></td><td></td></tr><tr><td>最小--最大值</td><td>61.00--95.00</td><td>61.00--98.00</td><td>61.00--98.00</td><td></td><td></td><td></td></tr><tr><td rowspan="6">呼吸</td><td rowspan="2">N (Missing)</td><td>152(1)</td><td>76(0)</td><td>228(1)</td><td>-</td><td>0.217</td><td>秩和检验</td></tr><tr><td></td><td></td><td></td><td>0.78</td><td></td><td></td></tr><tr><td>平均数(标准差)</td><td>18.18(0.40)</td><td>18.13(0.34)</td><td>18.16(0.38)</td><td></td><td></td><td></td></tr><tr><td>P25--P75</td><td>18.00--18.00</td><td>18.00--18.00</td><td>18.00--18.00</td><td></td><td></td><td></td></tr><tr><td>中位数</td><td>18.00</td><td>18.00</td><td>18.00</td><td></td><td></td><td></td></tr><tr><td>最小--最大值</td><td>18.00--20.00</td><td>18.00--19.00</td><td>18.00--20.00</td><td></td><td></td><td></td></tr><tr><td rowspan="4">体温</td><td rowspan="2">N (Missing)</td><td>153(0)</td><td>76(0)</td><td>229(0)</td><td>-</td><td>0.485</td><td>秩和检验</td></tr><tr><td></td><td></td><td></td><td>0.04</td><td></td><td></td></tr><tr><td>平均数(标准差)</td><td>36.36(0.22)</td><td>36.35(0.21)</td><td>36.36(0.21)</td><td></td><td></td><td></td></tr><tr><td>P25--P75</td><td>36.20--36.50</td><td>36.20--36.50</td><td>36.20--36.50</td><td></td><td></td><td></td></tr></table>

<table><tr><td>指标</td><td></td><td>试验组 (N=153)</td><td>对照组 (N=76)</td><td colspan="2">统计 合计(N=229)量 P值 统计方法</td></tr><tr><td></td><td>中位数</td><td>36.40</td><td>36.30</td><td>36.30</td><td></td></tr><tr><td></td><td>最小--最大 值</td><td>36.00--36.90</td><td>36.00--36.80</td><td>36.00--36.90</td><td></td></tr><tr><td>血压(收缩 压)</td><td>N (Missing)</td><td>153(0)</td><td>76(0)</td><td>229(0)</td><td>1.190.117秩和检验</td></tr><tr><td></td><td>平均数(标 准差)</td><td>110.47(8.22)</td><td>111.67(8.89)</td><td>110.87(8.45)</td><td></td></tr><tr><td></td><td>P25--P75</td><td>105.00--</td><td>105.00--</td><td>105.00--</td><td></td></tr><tr><td></td><td></td><td>116.00</td><td>119.00</td><td>117.00</td><td></td></tr><tr><td></td><td>中位数</td><td>111.00</td><td>113.50</td><td>112.00</td><td></td></tr><tr><td></td><td>最小--最大 值</td><td>90.00--</td><td>93.00--</td><td>90.00--</td><td></td></tr><tr><td></td><td></td><td>132.00</td><td>135.00</td><td>135.00</td><td></td></tr><tr><td>血压(舒张 压)</td><td>N (Missing)</td><td>153(0)</td><td>76(0)</td><td>229(0)</td><td>1.040.148秩和检验</td></tr><tr><td></td><td>平均数(标 准差)</td><td>73.17(7.04)</td><td>73.78(6.51)</td><td>73.37(6.86)</td><td></td></tr><tr><td></td><td>P25--P75</td><td>69.00--77.00</td><td>69.50--78.00</td><td>69.00--78.00</td><td></td></tr><tr><td></td><td>中位数</td><td>72.00</td><td>75.00</td><td>74.00</td><td></td></tr><tr><td></td><td>最小--最大 值</td><td>55.00--92.00</td><td>60.00--88.00</td><td>55.00--92.00</td><td></td></tr></table>

表 22 总不良事件发生率 (按是否手术相关分层)  

<table><tr><td>-</td><td>对照组
(N=76)</td><td>试验组
(N=153)</td><td>Total
(N=229)</td><td>p-value</td></tr><tr><td>所有事件</td><td>19 (25.0) 33</td><td>152 (99.3) 1051</td><td>171 (74.7) 1084</td><td>&lt;0.001^</td></tr><tr><td>肯定有关</td><td>0 (0.0) 0</td><td>152 (99.3) 969</td><td>152 (66.4) 969</td><td>&lt;0.001^</td></tr><tr><td>无关</td><td>19 (25.0) 33</td><td>47 (30.7) 73</td><td>66 (28.8) 106</td><td>0.439^</td></tr><tr><td>可能有关</td><td>0 (0.0) 0</td><td>5 (3.3) 8</td><td>5 (2.2) 8</td><td>0.173^</td></tr><tr><td>很可能有关</td><td>0 (0.0) 0</td><td>1 (0.7) 1</td><td>1 (0.4) 1</td><td>&gt;0.999^</td></tr></table>

注：同一受试者可发生多个不良事件^FISHER


## 选择输出格式的指南


### 使用表格格式 (table) 当：
- ✅ 命令行工具显示
- ✅ 紧凑视图
- ✅ 快速比较多个列
- ✅ 终端美化输出

## 高级用法

### 指定特定列分析
```python
# 只分析指定的数值列
numerical_results = analyze_numerical_columns(df, columns=['age', 'income'])

# 只分析指定的分类型列
categorical_results = analyze_categorical_columns(df, columns=['gender', 'city'])
```

### 组合分析结果
```python
results = {
    'overview': get_data_overview(df),
    'numerical': analyze_numerical_columns(df),
    'categorical': analyze_categorical_columns(df)
}

# 按需格式化输出
formatted_report = format_analysis_report(results, output_format='text')
```

### 自定义分析
可以基于这些输出格式构建自定义的分析工作流，例如：
- 生成交互式报告
- 创建可视化图表
- 导出到数据库
- 构建仪表板
