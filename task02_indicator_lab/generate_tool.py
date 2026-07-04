#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generate_tool.py — 交互式技术指标分析工具生成器

读取4只股票CSV数据 → 转换JSON → 嵌入HTML模板 → 生成最终交互式工具

设计文档: cosmic-beacon-newton.md
输出: 指标交互分析工具.html
"""

import csv
import json
import os
from pathlib import Path

# ============================================================
# 配置
# ============================================================
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR.parent / "data"

STOCK_FILES = {
    "zx_a":  DATA_DIR / "zhongxin_a_688981_data.csv",
    "zx_hk": DATA_DIR / "zhongxin_hk_00981_data.csv",
    "byd":   DATA_DIR / "byd_002594_data.csv",
    "cj":    DATA_DIR / "changjiang_power_600900_data.csv",
}

STOCK_META = {
    "zx_a":  {"name": "中芯国际", "code": "688981.SH", "market": "A股科创板", "currency": "CNY", "sector": "半导体"},
    "zx_hk": {"name": "中芯国际", "code": "00981.HK", "market": "港股",     "currency": "HKD", "sector": "半导体"},
    "byd":   {"name": "比亚迪",  "code": "002594.SZ", "market": "A股",      "currency": "CNY", "sector": "新能源车"},
    "cj":    {"name": "长江电力", "code": "600900.SH", "market": "A股",      "currency": "CNY", "sector": "公用事业"},
}

OUTPUT_FILE = BASE_DIR / "指标交互分析工具.html"


# ============================================================
# 数据读取
# ============================================================
def read_csv_to_records(filepath):
    """读取CSV，返回按日期升序排列的记录列表"""
    records = []
    with open(filepath, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            records.append({
                "trade_date": row["trade_date"],
                "open":   float(row["open"]),
                "high":   float(row["high"]),
                "low":    float(row["low"]),
                "close":  float(row["close"]),
                "vol":    float(row["vol"]),
                "amount": float(row["amount"]),
                "pct_chg": float(row["pct_chg"]),
            })
    # CSV 是倒序（最新在前），反转为升序（最旧在前）
    records.reverse()
    return records


def load_all_stock_data():
    """加载所有股票数据"""
    stock_data = {}
    for key, filepath in STOCK_FILES.items():
        if not filepath.exists():
            print(f"[警告] 数据文件不存在: {filepath}")
            stock_data[key] = []
            continue
        records = read_csv_to_records(filepath)
        stock_data[key] = records
        print(f"  {key:>5s} ({STOCK_META[key]['code']}): {len(records)} 条记录")
    return stock_data


# ============================================================
# HTML 模板
# ============================================================
HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>技术指标交互分析工具</title>
<script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }

  body {
    font-family: -apple-system, BlinkMacSystemFont, 'PingFang SC', 'Microsoft YaHei', sans-serif;
    background: #f5f5f7;
    color: #333;
    line-height: 1.6;
  }

  .container {
    max-width: 1200px;
    margin: 0 auto;
    padding: 20px;
  }

  /* ===== Header ===== */
  .header {
    background: #fff;
    border-radius: 12px;
    border: 0.5px solid #e0e0e0;
    padding: 24px 28px;
    margin-bottom: 16px;
  }
  .header-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 16px;
  }
  .header-title {
    font-size: 22px;
    font-weight: 700;
    color: #1a1a1a;
  }
  .header-subtitle {
    font-size: 13px;
    color: #888;
    margin-top: 4px;
  }
  .stock-selector {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }
  .stock-btn {
    padding: 8px 16px;
    border-radius: 8px;
    border: 1px solid #d0d0d0;
    background: #fff;
    cursor: pointer;
    font-size: 13px;
    font-weight: 500;
    transition: all 0.2s;
    white-space: nowrap;
  }
  .stock-btn:hover { border-color: #185FA5; color: #185FA5; }
  .stock-btn.active {
    background: #185FA5;
    border-color: #185FA5;
    color: #fff;
  }

  .header-info {
    display: flex;
    gap: 24px;
    font-size: 13px;
    color: #666;
    flex-wrap: wrap;
  }
  .info-item { display: flex; align-items: center; gap: 6px; }
  .info-label { color: #999; }
  .info-value { font-weight: 600; color: #333; }
  .tag {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 11px;
    font-weight: 600;
  }
  .tag-semi { background: #e8f0fe; color: #185FA5; }
  .tag-auto { background: #fef3e8; color: #BA7517; }
  .tag-utility { background: #e8f8ee; color: #16a34a; }

  /* ===== Section ===== */
  .section {
    background: #fff;
    border-radius: 12px;
    border: 0.5px solid #e0e0e0;
    margin-bottom: 16px;
    overflow: hidden;
  }
  .section-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 16px 24px;
    border-bottom: 0.5px solid #f0f0f0;
  }
  .section-title {
    font-size: 16px;
    font-weight: 700;
    color: #1a1a1a;
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .section-title .icon {
    width: 4px;
    height: 18px;
    border-radius: 2px;
    background: #185FA5;
  }
  .section-desc {
    font-size: 12px;
    color: #999;
  }

  .section-body {
    display: flex;
    padding: 20px 24px;
    gap: 20px;
  }
  .section-body.no-sidebar { padding: 20px 24px; }

  /* ===== 参数面板 ===== */
  .param-panel {
    width: 200px;
    flex-shrink: 0;
    background: #fafafa;
    border-radius: 10px;
    padding: 16px;
    border: 0.5px solid #eee;
  }
  .param-panel-title {
    font-size: 13px;
    font-weight: 700;
    color: #555;
    margin-bottom: 14px;
    padding-bottom: 10px;
    border-bottom: 1px solid #eee;
  }
  .param-item { margin-bottom: 14px; }
  .param-item:last-of-type { margin-bottom: 8px; }
  .param-label {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 12px;
    color: #666;
    margin-bottom: 6px;
  }
  .param-value {
    font-weight: 700;
    color: #185FA5;
    font-size: 13px;
  }
  .param-slider {
    width: 100%;
    height: 4px;
    -webkit-appearance: none;
    appearance: none;
    background: #e0e0e0;
    border-radius: 2px;
    outline: none;
    cursor: pointer;
  }
  .param-slider::-webkit-slider-thumb {
    -webkit-appearance: none;
    appearance: none;
    width: 16px;
    height: 16px;
    border-radius: 50%;
    background: #185FA5;
    cursor: pointer;
    transition: transform 0.15s;
  }
  .param-slider::-webkit-slider-thumb:hover { transform: scale(1.2); }
  .param-slider::-moz-range-thumb {
    width: 16px;
    height: 16px;
    border-radius: 50%;
    background: #185FA5;
    cursor: pointer;
    border: none;
  }

  .param-reset-btn {
    width: 100%;
    padding: 6px;
    border: 1px solid #d0d0d0;
    border-radius: 6px;
    background: #fff;
    cursor: pointer;
    font-size: 12px;
    color: #666;
    transition: all 0.2s;
  }
  .param-reset-btn:hover { border-color: #185FA5; color: #185FA5; }

  /* ===== 图表容器 ===== */
  .chart-container {
    flex: 1;
    min-width: 0;
  }
  .chart-area {
    width: 100%;
  }

  /* ===== 时间范围切换 ===== */
  .time-range {
    display: flex;
    gap: 6px;
    align-items: center;
  }
  .time-btn {
    padding: 4px 12px;
    border-radius: 6px;
    border: 1px solid #d0d0d0;
    background: #fff;
    cursor: pointer;
    font-size: 12px;
    color: #666;
    transition: all 0.2s;
  }
  .time-btn:hover { border-color: #185FA5; }
  .time-btn.active {
    background: #e8f0fe;
    border-color: #185FA5;
    color: #185FA5;
    font-weight: 600;
  }

  /* ===== 指标说明卡片 ===== */
  .indicator-info {
    font-size: 11px;
    color: #999;
    margin-top: 8px;
    line-height: 1.5;
  }
  .indicator-info span { margin-right: 12px; }
  .info-dot {
    display: inline-block;
    width: 8px;
    height: 8px;
    border-radius: 2px;
    margin-right: 4px;
    vertical-align: middle;
  }

  /* ===== Footer ===== */
  .footer {
    text-align: center;
    padding: 20px;
    font-size: 12px;
    color: #aaa;
    line-height: 1.8;
  }

  /* ===== 响应式 ===== */
  @media (max-width: 768px) {
    .section-body { flex-direction: column; }
    .param-panel { width: 100%; }
    .header-top { flex-direction: column; align-items: flex-start; gap: 12px; }
  }
</style>
</head>
<body>
<div class="container">

  <!-- ===== Header ===== -->
  <div class="header">
    <div class="header-top">
      <div>
        <div class="header-title">技术指标交互分析工具</div>
        <div class="header-subtitle">RSI · MACD · 布林带 · ATR — 参数可调，实时重绘</div>
      </div>
      <div class="stock-selector" id="stockSelector"></div>
    </div>
    <div class="header-info" id="headerInfo"></div>
  </div>

  <!-- ===== K线主图 ===== -->
  <div class="section">
    <div class="section-header">
      <div class="section-title"><span class="icon"></span> K线走势 + 成交量</div>
      <div class="time-range" id="timeRange">
        <button class="time-btn active" data-range="all">全部</button>
        <button class="time-btn" data-range="180">近6月</button>
        <button class="time-btn" data-range="90">近3月</button>
        <button class="time-btn" data-range="30">近1月</button>
      </div>
    </div>
    <div class="section-body no-sidebar">
      <div class="chart-container">
        <div id="chartKline" class="chart-area" style="height: 400px;"></div>
      </div>
    </div>
  </div>

  <!-- ===== RSI ===== -->
  <div class="section">
    <div class="section-header">
      <div class="section-title"><span class="icon" style="background:#185FA5;"></span> RSI 相对强弱指标</div>
      <div class="section-desc">J. Welles Wilder Jr. · 1978</div>
    </div>
    <div class="section-body">
      <div class="param-panel">
        <div class="param-panel-title">RSI 参数</div>
        <div class="param-item">
          <div class="param-label"><span>计算周期</span><span class="param-value" id="rsi-period-val">14</span></div>
          <input type="range" class="param-slider" id="rsi-period" min="2" max="50" value="14" step="1">
        </div>
        <div class="param-item">
          <div class="param-label"><span>超买线</span><span class="param-value" id="rsi-overbought-val">70</span></div>
          <input type="range" class="param-slider" id="rsi-overbought" min="50" max="90" value="70" step="1">
        </div>
        <div class="param-item">
          <div class="param-label"><span>超卖线</span><span class="param-value" id="rsi-oversold-val">30</span></div>
          <input type="range" class="param-slider" id="rsi-oversold" min="10" max="50" value="30" step="1">
        </div>
        <button class="param-reset-btn" data-indicator="rsi">恢复默认</button>
        <div class="indicator-info">
          <span><span class="info-dot" style="background:#e3302f;"></span>超买区</span>
          <span><span class="info-dot" style="background:#16a34a;"></span>超卖区</span>
        </div>
      </div>
      <div class="chart-container">
        <div id="chartRSI" class="chart-area" style="height: 260px;"></div>
      </div>
    </div>
  </div>

  <!-- ===== MACD ===== -->
  <div class="section">
    <div class="section-header">
      <div class="section-title"><span class="icon" style="background:#e3302f;"></span> MACD 指数平滑异同移动平均线</div>
      <div class="section-desc">Gerald Appel · 1979</div>
    </div>
    <div class="section-body">
      <div class="param-panel">
        <div class="param-panel-title">MACD 参数</div>
        <div class="param-item">
          <div class="param-label"><span>快线EMA</span><span class="param-value" id="macd-fast-val">12</span></div>
          <input type="range" class="param-slider" id="macd-fast" min="5" max="20" value="12" step="1">
        </div>
        <div class="param-item">
          <div class="param-label"><span>慢线EMA</span><span class="param-value" id="macd-slow-val">26</span></div>
          <input type="range" class="param-slider" id="macd-slow" min="15" max="40" value="26" step="1">
        </div>
        <div class="param-item">
          <div class="param-label"><span>信号线</span><span class="param-value" id="macd-signal-val">9</span></div>
          <input type="range" class="param-slider" id="macd-signal" min="3" max="15" value="9" step="1">
        </div>
        <button class="param-reset-btn" data-indicator="macd">恢复默认</button>
        <div class="indicator-info">
          <span><span class="info-dot" style="background:#e3302f;"></span>DIF</span>
          <span><span class="info-dot" style="background:#185FA5;"></span>DEA</span>
          <span>柱 = 2×(DIF-DEA)</span>
        </div>
      </div>
      <div class="chart-container">
        <div id="chartMACD" class="chart-area" style="height: 300px;"></div>
      </div>
    </div>
  </div>

  <!-- ===== 布林带 ===== -->
  <div class="section">
    <div class="section-header">
      <div class="section-title"><span class="icon" style="background:#BA7517;"></span> 布林带 Bollinger Bands</div>
      <div class="section-desc">John Bollinger · 1980</div>
    </div>
    <div class="section-body">
      <div class="param-panel">
        <div class="param-panel-title">布林带参数</div>
        <div class="param-item">
          <div class="param-label"><span>SMA周期</span><span class="param-value" id="boll-period-val">20</span></div>
          <input type="range" class="param-slider" id="boll-period" min="5" max="50" value="20" step="1">
        </div>
        <div class="param-item">
          <div class="param-label"><span>标准差倍数</span><span class="param-value" id="boll-stddev-val">2.0</span></div>
          <input type="range" class="param-slider" id="boll-stddev" min="1.0" max="3.0" value="2.0" step="0.1">
        </div>
        <button class="param-reset-btn" data-indicator="boll">恢复默认</button>
        <div class="indicator-info">
          <span><span class="info-dot" style="background:#e3302f;"></span>上轨</span>
          <span><span class="info-dot" style="background:#185FA5;"></span>中轨</span>
          <span><span class="info-dot" style="background:#16a34a;"></span>下轨</span>
        </div>
      </div>
      <div class="chart-container">
        <div id="chartBoll" class="chart-area" style="height: 300px;"></div>
      </div>
    </div>
  </div>

  <!-- ===== ATR ===== -->
  <div class="section">
    <div class="section-header">
      <div class="section-title"><span class="icon" style="background:#BA7517;"></span> ATR 平均真实波幅</div>
      <div class="section-desc">J. Welles Wilder Jr. · 1978</div>
    </div>
    <div class="section-body">
      <div class="param-panel">
        <div class="param-panel-title">ATR 参数</div>
        <div class="param-item">
          <div class="param-label"><span>Wilder周期</span><span class="param-value" id="atr-period-val">14</span></div>
          <input type="range" class="param-slider" id="atr-period" min="5" max="50" value="14" step="1">
        </div>
        <button class="param-reset-btn" data-indicator="atr">恢复默认</button>
        <div class="indicator-info">
          <span><span class="info-dot" style="background:#BA7517;"></span>ATR</span>
          <span>Wilder平滑 α=1/N</span>
        </div>
      </div>
      <div class="chart-container">
        <div id="chartATR" class="chart-area" style="height: 260px;"></div>
      </div>
    </div>
  </div>

  <!-- ===== Footer ===== -->
  <div class="footer">
    数据来源：Tushare Pro · 仅供学习分析，不构成投资建议<br>
    计算引擎：原生 JavaScript (EMA / Wilder 平滑) · 图表：ECharts 5.4.3
  </div>
</div>

<!-- ===== 嵌入股票数据 ===== -->
<script>
const STOCK_META = __STOCK_META__;
const STOCK_DATA = __STOCK_DATA__;
</script>

<!-- ===== 指标计算引擎 ===== -->
<script>
// ============================================================
// 通用工具函数
// ============================================================

/**
 * 标准 EMA: alpha = 2/(N+1)
 * 等价于 pandas ewm(span=N, adjust=False)
 */
function ema(values, span) {
  const alpha = 2 / (span + 1);
  const result = new Array(values.length).fill(NaN);
  if (values.length === 0) return result;
  let prev = values[0];
  result[0] = prev;
  for (let i = 1; i < values.length; i++) {
    prev = alpha * values[i] + (1 - alpha) * prev;
    result[i] = prev;
  }
  return result;
}

/**
 * Wilder 平滑: alpha = 1/period
 * 等价于 pandas ewm(alpha=1/period, adjust=False)
 */
function wilderSmooth(values, period) {
  const alpha = 1 / period;
  const result = new Array(values.length).fill(NaN);
  if (values.length === 0) return result;
  let prev = values[0];
  result[0] = prev;
  for (let i = 1; i < values.length; i++) {
    prev = alpha * values[i] + (1 - alpha) * prev;
    result[i] = prev;
  }
  return result;
}

/**
 * 滚动均值 (窗口内不足时返回 NaN)
 */
function rollingMean(values, window) {
  const result = new Array(values.length).fill(NaN);
  for (let i = window - 1; i < values.length; i++) {
    let sum = 0;
    for (let j = 0; j < window; j++) sum += values[i - j];
    result[i] = sum / window;
  }
  return result;
}

/**
 * 滚动标准差 (样本标准差 ddof=1)
 */
function rollingStd(values, window) {
  const result = new Array(values.length).fill(NaN);
  for (let i = window - 1; i < values.length; i++) {
    let sum = 0;
    for (let j = 0; j < window; j++) sum += values[i - j];
    const mean = sum / window;
    let sqSum = 0;
    for (let j = 0; j < window; j++) {
      const diff = values[i - j] - mean;
      sqSum += diff * diff;
    }
    result[i] = Math.sqrt(sqSum / (window - 1));
  }
  return result;
}

// ============================================================
// 指标计算
// ============================================================

/**
 * RSI 计算
 * @param {number[]} closes - 收盘价数组
 * @param {number} period - RSI周期
 * @returns {number[]} RSI值数组 (与closes等长，第一个为NaN)
 */
function calcRSI(closes, period) {
  if (closes.length < 2) return closes.map(() => NaN);
  const gains = [0];
  const losses = [0];
  for (let i = 1; i < closes.length; i++) {
    const delta = closes[i] - closes[i - 1];
    gains.push(delta > 0 ? delta : 0);
    losses.push(delta < 0 ? -delta : 0);
  }
  const avgGain = wilderSmooth(gains, period);
  const avgLoss = wilderSmooth(losses, period);
  const rsi = closes.map((_, i) => {
    const g = avgGain[i];
    const l = avgLoss[i];
    if (isNaN(g) || isNaN(l)) return NaN;
    if (l === 0) return 100;
    const rs = g / l;
    return 100 - 100 / (1 + rs);
  });
  return rsi;
}

/**
 * MACD 计算
 * @param {number[]} closes
 * @param {number} fast - 快线EMA周期
 * @param {number} slow - 慢线EMA周期
 * @param {number} signal - 信号线EMA周期
 * @returns {{dif:number[], dea:number[], hist:number[]}}
 */
function calcMACD(closes, fast, slow, signal) {
  const emaFast = ema(closes, fast);
  const emaSlow = ema(closes, slow);
  const dif = closes.map((_, i) => emaFast[i] - emaSlow[i]);
  const dea = ema(dif, signal);
  const hist = dif.map((v, i) => 2 * (v - dea[i])); // 中国惯例: ×2
  return { dif, dea, hist };
}

/**
 * 布林带计算
 * @param {number[]} closes
 * @param {number} period - SMA周期
 * @param {number} stdDev - 标准差倍数
 * @returns {{mb:number[], ub:number[], lb:number[], bandwidth:number[]}}
 */
function calcBollinger(closes, period, stdDev) {
  const mb = rollingMean(closes, period);
  const std = rollingStd(closes, period);
  const ub = closes.map((_, i) => isNaN(mb[i]) ? NaN : mb[i] + stdDev * std[i]);
  const lb = closes.map((_, i) => isNaN(mb[i]) ? NaN : mb[i] - stdDev * std[i]);
  const bandwidth = closes.map((_, i) => (isNaN(mb[i]) || mb[i] === 0) ? NaN : (ub[i] - lb[i]) / mb[i]);
  return { mb, ub, lb, bandwidth };
}

/**
 * ATR 计算
 * @param {number[]} highs
 * @param {number[]} lows
 * @param {number[]} closes
 * @param {number} period - Wilder平滑周期
 * @returns {number[]}
 */
function calcATR(highs, lows, closes, period) {
  if (closes.length < 2) return closes.map(() => NaN);
  const tr = [0];
  for (let i = 1; i < closes.length; i++) {
    tr.push(Math.max(
      highs[i] - lows[i],
      Math.abs(highs[i] - closes[i - 1]),
      Math.abs(lows[i] - closes[i - 1])
    ));
  }
  const atr = wilderSmooth(tr, period);
  return atr;
}

// ============================================================
// 状态管理
// ============================================================
const state = {
  currentStock: 'zx_hk',
  timeRange: 'all',  // 'all' | '180' | '90' | '30'
  params: {
    rsi:  { period: 14, overbought: 70, oversold: 30 },
    macd: { fast: 12, slow: 26, signal: 9 },
    boll: { period: 20, stddev: 2.0 },
    atr:  { period: 14 }
  }
};

const defaultParams = JSON.parse(JSON.stringify(state.params));

// 图表实例
let charts = {};

// ============================================================
// 数据处理
// ============================================================
function getCurrentData() {
  const allData = STOCK_DATA[state.currentStock] || [];
  if (state.timeRange === 'all') return allData;
  const days = parseInt(state.timeRange);
  return allData.slice(-days);
}

function extractArrays(data) {
  const dates = [], opens = [], highs = [], lows = [], closes = [], vols = [], amounts = [];
  for (const r of data) {
    dates.push(r.trade_date);
    opens.push(r.open);
    highs.push(r.high);
    lows.push(r.low);
    closes.push(r.close);
    vols.push(r.vol);
    amounts.push(r.amount);
  }
  return { dates, opens, highs, lows, closes, vols, amounts };
}

// ============================================================
// 图表渲染
// ============================================================
const COLORS = {
  up: '#e3302f', down: '#16a34a',
  primary: '#185FA5', accent: '#BA7517',
  neutral: '#333', grid: '#e8e8e8',
  axis: '#999'
};

function initCharts() {
  charts.kline = echarts.init(document.getElementById('chartKline'));
  charts.rsi   = echarts.init(document.getElementById('chartRSI'));
  charts.macd  = echarts.init(document.getElementById('chartMACD'));
  charts.boll  = echarts.init(document.getElementById('chartBoll'));
  charts.atr   = echarts.init(document.getElementById('chartATR'));
  window.addEventListener('resize', () => {
    Object.values(charts).forEach(c => c && c.resize());
  });
}

// ---- K线图 ----
function renderKline() {
  const data = getCurrentData();
  const { dates, opens, highs, lows, closes, vols } = extractArrays(data);

  const candleData = dates.map((d, i) => [opens[i], closes[i], lows[i], highs[i]]);
  const volData = dates.map((d, i) => ({
    value: vols[i],
    itemStyle: { color: closes[i] >= opens[i] ? COLORS.up : COLORS.down }
  }));

  const option = {
    animation: false,
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' },
      formatter: function(params) {
        const idx = params[0].dataIndex;
        const chg = data[idx].pct_chg;
        const chgColor = chg >= 0 ? COLORS.up : COLORS.down;
        return `<div style="font-size:12px;">
          <b>${dates[idx]}</b><br/>
          开盘: ${opens[idx].toFixed(2)}<br/>
          收盘: <b>${closes[idx].toFixed(2)}</b><br/>
          最高: ${highs[idx].toFixed(2)}<br/>
          最低: ${lows[idx].toFixed(2)}<br/>
          涨跌幅: <span style="color:${chgColor}">${chg >= 0 ? '+' : ''}${chg.toFixed(2)}%</span><br/>
          成交量: ${(vols[idx] / 10000).toFixed(1)}万
        </div>`;
      }
    },
    axisPointer: { link: [{ xAxisIndex: 'all' }] },
    grid: [
      { left: 60, right: 30, top: 20, height: '60%' },
      { left: 60, right: 30, top: '75%', height: '18%' }
    ],
    xAxis: [
      { type: 'category', data: dates, scale: true, boundaryGap: false,
        axisLine: { lineStyle: { color: COLORS.axis } },
        axisLabel: { color: COLORS.axis, fontSize: 10 },
        splitLine: { show: false },
        gridIndex: 0 },
      { type: 'category', data: dates, scale: true, boundaryGap: false,
        gridIndex: 1, show: false }
    ],
    yAxis: [
      { scale: true, gridIndex: 0,
        axisLabel: { color: COLORS.axis, fontSize: 10 },
        splitLine: { lineStyle: { color: COLORS.grid, type: 'dashed' } } },
      { scale: true, gridIndex: 1,
        axisLabel: { color: COLORS.axis, fontSize: 10, formatter: v => (v / 10000).toFixed(0) + '万' },
        splitLine: { show: false } }
    ],
    dataZoom: [
      { type: 'inside', xAxisIndex: [0, 1], start: 0, end: 100 },
      { type: 'slider', xAxisIndex: [0, 1], start: 0, end: 100, height: 18, bottom: 8 }
    ],
    series: [
      { name: 'K线', type: 'candlestick', data: candleData,
        itemStyle: { color: COLORS.up, color0: COLORS.down, borderColor: COLORS.up, borderColor0: COLORS.down },
        gridIndex: 0 },
      { name: '成交量', type: 'bar', data: volData, gridIndex: 1, yAxisIndex: 1 }
    ]
  };
  charts.kline.setOption(option, true);
}

// ---- RSI ----
function renderRSI() {
  const data = getCurrentData();
  const { dates, closes } = extractArrays(data);
  const p = state.params.rsi;
  const rsi = calcRSI(closes, p.period);

  const rsiData = dates.map((d, i) => isNaN(rsi[i]) ? null : [d, rsi[i]]);

  const option = {
    animation: false,
    tooltip: {
      trigger: 'axis',
      formatter: function(params) {
        const v = params[0].value;
        if (!v || v[1] === null) return `${params[0].axisValue}<br/>RSI: --`;
        const zone = v[1] > p.overbought ? '超买' : (v[1] < p.oversold ? '超卖' : '中性');
        const zoneColor = v[1] > p.overbought ? COLORS.up : (v[1] < p.oversold ? COLORS.down : COLORS.axis);
        return `<div style="font-size:12px;"><b>${v[0]}</b><br/>RSI(${p.period}): <b style="color:${COLORS.primary}">${v[1].toFixed(2)}</b><br/>状态: <span style="color:${zoneColor}">${zone}</span></div>`;
      }
    },
    grid: { left: 40, right: 30, top: 20, bottom: 50 },
    xAxis: { type: 'category', data: dates, boundaryGap: false,
      axisLabel: { color: COLORS.axis, fontSize: 10 },
      axisLine: { lineStyle: { color: COLORS.axis } },
      splitLine: { show: false } },
    yAxis: { type: 'value', min: 0, max: 100,
      axisLabel: { color: COLORS.axis, fontSize: 10 },
      splitLine: { lineStyle: { color: COLORS.grid, type: 'dashed' } } },
    dataZoom: [{ type: 'inside', start: 0, end: 100 }],
    series: [{
      name: 'RSI', type: 'line', data: rsiData,
      smooth: true, symbol: 'none', lineStyle: { color: COLORS.primary, width: 1.5 },
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(24,95,165,0.15)' },
          { offset: 1, color: 'rgba(24,95,165,0.0)' }
        ])
      },
      markLine: {
        symbol: 'none', silent: true,
        data: [
          { yAxis: p.overbought, lineStyle: { color: COLORS.up, type: 'dashed', width: 1 }, label: { formatter: '超买 ' + p.overbought, color: COLORS.up, fontSize: 10, position: 'insideEndTop' } },
          { yAxis: 50, lineStyle: { color: '#ccc', type: 'dotted', width: 1 }, label: { formatter: '50', color: '#999', fontSize: 10, position: 'insideEndTop' } },
          { yAxis: p.oversold, lineStyle: { color: COLORS.down, type: 'dashed', width: 1 }, label: { formatter: '超卖 ' + p.oversold, color: COLORS.down, fontSize: 10, position: 'insideEndTop' } }
        ]
      },
      markArea: {
        silent: true, itemStyle: { color: 'rgba(227,48,47,0.05)' },
        data: [[{ yAxis: p.overbought }, { yAxis: 100 }]]
      }
    }]
  };
  // 超卖区域
  option.series[0].markArea.data.push([{ yAxis: 0 }, { yAxis: p.oversold, itemStyle: { color: 'rgba(22,163,74,0.05)' } }]);

  charts.rsi.setOption(option, true);
}

// ---- MACD ----
function renderMACD() {
  const data = getCurrentData();
  const { dates, closes } = extractArrays(data);
  const p = state.params.macd;
  const { dif, dea, hist } = calcMACD(closes, p.fast, p.slow, p.signal);

  const difData = dates.map((d, i) => isNaN(dif[i]) ? null : [d, dif[i]]);
  const deaData = dates.map((d, i) => isNaN(dea[i]) ? null : [d, dea[i]]);
  const histData = dates.map((d, i) => ({
    value: isNaN(hist[i]) ? null : [d, hist[i]],
    itemStyle: { color: hist[i] >= 0 ? COLORS.up : COLORS.down }
  }));

  // 检测金叉/死叉
  const marks = [];
  for (let i = 1; i < dif.length; i++) {
    if (isNaN(dif[i]) || isNaN(dea[i]) || isNaN(dif[i-1]) || isNaN(dea[i-1])) continue;
    if (dif[i-1] <= dea[i-1] && dif[i] > dea[i]) {
      marks.push({ coord: [dates[i], dif[i]], value: '金叉', itemStyle: { color: COLORS.up } });
    } else if (dif[i-1] >= dea[i-1] && dif[i] < dea[i]) {
      marks.push({ coord: [dates[i], dif[i]], value: '死叉', itemStyle: { color: COLORS.down } });
    }
  }

  const option = {
    animation: false,
    tooltip: {
      trigger: 'axis',
      formatter: function(params) {
        const idx = params[0].dataIndex;
        const d = dates[idx];
        const dVal = dif[idx], deVal = dea[idx], hVal = hist[idx];
        if (isNaN(dVal)) return `${d}<br/>MACD: 计算中...`;
        const hColor = hVal >= 0 ? COLORS.up : COLORS.down;
        return `<div style="font-size:12px;"><b>${d}</b><br/>
          DIF: <span style="color:${COLORS.up}">${dVal.toFixed(4)}</span><br/>
          DEA: <span style="color:${COLORS.primary}">${deVal.toFixed(4)}</span><br/>
          柱: <span style="color:${hColor}">${hVal.toFixed(4)}</span></div>`;
      }
    },
    grid: { left: 40, right: 30, top: 20, bottom: 50 },
    xAxis: { type: 'category', data: dates, boundaryGap: false,
      axisLabel: { color: COLORS.axis, fontSize: 10 },
      axisLine: { lineStyle: { color: COLORS.axis } },
      splitLine: { show: false } },
    yAxis: { type: 'value', scale: true,
      axisLabel: { color: COLORS.axis, fontSize: 10 },
      splitLine: { lineStyle: { color: COLORS.grid, type: 'dashed' } } },
    dataZoom: [{ type: 'inside', start: 0, end: 100 }],
    series: [
      { name: '柱状图', type: 'bar', data: histData, barWidth: '60%' },
      { name: 'DIF', type: 'line', data: difData, symbol: 'none',
        lineStyle: { color: COLORS.up, width: 1.5 } },
      { name: 'DEA', type: 'line', data: deaData, symbol: 'none',
        lineStyle: { color: COLORS.primary, width: 1.5 } }
    ]
  };

  if (marks.length > 0) {
    option.series[1].markPoint = {
      symbol: 'pin', symbolSize: 40,
      data: marks.map(m => ({
        coord: m.coord,
        value: m.value,
        itemStyle: { color: m.itemStyle.color },
        label: { fontSize: 8, color: '#fff' }
      }))
    };
  }

  charts.macd.setOption(option, true);
}

// ---- 布林带 ----
function renderBoll() {
  const data = getCurrentData();
  const { dates, closes } = extractArrays(data);
  const p = state.params.boll;
  const { mb, ub, lb, bandwidth } = calcBollinger(closes, p.period, p.stddev);

  const closeData = dates.map((d, i) => [d, closes[i]]);
  const ubData = dates.map((d, i) => isNaN(ub[i]) ? null : [d, ub[i]]);
  const mbData = dates.map((d, i) => isNaN(mb[i]) ? null : [d, mb[i]]);
  const lbData = dates.map((d, i) => isNaN(lb[i]) ? null : [d, lb[i]]);

  const option = {
    animation: false,
    tooltip: {
      trigger: 'axis',
      formatter: function(params) {
        const idx = params[0].dataIndex;
        const d = dates[idx];
        const c = closes[idx], u = ub[idx], m = mb[idx], l = lb[idx], bw = bandwidth[idx];
        let html = `<div style="font-size:12px;"><b>${d}</b><br/>收盘: <b>${c.toFixed(2)}</b>`;
        if (!isNaN(u)) html += `<br/>上轨: <span style="color:${COLORS.up}">${u.toFixed(2)}</span><br/>中轨: <span style="color:${COLORS.primary}">${m.toFixed(2)}</span><br/>下轨: <span style="color:${COLORS.down}">${l.toFixed(2)}</span><br/>带宽: ${(bw * 100).toFixed(1)}%`;
        html += '</div>';
        return html;
      }
    },
    grid: { left: 40, right: 30, top: 20, bottom: 50 },
    xAxis: { type: 'category', data: dates, boundaryGap: false,
      axisLabel: { color: COLORS.axis, fontSize: 10 },
      axisLine: { lineStyle: { color: COLORS.axis } },
      splitLine: { show: false } },
    yAxis: { type: 'value', scale: true,
      axisLabel: { color: COLORS.axis, fontSize: 10 },
      splitLine: { lineStyle: { color: COLORS.grid, type: 'dashed' } } },
    dataZoom: [{ type: 'inside', start: 0, end: 100 }],
    series: [
      // 上轨 (用于填充上边界)
      { name: '上轨', type: 'line', data: ubData, symbol: 'none',
        lineStyle: { color: COLORS.up, width: 1, type: 'dashed' },
        areaStyle: { color: 'rgba(24,95,165,0.08)', origin: 'start' },
        stack: 'boll-band' },
      // 下轨 (用于填充下边界) — 实际用单独series不stack
      { name: '下轨', type: 'line', data: lbData, symbol: 'none',
        lineStyle: { color: COLORS.down, width: 1, type: 'dashed' } },
      { name: '中轨', type: 'line', data: mbData, symbol: 'none',
        lineStyle: { color: COLORS.primary, width: 1.5 } },
      { name: '收盘价', type: 'line', data: closeData, symbol: 'none',
        lineStyle: { color: COLORS.neutral, width: 1.5 } }
    ]
  };

  charts.boll.setOption(option, true);
}

// ---- ATR ----
function renderATR() {
  const data = getCurrentData();
  const { dates, highs, lows, closes } = extractArrays(data);
  const p = state.params.atr;
  const atr = calcATR(highs, lows, closes, p.period);

  const atrData = dates.map((d, i) => isNaN(atr[i]) ? null : [d, atr[i]]);

  const option = {
    animation: false,
    tooltip: {
      trigger: 'axis',
      formatter: function(params) {
        const v = params[0].value;
        if (!v || v[1] === null) return `${params[0].axisValue}<br/>ATR: --`;
        return `<div style="font-size:12px;"><b>${v[0]}</b><br/>ATR(${p.period}): <b style="color:${COLORS.accent}">${v[1].toFixed(4)}</b><br/>收盘: ${closes[params[0].dataIndex].toFixed(2)}</div>`;
      }
    },
    grid: { left: 40, right: 30, top: 20, bottom: 50 },
    xAxis: { type: 'category', data: dates, boundaryGap: false,
      axisLabel: { color: COLORS.axis, fontSize: 10 },
      axisLine: { lineStyle: { color: COLORS.axis } },
      splitLine: { show: false } },
    yAxis: { type: 'value', scale: true,
      axisLabel: { color: COLORS.axis, fontSize: 10 },
      splitLine: { lineStyle: { color: COLORS.grid, type: 'dashed' } } },
    dataZoom: [{ type: 'inside', start: 0, end: 100 }],
    series: [{
      name: 'ATR', type: 'line', data: atrData,
      smooth: true, symbol: 'none',
      lineStyle: { color: COLORS.accent, width: 1.5 },
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(186,117,23,0.2)' },
          { offset: 1, color: 'rgba(186,117,23,0.0)' }
        ])
      }
    }]
  };

  charts.atr.setOption(option, true);
}

// ============================================================
// 全局重绘
// ============================================================
function redrawAll() {
  renderKline();
  renderRSI();
  renderMACD();
  renderBoll();
  renderATR();
}

function redrawIndicator(indicator) {
  switch (indicator) {
    case 'rsi':  renderRSI(); break;
    case 'macd': renderMACD(); break;
    case 'boll': renderBoll(); break;
    case 'atr':  renderATR(); break;
  }
}

// ============================================================
// 参数控制交互
// ============================================================
let redrawTimer = null;

function onParamChange(indicator, param, value) {
  state.params[indicator][param] = value;
  clearTimeout(redrawTimer);
  redrawTimer = setTimeout(() => {
    redrawIndicator(indicator);
  }, 100);
}

function setupParamControls() {
  const controls = [
    // RSI
    { id: 'rsi-period',     indicator: 'rsi',  param: 'period',     display: 'rsi-period-val',     format: v => v },
    { id: 'rsi-overbought', indicator: 'rsi',  param: 'overbought', display: 'rsi-overbought-val', format: v => v },
    { id: 'rsi-oversold',   indicator: 'rsi',  param: 'oversold',   display: 'rsi-oversold-val',   format: v => v },
    // MACD
    { id: 'macd-fast',      indicator: 'macd', param: 'fast',       display: 'macd-fast-val',      format: v => v },
    { id: 'macd-slow',      indicator: 'macd', param: 'slow',       display: 'macd-slow-val',      format: v => v },
    { id: 'macd-signal',    indicator: 'macd', param: 'signal',     display: 'macd-signal-val',    format: v => v },
    // Bollinger
    { id: 'boll-period',    indicator: 'boll', param: 'period',     display: 'boll-period-val',    format: v => v },
    { id: 'boll-stddev',    indicator: 'boll', param: 'stddev',     display: 'boll-stddev-val',    format: v => parseFloat(v).toFixed(1) },
    // ATR
    { id: 'atr-period',     indicator: 'atr',  param: 'period',     display: 'atr-period-val',     format: v => v },
  ];

  for (const ctrl of controls) {
    const slider = document.getElementById(ctrl.id);
    const display = document.getElementById(ctrl.display);
    slider.addEventListener('input', function() {
      const val = parseFloat(this.value);
      display.textContent = ctrl.format(val);
      onParamChange(ctrl.indicator, ctrl.param, val);
    });
  }

  // 重置按钮
  document.querySelectorAll('.param-reset-btn').forEach(btn => {
    btn.addEventListener('click', function() {
      const indicator = this.dataset.indicator;
      state.params[indicator] = JSON.parse(JSON.stringify(defaultParams[indicator]));
      updateParamUI(indicator);
      redrawIndicator(indicator);
    });
  });
}

function updateParamUI(indicator) {
  const p = state.params[indicator];
  const updates = {
    rsi: [
      ['rsi-period', 'rsi-period-val', p.period, v => v],
      ['rsi-overbought', 'rsi-overbought-val', p.overbought, v => v],
      ['rsi-oversold', 'rsi-oversold-val', p.oversold, v => v],
    ],
    macd: [
      ['macd-fast', 'macd-fast-val', p.fast, v => v],
      ['macd-slow', 'macd-slow-val', p.slow, v => v],
      ['macd-signal', 'macd-signal-val', p.signal, v => v],
    ],
    boll: [
      ['boll-period', 'boll-period-val', p.period, v => v],
      ['boll-stddev', 'boll-stddev-val', p.stddev, v => v.toFixed(1)],
    ],
    atr: [
      ['atr-period', 'atr-period-val', p.period, v => v],
    ]
  };
  for (const [sliderId, displayId, val, fmt] of updates[indicator]) {
    const slider = document.getElementById(sliderId);
    const display = document.getElementById(displayId);
    slider.value = val;
    display.textContent = fmt(val);
  }
}

// ============================================================
// 股票切换
// ============================================================
function setupStockSelector() {
  const container = document.getElementById('stockSelector');
  const order = ['zx_a', 'zx_hk', 'byd', 'cj'];
  for (const key of order) {
    const meta = STOCK_META[key];
    const btn = document.createElement('button');
    btn.className = 'stock-btn' + (key === state.currentStock ? ' active' : '');
    btn.dataset.stock = key;
    btn.textContent = `${meta.name}(${meta.code})`;
    btn.addEventListener('click', function() {
      state.currentStock = key;
      document.querySelectorAll('.stock-btn').forEach(b => b.classList.remove('active'));
      this.classList.add('active');
      updateHeaderInfo();
      redrawAll();
    });
    container.appendChild(btn);
  }
}

function updateHeaderInfo() {
  const meta = STOCK_META[state.currentStock];
  const data = STOCK_DATA[state.currentStock] || [];
  const info = document.getElementById('headerInfo');

  const tagClass = meta.sector === '半导体' ? 'tag-semi' : (meta.sector === '新能源车' ? 'tag-auto' : 'tag-utility');
  const firstDate = data.length > 0 ? data[0].trade_date : '--';
  const lastDate = data.length > 0 ? data[data.length - 1].trade_date : '--';
  const lastClose = data.length > 0 ? data[data.length - 1].close : 0;

  info.innerHTML = `
    <div class="info-item"><span class="info-label">代码:</span><span class="info-value">${meta.code}</span></div>
    <div class="info-item"><span class="info-label">市场:</span><span class="info-value">${meta.market}</span></div>
    <div class="info-item"><span class="info-label">币种:</span><span class="info-value">${meta.currency}</span></div>
    <div class="info-item"><span class="tag ${tagClass}">${meta.sector}</span></div>
    <div class="info-item"><span class="info-label">数据范围:</span><span class="info-value">${firstDate} ~ ${lastDate}</span></div>
    <div class="info-item"><span class="info-label">数据量:</span><span class="info-value">${data.length} 条</span></div>
    <div class="info-item"><span class="info-label">最新收盘:</span><span class="info-value">${lastClose.toFixed(2)} ${meta.currency}</span></div>
  `;
}

// ============================================================
// 时间范围切换
// ============================================================
function setupTimeRange() {
  document.querySelectorAll('.time-btn').forEach(btn => {
    btn.addEventListener('click', function() {
      state.timeRange = this.dataset.range;
      document.querySelectorAll('.time-btn').forEach(b => b.classList.remove('active'));
      this.classList.add('active');
      redrawAll();
    });
  });
}

// ============================================================
// 初始化
// ============================================================
window.addEventListener('DOMContentLoaded', function() {
  setupStockSelector();
  setupTimeRange();
  setupParamControls();
  initCharts();
  updateHeaderInfo();
  redrawAll();
});
</script>
</body>
</html>
"""


# ============================================================
# 主流程
# ============================================================
def main():
    print("=" * 60)
    print("  交互式技术指标分析工具 — 生成器")
    print("=" * 60)

    # 1. 加载数据
    print("\n[1/3] 加载股票数据...")
    stock_data = load_all_stock_data()

    # 2. 生成 JSON
    print("\n[2/3] 转换数据格式...")
    stock_meta_json = json.dumps(STOCK_META, ensure_ascii=False, indent=2)
    stock_data_json = json.dumps(stock_data, ensure_ascii=False)

    # 3. 替换占位符并输出
    print("\n[3/3] 生成 HTML...")
    html = HTML_TEMPLATE.replace("__STOCK_META__", stock_meta_json)
    html = html.replace("__STOCK_DATA__", stock_data_json)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(html)

    file_size = os.path.getsize(OUTPUT_FILE) / 1024
    print(f"\n  输出: {OUTPUT_FILE.name}")
    print(f"  大小: {file_size:.1f} KB")

    # 数据量统计
    total_records = sum(len(v) for v in stock_data.values())
    print(f"  嵌入数据: {len(stock_data)} 只股票, 共 {total_records} 条记录")

    print("\n" + "=" * 60)
    print("  生成完成！可直接在浏览器中打开使用。")
    print("=" * 60)


if __name__ == "__main__":
    main()
