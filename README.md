# AI Quant Lab

基于 Tushare 数据源的量化分析实验室 — A股/港股 K线面板、多股对比、技术指标交互分析。

## 项目结构

```
ai-quant-lab/
├── index.html                          # 导航首页
├── README.md                           # 项目说明（本文件）
├── .gitignore
│
├── stock_data_spec.json                # 取数配置规范（股票列表、API参数、复权设置）
├── fetch_multi_stock_data.py           # 多股票批量取数脚本（A股+港股，支持复权）
├── stock_dashboard_template.html       # 个股面板 HTML 模板
├── stock_comparison_template.html      # 多股对比面板 HTML 模板
├── 多股对比面板.html                    # 生成的多股对比面板
│
├── data/                               # 股票日线数据（CSV + JSON）
│   ├── zhongxin_a_688981_data.csv      # 中芯国际 A股（720条/3年）
│   ├── zhongxin_hk_00981_data.csv      # 中芯国际 港股（245条）
│   ├── byd_002594_data.csv             # 比亚迪 A股
│   ├── changjiang_power_600900_data.csv # 长江电力 A股
│   └── *.json                          # 对应 JSON 格式
│
├── panels/                             # 生成的个股 HTML 面板
│   ├── 中芯国际_688981SH.html
│   ├── 中芯国际_00981HK.html
│   ├── 比亚迪_002594SZ.html
│   └── 长江电力_600900SH.html
│
└── task02_indicator_lab/               # 技术指标分析实验室
    ├── indicator_spec.json             # 指标规范定义（参数/公式/研判规则）
    ├── generate_notebook.py            # Notebook 生成脚本
    ├── generate_tool.py                # 交互工具生成脚本（CSV→JSON→HTML）
    ├── 技术指标分析.ipynb               # Jupyter Notebook 版指标分析
    └── 指标交互分析工具.html            # 交互式 HTML 工具（参数可调实时重绘）
```

## 功能模块

### 1. 数据获取（stock_data_spec.json + fetch_multi_stock_data.py）

通过 JSON spec 配置驱动批量取数，支持：
- **A股**：`daily` API + `adj_factor` 手动计算前复权/后复权
- **港股**：`hk_daily` API（不复权）/ `hk_daily_adj`（复权，需积分）
- **频率限制**：免费积分 1次/分钟，自动 65 秒等待重试
- **Fallback**：积分不足时降级为不复权数据

### 2. 可视化面板（panels/ + 多股对比面板.html）

- **个股面板**：K线图 + 成交量 + 涨跌幅，时间范围快速切换
- **对比面板**：多股归一化走势（基期=100），消除币种差异
- **技术栈**：ECharts 5，红涨绿跌（中国惯例），Apple-style 设计

### 3. 技术指标分析（task02_indicator_lab/）

四大技术指标的计算与可视化：

| 指标 | 默认参数 | 计算方法 |
|------|---------|---------|
| RSI | 周期14, 超买70, 超卖30 | Wilder 平滑 (α=1/N) |
| MACD | 快12, 慢26, 信号9 | 标准 EMA (α=2/(N+1)), 柱=2×(DIF-DEA) |
| 布林带 | 周期20, 标准差2倍 | 滚动均值 + 样本标准差 (ddof=1) |
| ATR | 周期14 | Wilder 平滑 |

- **Notebook 版**：pandas + matplotlib 实现的详细计算过程
- **交互工具版**：纯前端 JS 计算引擎，参数滑块实时调节，ECharts 动态重绘

## 快速开始

### 环境要求

- Python 3.8+
- 依赖：`requests`, `pandas`, `numpy`, `matplotlib`, `nbformat`

### 重新获取数据

```bash
# 1. 配置 Tushare Token
export TUSHARE_TOKEN=your_token_here

# 2. 运行取数脚本
python fetch_multi_stock_data.py
```

### 重新生成交互工具

```bash
cd task02_indicator_lab
python generate_tool.py
```

### 查看面板

直接用浏览器打开 `index.html` 即可访问所有面板和工具。

## 数据来源

[Tushare Pro](https://tushare.pro) — 免费金融数据接口

## 免责声明

本项目仅供学习和技术研究使用，不构成任何投资建议。数据可能存在延迟或错误，请勿用于实际交易决策。
