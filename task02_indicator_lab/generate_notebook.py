"""
生成技术指标分析 Jupyter Notebook

使用 nbformat 程序化生成 23 个 cell 的 notebook，
包含 RSI、MACD、布林带、ATR 四大技术指标的手动计算与可视化。

用法: python generate_notebook.py
输出: 技术指标分析.ipynb
"""
import nbformat as nbf
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_PATH = os.path.join(SCRIPT_DIR, "技术指标分析.ipynb")

nb = nbf.v4.new_notebook()
nb.metadata.kernelspec = {
    "display_name": "Python 3",
    "language": "python",
    "name": "python3"
}
nb.metadata.language_info = {
    "name": "python",
    "version": "3.13.0"
}

cells = []

# ============================================================
# Cell 0: 标题与概述
# ============================================================
cells.append(nbf.v4.new_markdown_cell("""# 中芯国际(00981.HK) 技术指标分析

本 Notebook 演示四大经典技术指标的手动计算与可视化：

1. **RSI** (相对强弱指标, 14日) — J. Welles Wilder Jr. (1978)
2. **MACD** (指数平滑异同移动平均线, 12/26/9) — Gerald Appel (1979)
3. **布林带** (Bollinger Bands, 20/2) — John Bollinger (1980)
4. **ATR** (平均真实波幅, 14日) — J. Welles Wilder Jr. (1978)

所有指标均使用 pandas/numpy 手动计算，不依赖 ta-lib 等第三方库，以体现教学价值。

> 数据来源：Tushare Pro · 仅供学习分析，不构成投资建议"""))

# ============================================================
# Cell 1: 导入依赖库 (markdown)
# ============================================================
cells.append(nbf.v4.new_markdown_cell("""## 1. 导入依赖库

加载 pandas、numpy、matplotlib，并配置中文字体和全局绘图风格。"""))

# ============================================================
# Cell 2: 导入与配置 (code)
# ============================================================
cells.append(nbf.v4.new_code_cell("""import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os

# 中文字体设置（Windows）
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei']
plt.rcParams['axes.unicode_minus'] = False

# 全局颜色常量（A股惯例：红涨绿跌）
UP_COLOR = '#e3302f'      # 红色 - 上涨
DOWN_COLOR = '#16a34a'    # 绿色 - 下跌
PRIMARY_COLOR = '#185FA5' # 蓝色 - 主指标线
ACCENT_COLOR = '#BA7517'  # 棕色 - 辅助
NEUTRAL_COLOR = '#333333' # 深灰 - 收盘价
GRID_COLOR = '#999999'    # 浅灰 - 网格/参考线

def set_date_xaxis(ax, dates, max_ticks=12):
    \"\"\"设置日期 X 轴标签（使用整数位置避免日期格式问题）\"\"\"
    n = len(dates)
    tick_step = max(n // max_ticks, 1)
    tick_positions = list(range(0, n, tick_step))
    tick_labels = [dates[i] for i in tick_positions]
    ax.set_xticks(tick_positions)
    ax.set_xticklabels(tick_labels, rotation=30, ha='right', fontsize=10)

print('依赖库导入完成')"""))

# ============================================================
# Cell 3: 加载数据 (markdown)
# ============================================================
cells.append(nbf.v4.new_markdown_cell("""## 2. 加载数据

从中芯国际港股 CSV 文件加载日线数据。数据由 `fetch_multi_stock_data.py` 通过 Tushare API 获取。"""))

# ============================================================
# Cell 4: 加载 CSV (code)
# ============================================================
cells.append(nbf.v4.new_code_cell("""# 加载数据（兼容从不同目录运行）
data_path = '../data/zhongxin_hk_00981_data.csv'
if not os.path.exists(data_path):
    data_path = 'data/zhongxin_hk_00981_data.csv'

df = pd.read_csv(data_path, encoding='utf-8-sig')

# 日期转换与排序
df['trade_date'] = pd.to_datetime(df['trade_date'])
df = df.sort_values('trade_date').reset_index(drop=True)

# 数值类型转换
for col in ['open', 'high', 'low', 'close', 'vol', 'amount', 'pct_chg']:
    df[col] = pd.to_numeric(df[col], errors='coerce')

print(f'数据加载完成: {len(df)} 条记录')
print(f'时间范围: {df["trade_date"].min().strftime("%Y-%m-%d")} ~ {df["trade_date"].max().strftime("%Y-%m-%d")}')"""))

# ============================================================
# Cell 5: 数据概览 (markdown)
# ============================================================
cells.append(nbf.v4.new_markdown_cell("""## 3. 数据概览与收盘价走势

查看数据结构、统计摘要，并绘制收盘价与成交量总览图。"""))

# ============================================================
# Cell 6: 统计摘要 (code)
# ============================================================
cells.append(nbf.v4.new_code_cell("""print('=== 前 5 行 ===')
print(df[['trade_date', 'open', 'high', 'low', 'close', 'vol']].head().to_string(index=False))
print(f'\\n=== 统计摘要 ===')
print(df[['close', 'vol', 'pct_chg']].describe().round(2))
print(f'\\n最新收盘价: {df["close"].iloc[-1]:.2f} HKD')
print(f'最高价: {df["high"].max():.2f} HKD')
print(f'最低价: {df["low"].min():.2f} HKD')"""))

# ============================================================
# Cell 7: 收盘价+成交量总览图 (code)
# ============================================================
cells.append(nbf.v4.new_code_cell("""fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(16, 8),
    gridspec_kw={'height_ratios': [3, 1]}, sharex=True)

dates = df['trade_date'].dt.strftime('%Y-%m-%d').tolist()

# 上图: 收盘价
ax1.plot(range(len(df)), df['close'].values, color=NEUTRAL_COLOR, linewidth=1.2)
ax1.set_title('中芯国际(00981.HK) 收盘价走势', fontsize=16, fontweight='bold', pad=15)
ax1.set_ylabel('价格 (HKD)', fontsize=12)
ax1.grid(axis='y', linestyle='--', alpha=0.3)

# 下图: 成交量柱状图(涨跌分色)
vol_colors = [UP_COLOR if df['pct_chg'].iloc[i] >= 0 else DOWN_COLOR for i in range(len(df))]
ax2.bar(range(len(df)), df['vol'].values, color=vol_colors, width=0.7)
ax2.set_ylabel('成交量', fontsize=12)
ax2.grid(axis='y', linestyle='--', alpha=0.3)

set_date_xaxis(ax2, dates)
plt.tight_layout()
plt.show()"""))

# ============================================================
# Cell 8: RSI 说明 (markdown)
# ============================================================
cells.append(nbf.v4.new_markdown_cell("""## 4. RSI 相对强弱指标 (14日)

**发明人**: J. Welles Wilder Jr. (1978年, 著作《New Concepts in Technical Trading Systems》)

**公式**:
1. `delta = close.diff()` — 逐日涨跌额
2. `gain = max(delta, 0)`, `loss = max(-delta, 0)` — 分离涨跌
3. `AvgGain = Wilder平滑(gain, 14)`, `AvgLoss = Wilder平滑(loss, 14)`
4. `RS = AvgGain / AvgLoss`
5. `RSI = 100 - 100 / (1 + RS)`

**Wilder 平滑**: `Avg = (prev_Avg * (period-1) + current) / period`，等价于 `ewm(alpha=1/period, adjust=False)`。
注意: Wilder 平滑的 alpha = 1/14 ≈ 0.0714，比标准 EMA 的 alpha = 2/15 ≈ 0.1333 更平缓。

**研判规则**:
- RSI > 70: 超买区，可能回调
- RSI < 30: 超卖区，可能反弹
- RSI = 50: 多空平衡线"""))

# ============================================================
# Cell 9: RSI 计算 (code)
# ============================================================
cells.append(nbf.v4.new_code_cell("""period = 14

# Step 1: 逐日涨跌额
delta = df['close'].diff()

# Step 2: 分离涨跌
gain = delta.where(delta > 0, 0)
loss = (-delta).where(delta < 0, 0)

# Step 3: Wilder 平滑 (alpha = 1/period)
avg_gain = gain.ewm(alpha=1/period, adjust=False).mean()
avg_loss = loss.ewm(alpha=1/period, adjust=False).mean()

# Step 4-5: RS 和 RSI
rs = avg_gain / avg_loss
rsi = 100 - 100 / (1 + rs)

# 处理 avg_loss=0 的情况 (RS=inf -> RSI=100, 已自动处理)
# 处理 avg_gain=avg_loss=0 的情况 (NaN -> 50)
rsi = rsi.fillna(50)

df['RSI'] = rsi

print('RSI 计算完成:')
print(f'  最新 RSI: {rsi.iloc[-1]:.2f}')
print(f'  RSI > 70 天数: {(rsi > 70).sum()} 天')
print(f'  RSI < 30 天数: {(rsi < 30).sum()} 天')
print(f'  RSI 均值: {rsi.mean():.2f}')"""))

# ============================================================
# Cell 10: RSI 可视化 (code)
# ============================================================
cells.append(nbf.v4.new_code_cell("""fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(16, 8),
    gridspec_kw={'height_ratios': [2, 1]}, sharex=True)

dates = df['trade_date'].dt.strftime('%Y-%m-%d').tolist()

# 上图: 收盘价
ax1.plot(range(len(df)), df['close'].values, color=NEUTRAL_COLOR, linewidth=1.2)
ax1.set_title('中芯国际(00981.HK) 收盘价', fontsize=14, fontweight='bold')
ax1.set_ylabel('价格 (HKD)', fontsize=12)
ax1.grid(axis='y', linestyle='--', alpha=0.3)

# 下图: RSI
ax2.plot(range(len(df)), df['RSI'].values, color=PRIMARY_COLOR, linewidth=1.2, label='RSI(14)')
ax2.axhline(y=70, color=UP_COLOR, linestyle='--', linewidth=0.8, alpha=0.7, label='超买线(70)')
ax2.axhline(y=50, color=GRID_COLOR, linestyle=':', linewidth=0.6, alpha=0.5, label='中线(50)')
ax2.axhline(y=30, color=DOWN_COLOR, linestyle='--', linewidth=0.8, alpha=0.7, label='超卖线(30)')
ax2.fill_between(range(len(df)), 70, df['RSI'].values,
    where=df['RSI'].values > 70, color=UP_COLOR, alpha=0.1)
ax2.fill_between(range(len(df)), 30, df['RSI'].values,
    where=df['RSI'].values < 30, color=DOWN_COLOR, alpha=0.1)
ax2.set_ylim(0, 100)
ax2.set_ylabel('RSI', fontsize=12)
ax2.legend(loc='upper left', fontsize=10)
ax2.grid(axis='y', linestyle='--', alpha=0.3)

set_date_xaxis(ax2, dates)
plt.tight_layout()
plt.show()"""))

# ============================================================
# Cell 11: MACD 说明 (markdown)
# ============================================================
cells.append(nbf.v4.new_markdown_cell("""## 5. MACD 指数平滑异同移动平均线 (12, 26, 9)

**发明人**: Gerald Appel (1979年)

**公式**:
1. `EMA12 = close.ewm(span=12, adjust=False).mean()` — 12日指数移动平均
2. `EMA26 = close.ewm(span=26, adjust=False).mean()` — 26日指数移动平均
3. `DIF = EMA12 - EMA26` — 快线与慢线之差(异同移动平均线)
4. `DEA = DIF.ewm(span=9, adjust=False).mean()` — DIF 的 9日指数移动平均(信号线)
5. `MACD柱 = 2 * (DIF - DEA)` — 中国惯例柱状图(美股惯例为 DIF-DEA)

**EMA 平滑**: `ewm(span=N, adjust=False)` 等价于 `alpha = 2/(N+1)`

**研判规则**:
- DIF 上穿 DEA: 金叉，买入信号
- DIF 下穿 DEA: 死叉，卖出信号
- 红柱(DIF > DEA): 多头力量占优
- 绿柱(DIF < DEA): 空头力量占优"""))

# ============================================================
# Cell 12: MACD 计算 (code)
# ============================================================
cells.append(nbf.v4.new_code_cell("""# EMA12 和 EMA26
ema12 = df['close'].ewm(span=12, adjust=False).mean()
ema26 = df['close'].ewm(span=26, adjust=False).mean()

# DIF (快线 - 慢线)
dif = ema12 - ema26

# DEA (DIF 的 9日 EMA)
dea = dif.ewm(span=9, adjust=False).mean()

# MACD 柱状图 (中国惯例: 2 * (DIF - DEA))
macd_hist = 2 * (dif - dea)

df['DIF'] = dif
df['DEA'] = dea
df['MACD'] = macd_hist

print('MACD 计算完成:')
print(f'  最新 DIF:  {dif.iloc[-1]:.4f}')
print(f'  最新 DEA:  {dea.iloc[-1]:.4f}')
print(f'  最新 MACD柱: {macd_hist.iloc[-1]:.4f}')

# 金叉死叉统计
golden_cross = ((dif > dea) & (dif.shift(1) <= dea.shift(1))).sum()
death_cross = ((dif < dea) & (dif.shift(1) >= dea.shift(1))).sum()
print(f'  金叉次数: {golden_cross}')
print(f'  死叉次数: {death_cross}')"""))

# ============================================================
# Cell 13: MACD 可视化 (code)
# ============================================================
cells.append(nbf.v4.new_code_cell("""fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(16, 8),
    gridspec_kw={'height_ratios': [1, 1]}, sharex=True)

dates = df['trade_date'].dt.strftime('%Y-%m-%d').tolist()

# 上图: DIF 和 DEA 线
ax1.plot(range(len(df)), dif.values, color=UP_COLOR, linewidth=1.2, label='DIF')
ax1.plot(range(len(df)), dea.values, color=PRIMARY_COLOR, linewidth=1.2, label='DEA')
ax1.axhline(y=0, color=GRID_COLOR, linewidth=0.5)
ax1.set_title('中芯国际(00981.HK) MACD DIF/DEA', fontsize=14, fontweight='bold')
ax1.set_ylabel('DIF / DEA', fontsize=12)
ax1.legend(loc='upper left', fontsize=11)
ax1.grid(axis='y', linestyle='--', alpha=0.3)

# 下图: MACD 柱状图
hist_colors = [UP_COLOR if h >= 0 else DOWN_COLOR for h in macd_hist.values]
ax2.bar(range(len(df)), macd_hist.values, color=hist_colors, width=0.7)
ax2.axhline(y=0, color=GRID_COLOR, linewidth=0.5)
ax2.set_ylabel('MACD 柱', fontsize=12)
ax2.grid(axis='y', linestyle='--', alpha=0.3)

set_date_xaxis(ax2, dates)
plt.tight_layout()
plt.show()"""))

# ============================================================
# Cell 14: 布林带说明 (markdown)
# ============================================================
cells.append(nbf.v4.new_markdown_cell("""## 6. 布林带 Bollinger Bands (20, 2)

**发明人**: John Bollinger (1980年代)

**公式**:
1. `MB = close.rolling(20).mean()` — 20日简单移动平均(中轨)
2. `Std = close.rolling(20).std()` — 20日标准差(pandas默认ddof=1)
3. `UB = MB + 2 * Std` — 上轨
4. `LB = MB - 2 * Std` — 下轨
5. `Bandwidth = (UB - LB) / MB` — 带宽指标(衡量波动率)

**研判规则**:
- 价格触及/突破上轨: 超买或强势突破
- 价格触及/跌破下轨: 超卖或恐慌下跌
- 带宽收窄(Squeeze): 波动率降低,可能即将大幅变盘
- 中轨(MB)可作为趋势参考线"""))

# ============================================================
# Cell 15: 布林带计算 (code)
# ============================================================
cells.append(nbf.v4.new_code_cell("""period = 20
std_mult = 2

# 中轨: 20日SMA
mb = df['close'].rolling(period).mean()

# 标准差 (ddof=1, pandas默认)
std = df['close'].rolling(period).std()

# 上下轨
ub = mb + std_mult * std
lb = mb - std_mult * std

# 带宽
bandwidth = (ub - lb) / mb

df['BOLL_MB'] = mb
df['BOLL_UB'] = ub
df['BOLL_LB'] = lb
df['BOLL_BW'] = bandwidth

print('布林带计算完成:')
print(f'  最新中轨(MB): {mb.iloc[-1]:.2f}')
print(f'  最新上轨(UB): {ub.iloc[-1]:.2f}')
print(f'  最新下轨(LB): {lb.iloc[-1]:.2f}')
print(f'  最新带宽:     {bandwidth.iloc[-1]:.4f}')
print(f'  最新收盘价:   {df["close"].iloc[-1]:.2f}')

# 价格突破统计
above_ub = (df['close'] > ub).sum()
below_lb = (df['close'] < lb).sum()
print(f'  突破上轨天数: {above_ub}')
print(f'  跌破下轨天数: {below_lb}')"""))

# ============================================================
# Cell 16: 布林带可视化 (code)
# ============================================================
cells.append(nbf.v4.new_code_cell("""fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(16, 8),
    gridspec_kw={'height_ratios': [3, 1]}, sharex=True)

dates = df['trade_date'].dt.strftime('%Y-%m-%d').tolist()

# 上图: 布林带 + 收盘价
ax1.plot(range(len(df)), df['close'].values, color=NEUTRAL_COLOR, linewidth=1.2, label='收盘价')
ax1.plot(range(len(df)), ub.values, color=UP_COLOR, linewidth=1, label='上轨(UB)')
ax1.plot(range(len(df)), mb.values, color=PRIMARY_COLOR, linewidth=1, label='中轨(MB)')
ax1.plot(range(len(df)), lb.values, color=DOWN_COLOR, linewidth=1, label='下轨(LB)')
# 填充上下轨之间区域
ax1.fill_between(range(len(df)), ub.values, lb.values, color=PRIMARY_COLOR, alpha=0.08)
ax1.set_title('中芯国际(00981.HK) 布林带 (20, 2)', fontsize=14, fontweight='bold')
ax1.set_ylabel('价格 (HKD)', fontsize=12)
ax1.legend(loc='upper left', fontsize=11)
ax1.grid(axis='y', linestyle='--', alpha=0.3)

# 下图: 带宽
ax2.plot(range(len(df)), bandwidth.values, color=ACCENT_COLOR, linewidth=1.2, label='带宽(BW)')
ax2.set_ylabel('带宽', fontsize=12)
ax2.legend(loc='upper left', fontsize=11)
ax2.grid(axis='y', linestyle='--', alpha=0.3)

set_date_xaxis(ax2, dates)
plt.tight_layout()
plt.show()"""))

# ============================================================
# Cell 17: ATR 说明 (markdown)
# ============================================================
cells.append(nbf.v4.new_markdown_cell("""## 7. ATR 平均真实波幅 (14日)

**发明人**: J. Welles Wilder Jr. (1978年)

**公式**:
1. `TR = max(H - L, |H - C_prev|, |C_prev - L|)` — 真实波幅
   - `H - L`: 当日波幅
   - `|H - C_prev|`: 当日最高与前收的差距
   - `|C_prev - L|`: 当日最低与前收的差距
2. `ATR = Wilder平滑(TR, 14)` — 与 RSI 使用相同的 Wilder 平滑方法

**Wilder 平滑**: `ATR = (prev_ATR * 13 + TR) / 14`，等价于 `ewm(alpha=1/14, adjust=False)`

**研判规则**:
- ATR 高: 波动率大，趋势强劲或市场恐慌
- ATR 低: 波动率小，市场平静
- ATR 上升: 波动加剧
- ATR 下降: 波动减弱

> ATR 不指示方向，仅衡量波动幅度。常用于止损位设置(如止损 = 入场价 - 2*ATR)。"""))

# ============================================================
# Cell 18: ATR 计算 (code)
# ============================================================
cells.append(nbf.v4.new_code_cell("""period = 14

high = df['high']
low = df['low']
close = df['close']
close_prev = close.shift(1)

# True Range: 三个值取最大
tr1 = high - low
tr2 = (high - close_prev).abs()
tr3 = (low - close_prev).abs()
tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

# Wilder 平滑
atr = tr.ewm(alpha=1/period, adjust=False).mean()

df['TR'] = tr
df['ATR'] = atr

print('ATR 计算完成:')
print(f'  最新 TR:  {tr.iloc[-1]:.4f}')
print(f'  最新 ATR: {atr.iloc[-1]:.4f}')
print(f'  ATR 均值: {atr.mean():.4f}')
print(f'  ATR 最大: {atr.max():.4f}')
print(f'  ATR 最小: {atr.min():.4f}')

# ATR 占收盘价百分比
atr_pct = (atr / close * 100)
print(f'  ATR/收盘价: {atr_pct.iloc[-1]:.2f}%')"""))

# ============================================================
# Cell 19: ATR 可视化 (code)
# ============================================================
cells.append(nbf.v4.new_code_cell("""fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(16, 8),
    gridspec_kw={'height_ratios': [2, 1]}, sharex=True)

dates = df['trade_date'].dt.strftime('%Y-%m-%d').tolist()

# 上图: 收盘价
ax1.plot(range(len(df)), df['close'].values, color=NEUTRAL_COLOR, linewidth=1.2)
ax1.set_title('中芯国际(00981.HK) 收盘价', fontsize=14, fontweight='bold')
ax1.set_ylabel('价格 (HKD)', fontsize=12)
ax1.grid(axis='y', linestyle='--', alpha=0.3)

# 下图: ATR
ax2.plot(range(len(df)), atr.values, color=ACCENT_COLOR, linewidth=1.2, label='ATR(14)')
ax2.fill_between(range(len(df)), 0, atr.values, color=ACCENT_COLOR, alpha=0.1)
ax2.set_ylabel('ATR', fontsize=12)
ax2.legend(loc='upper left', fontsize=11)
ax2.grid(axis='y', linestyle='--', alpha=0.3)

set_date_xaxis(ax2, dates)
plt.tight_layout()
plt.show()"""))

# ============================================================
# Cell 20: 综合面板 (markdown)
# ============================================================
cells.append(nbf.v4.new_markdown_cell("""## 8. 四指标综合面板

将收盘价+布林带、MACD、RSI、ATR 上下排列，共享 X 轴，便于联合分析。"""))

# ============================================================
# Cell 21: 综合面板 (code)
# ============================================================
cells.append(nbf.v4.new_code_cell("""fig, axes = plt.subplots(4, 1, figsize=(16, 18),
    gridspec_kw={'height_ratios': [3, 1, 1, 1]}, sharex=True)

dates = df['trade_date'].dt.strftime('%Y-%m-%d').tolist()
x = range(len(df))

# Panel 1: 收盘价 + 布林带
axes[0].plot(x, df['close'].values, color=NEUTRAL_COLOR, linewidth=1.2, label='收盘价')
axes[0].plot(x, ub.values, color=UP_COLOR, linewidth=0.8, alpha=0.7, label='布林上轨')
axes[0].plot(x, mb.values, color=PRIMARY_COLOR, linewidth=0.8, alpha=0.7, label='布林中轨')
axes[0].plot(x, lb.values, color=DOWN_COLOR, linewidth=0.8, alpha=0.7, label='布林下轨')
axes[0].fill_between(x, ub.values, lb.values, color=PRIMARY_COLOR, alpha=0.05)
axes[0].set_title('中芯国际(00981.HK) 技术指标综合分析', fontsize=16, fontweight='bold', pad=15)
axes[0].set_ylabel('价格 (HKD)', fontsize=12)
axes[0].legend(loc='upper left', fontsize=10)
axes[0].grid(axis='y', linestyle='--', alpha=0.3)

# Panel 2: MACD
axes[1].plot(x, dif.values, color=UP_COLOR, linewidth=1, label='DIF')
axes[1].plot(x, dea.values, color=PRIMARY_COLOR, linewidth=1, label='DEA')
hist_colors = [UP_COLOR if h >= 0 else DOWN_COLOR for h in macd_hist.values]
axes[1].bar(x, macd_hist.values, color=hist_colors, width=0.7)
axes[1].axhline(y=0, color=GRID_COLOR, linewidth=0.5)
axes[1].set_ylabel('MACD', fontsize=12)
axes[1].legend(loc='upper left', fontsize=10)
axes[1].grid(axis='y', linestyle='--', alpha=0.3)

# Panel 3: RSI
axes[2].plot(x, rsi.values, color=PRIMARY_COLOR, linewidth=1, label='RSI(14)')
axes[2].axhline(y=70, color=UP_COLOR, linestyle='--', linewidth=0.6, alpha=0.6)
axes[2].axhline(y=30, color=DOWN_COLOR, linestyle='--', linewidth=0.6, alpha=0.6)
axes[2].axhline(y=50, color=GRID_COLOR, linestyle=':', linewidth=0.5, alpha=0.4)
axes[2].set_ylim(0, 100)
axes[2].set_ylabel('RSI', fontsize=12)
axes[2].legend(loc='upper left', fontsize=10)
axes[2].grid(axis='y', linestyle='--', alpha=0.3)

# Panel 4: ATR
axes[3].plot(x, atr.values, color=ACCENT_COLOR, linewidth=1, label='ATR(14)')
axes[3].fill_between(x, 0, atr.values, color=ACCENT_COLOR, alpha=0.1)
axes[3].set_ylabel('ATR', fontsize=12)
axes[3].legend(loc='upper left', fontsize=10)
axes[3].grid(axis='y', linestyle='--', alpha=0.3)

set_date_xaxis(axes[3], dates)
plt.tight_layout()
plt.show()"""))

# ============================================================
# Cell 22: 总结 (markdown)
# ============================================================
cells.append(nbf.v4.new_markdown_cell("""---
## 总结

本 Notebook 完成了以下工作：

| 指标 | 参数 | 平滑方法 | 发明人 | 核心用途 |
|------|------|---------|--------|---------|
| RSI | 14日 | Wilder (alpha=1/14) | Wilder (1978) | 超买超卖判断 |
| MACD | 12/26/9 | EMA (alpha=2/(N+1)) | Appel (1979) | 趋势与买卖时机 |
| 布林带 | 20/2 | SMA | Bollinger (1980) | 波动率与价格通道 |
| ATR | 14日 | Wilder (alpha=1/14) | Wilder (1978) | 波动幅度与止损 |

**关键技术要点**:
- Wilder 平滑 (`alpha=1/period`) 与标准 EMA (`alpha=2/(N+1)`) 不同，前者衰减更慢
- MACD 中国惯例柱状图 = 2 × (DIF - DEA)，美股惯例为 DIF - DEA
- 布林带标准差使用 ddof=1（pandas 默认，样本标准差）
- 所有计算使用 pandas `ewm(adjust=False)` 实现递归平滑

> 数据来源：Tushare Pro · 仅供学习分析，不构成投资建议"""))

# ============================================================
# 写入文件
# ============================================================
nb.cells = cells

with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
    nbf.write(nb, f)

print(f"Notebook 生成完成: {OUTPUT_PATH}")
print(f"共 {len(cells)} 个 cell ({sum(1 for c in cells if c.cell_type == 'markdown')} markdown + {sum(1 for c in cells if c.cell_type == 'code')} code)")
