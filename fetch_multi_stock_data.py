"""
多股票数据获取与可视化面板生成脚本（支持复权）

读取 stock_data_spec.json 配置文件，批量获取股票数据，
支持前复权(qfq)/后复权(hfq)/不复权(none)，含积分不足 fallback。
生成独立 HTML 面板和多股对比面板。

用法: python fetch_multi_stock_data.py
"""
import requests
import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import time
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SPEC_PATH = os.path.join(SCRIPT_DIR, "stock_data_spec.json")
FALLBACK_TOKEN = os.environ.get("TUSHARE_TOKEN", "")  # 请通过环境变量或 .env 文件配置


# ============================================================
# 配置加载
# ============================================================

def load_spec(spec_path):
    """加载 JSON spec 配置文件"""
    with open(spec_path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_token(spec):
    """三级回退获取 token：环境变量 -> .env 文件 -> FALLBACK_TOKEN"""
    env_var = spec["api"]["token_env"]

    # 1. 环境变量
    token = os.environ.get(env_var)
    if token:
        return token

    # 2. .env 文件
    env_path = os.path.join(SCRIPT_DIR, ".env")
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith(f"{env_var}="):
                    return line.split("=", 1)[1].strip()

    # 3. 硬编码回退
    print(f"[警告] 未找到 {env_var} 环境变量，使用内置 token")
    return FALLBACK_TOKEN


def compute_date_range(time_range_config):
    """计算日期范围，支持 relative 和 absolute 两种模式"""
    if time_range_config["type"] == "relative":
        end_date = datetime.today().strftime("%Y%m%d")
        start_date = (datetime.today() - timedelta(days=time_range_config["days"])).strftime("%Y%m%d")
    else:
        start_date = time_range_config["start_date"]
        end_date = time_range_config["end_date"]
    return start_date, end_date


# ============================================================
# 数据获取
# ============================================================

def _post_tushare(api_config, token, api_name, params, fields=None):
    """底层 Tushare HTTP POST 调用，含重试"""
    payload = {
        "api_name": api_name,
        "token": token,
        "params": params,
    }
    if fields:
        payload["fields"] = ",".join(fields)

    retry_count = api_config.get("retry_count", 3)
    retry_delay = api_config.get("retry_delay", 1.0)
    rate_limit_wait = api_config.get("rate_limit_wait", 65)

    for attempt in range(retry_count):
        try:
            resp = requests.post(
                api_config["url"],
                json=payload,
                timeout=api_config.get("timeout", 30)
            )
            resp.raise_for_status()
            result = resp.json()

            if result.get("code") != 0:
                raise Exception(f"API错误: {result.get('msg')}")

            data = result["data"]
            df = pd.DataFrame(data["items"], columns=data["fields"])
            return df

        except Exception as e:
            err_msg = str(e)
            # 权限不足：不重试，直接抛出
            if "没有接口" in err_msg or "权限" in err_msg:
                raise
            # 频率超限：等待后重试
            if "频率超限" in err_msg and attempt < retry_count - 1:
                print(f"  [频率限制] 等待 {rate_limit_wait}s 后重试 ...")
                time.sleep(rate_limit_wait)
                continue
            if attempt < retry_count - 1:
                print(f"  [重试 {attempt + 1}/{retry_count}] {e}")
                time.sleep(retry_delay)
                continue
            raise


def fetch_stock_data(api_config, token, stock, start_date, end_date, fields):
    """获取单只股票不复权行情数据"""
    params = {
        "ts_code": stock["ts_code"],
        "start_date": start_date,
        "end_date": end_date
    }
    return _post_tushare(api_config, token, stock["api_name"], params, fields)


def fetch_adj_factor(api_config, token, stock, start_date, end_date):
    """获取 A 股复权因子（需 2000 积分）"""
    params = {
        "ts_code": stock["ts_code"],
        "start_date": start_date,
        "end_date": end_date
    }
    return _post_tushare(api_config, token, "adj_factor", params, ["ts_code", "trade_date", "adj_factor"])


def fetch_hk_adj_data(api_config, token, stock, start_date, end_date, fields):
    """获取港股复权行情（hk_daily_adj，需 120 积分）"""
    params = {
        "ts_code": stock["ts_code"],
        "start_date": start_date,
        "end_date": end_date
    }
    return _post_tushare(api_config, token, "hk_daily_adj", params, fields)


# ============================================================
# 复权计算
# ============================================================

def apply_adjustment(df, adj_df, adj_type):
    """
    对 A 股数据应用复权计算。

    前复权 qfq: price_qfq = price_raw * adj_factor / max(adj_factor)
    后复权 hfq: price_hfq = price_raw * adj_factor

    对 vol 不做调整（Tushare daily 的 vol 本身已是复权后的量）。
    amount 保持原始值。
    """
    if adj_df is None or adj_df.empty:
        return df

    # 合并复权因子
    adj_df = adj_df[["trade_date", "adj_factor"]].copy()
    adj_df["adj_factor"] = pd.to_numeric(adj_df["adj_factor"], errors="coerce")
    df = df.merge(adj_df, on="trade_date", how="left")

    if df["adj_factor"].isna().all():
        print(f"  [警告] 复权因子全部为空，跳过复权计算")
        return df

    # 前向填充缺失的复权因子
    df["adj_factor"] = df["adj_factor"].ffill().bfill()

    price_cols = ["open", "high", "low", "close"]

    if adj_type == "qfq":
        # 前复权：以最新复权因子为基准
        max_adj = df["adj_factor"].max()
        for col in price_cols:
            df[col] = df[col] * df["adj_factor"] / max_adj
        # 重新计算 pct_chg（基于复权后的收盘价）
        df["pct_chg"] = df["close"].pct_change() * 100
        df.loc[df.index[0], "pct_chg"] = 0.0
    elif adj_type == "hfq":
        # 后复权：直接乘以复权因子
        for col in price_cols:
            df[col] = df[col] * df["adj_factor"]
        df["pct_chg"] = df["close"].pct_change() * 100
        df.loc[df.index[0], "pct_chg"] = 0.0

    return df


def fetch_with_adjustment(api_config, token, stock, start_date, end_date, fields, adjust_config):
    """
    获取股票数据并应用复权。

    A 股: daily + adj_factor → 手动计算复权价格
    港股: 优先 hk_daily_adj，失败则 fallback 到 hk_daily
    """
    adj_type = adjust_config.get("type", "none")
    fallback = adjust_config.get("fallback_to_raw", True)

    if adj_type == "none":
        # 不复权，直接获取原始数据
        return fetch_stock_data(api_config, token, stock, start_date, end_date, fields), "none"

    # 港股：尝试 hk_daily_adj
    if stock["market"] == "港股":
        try:
            print(f"  获取港股复权行情 (hk_daily_adj) ...")
            df = fetch_hk_adj_data(api_config, token, stock, start_date, end_date, fields)
            return df, adj_type
        except Exception as e:
            if fallback:
                print(f"  [警告] hk_daily_adj 失败 ({e})，降级为 hk_daily 不复权")
                df = fetch_stock_data(api_config, token, stock, start_date, end_date, fields)
                return df, "none"
            raise

    # A 股：daily + adj_factor
    print(f"  获取不复权行情 ({stock['api_name']}) ...")
    df = fetch_stock_data(api_config, token, stock, start_date, end_date, fields)

    try:
        print(f"  获取复权因子 (adj_factor) ...")
        adj_df = fetch_adj_factor(api_config, token, stock, start_date, end_date)
        df = apply_adjustment(df, adj_df, adj_type)
        return df, adj_type
    except Exception as e:
        if fallback:
            print(f"  [警告] adj_factor 失败 ({e})，降级为不复权")
            return df, "none"
        raise


# ============================================================
# 数据清洗
# ============================================================

def clean_data(df, fields):
    """清洗数据：排序、日期格式转换、数值转换、字段对齐"""
    # 确保所有期望字段都存在，缺失的填 None
    for field in fields:
        if field not in df.columns:
            df[field] = None

    # 如果有 adj_factor 列，保留它；否则不包含在输出字段中
    output_fields = list(fields)
    if "adj_factor" in df.columns and "adj_factor" not in output_fields:
        output_fields.append("adj_factor")

    df = df[output_fields].copy()

    # 按 trade_date 排序
    df = df.sort_values("trade_date").reset_index(drop=True)

    # 日期格式转换：YYYYMMDD -> YYYY-MM-DD
    df["trade_date"] = pd.to_datetime(df["trade_date"], format="%Y%m%d").dt.strftime("%Y-%m-%d")

    # 数值类型转换
    numeric_fields = ["open", "high", "low", "close", "vol", "amount", "pct_chg", "adj_factor"]
    for field in numeric_fields:
        if field in df.columns:
            df[field] = pd.to_numeric(df[field], errors="coerce")

    # 价格列保留 4 位小数（复权后可能有多位小数）
    price_cols = ["open", "high", "low", "close"]
    for col in price_cols:
        if col in df.columns:
            df[col] = df[col].round(4)

    return df


# ============================================================
# 数据保存
# ============================================================

def save_csv(df, filepath):
    """保存 CSV（含 ts_code，含 adj_factor 如有）"""
    df.to_csv(filepath, index=False, encoding="utf-8-sig")


def save_json(df, filepath):
    """保存 JSON（不含 ts_code，不含 adj_factor，与面板格式一致）"""
    drop_cols = ["ts_code"]
    if "adj_factor" in df.columns:
        drop_cols.append("adj_factor")
    records = df.drop(columns=drop_cols).to_dict(orient="records")
    # 将 NaN 转为 null
    for record in records:
        for key, val in record.items():
            if pd.isna(val):
                record[key] = None
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False)


# ============================================================
# HTML 面板生成
# ============================================================

def generate_individual_html(stock, json_data, template_path, output_path, adj_label):
    """生成单只股票的独立 HTML 面板"""
    with open(template_path, "r", encoding="utf-8") as f:
        template = f.read()

    # 成交量描述：港股和A股不同
    if stock["market"] == "港股":
        vol_desc = "单位：手（港股1手股数各异）· 红色为上涨日，绿色为下跌日"
    else:
        vol_desc = "单位：万手 · 红色为上涨日，绿色为下跌日"

    # 副标题加上复权标注
    sub_label = f"近一年日线行情 · {adj_label}"

    replacements = {
        "__STOCK_DATA__": json.dumps(json_data, ensure_ascii=False),
        "__STOCK_NAME__": stock["name"],
        "__STOCK_CODE__": stock["ts_code"],
        "__STOCK_CODE_SHORT__": stock["code_short"],
        "__STOCK_MARKET__": stock["market"],
        "__STOCK_VOL_DESC__": vol_desc,
        "__STOCK_ADJ_LABEL__": sub_label,
    }

    html = template
    for placeholder, value in replacements.items():
        html = html.replace(placeholder, value)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)


def generate_combined_html(stocks_with_data, template_path, output_path, adj_label):
    """生成多股对比 HTML 面板"""
    with open(template_path, "r", encoding="utf-8") as f:
        template = f.read()

    all_stock_data = {}
    for stock, data, actual_adj in stocks_with_data:
        all_stock_data[stock["id"]] = {
            "meta": {
                "name": stock["name"],
                "code": stock["ts_code"],
                "market": stock["market"],
                "currency": stock["currency"],
                "sector": stock["sector"],
                "adj": actual_adj
            },
            "data": data
        }

    html = template.replace("__ALL_STOCK_DATA__", json.dumps(all_stock_data, ensure_ascii=False))

    # 替换副标题中的复权标注
    html = html.replace("__ADJ_LABEL__", adj_label)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)


# ============================================================
# 辅助函数
# ============================================================

def get_data_filepath(output_config, stock, suffix):
    """生成数据文件路径: data/{id}_{code_short}_data.{csv|json}"""
    pattern = output_config["file_name_pattern"]
    base_name = pattern.format(id=stock["id"], code_short=stock["code_short"])
    filename = base_name + suffix
    return os.path.join(SCRIPT_DIR, output_config["data_dir"], filename)


def get_html_filepath(output_config, stock):
    """生成 HTML 面板文件路径: panels/{name}_{code_short}{exchange}.html"""
    exchange = stock["ts_code"].split(".")[1] if "." in stock["ts_code"] else ""
    filename = f"{stock['name']}_{stock['code_short']}{exchange}{output_config['html_suffix']}"
    return os.path.join(SCRIPT_DIR, output_config["html_dir"], filename)


def adj_type_label(adj_type):
    """复权类型转中文标签"""
    labels = {"qfq": "前复权", "hfq": "后复权", "none": "不复权"}
    return labels.get(adj_type, adj_type)


# ============================================================
# 主流程
# ============================================================

def main():
    print("=" * 60)
    print("多股票数据获取与可视化面板生成（支持复权）")
    print("=" * 60)

    # 1. 加载配置
    spec = load_spec(SPEC_PATH)
    token = load_token(spec)
    start_date, end_date = compute_date_range(spec["time_range"])
    fields = spec["fields"]
    api_config = spec["api"]
    output_config = spec["output"]
    adjust_config = spec.get("adjust", {"type": "none", "fallback_to_raw": True})

    adj_type = adjust_config.get("type", "none")
    print(f"\n配置加载完成:")
    print(f"  时间范围: {start_date} ~ {end_date}")
    print(f"  复权类型: {adj_type_label(adj_type)}")
    print(f"  股票数量: {len(spec['stocks'])}")
    print(f"  数据字段: {', '.join(fields)}")

    # 2. 创建输出目录
    data_dir = os.path.join(SCRIPT_DIR, output_config["data_dir"])
    html_dir = os.path.join(SCRIPT_DIR, output_config["html_dir"])
    os.makedirs(data_dir, exist_ok=True)
    os.makedirs(html_dir, exist_ok=True)

    # 3. 模板路径
    individual_template = os.path.join(SCRIPT_DIR, "stock_dashboard_template.html")
    comparison_template = os.path.join(SCRIPT_DIR, "stock_comparison_template.html")

    # 4. 遍历股票获取数据
    stocks_with_data = []
    request_interval = api_config.get("request_interval", 0.3)

    for i, stock in enumerate(spec["stocks"]):
        print(f"\n[{i + 1}/{len(spec['stocks'])}] {stock['name']} ({stock['ts_code']}) - {stock['market']}")

        try:
            # 获取数据（含复权）
            print(f"  获取数据 {start_date}~{end_date} ...")
            df, actual_adj = fetch_with_adjustment(
                api_config, token, stock, start_date, end_date, fields, adjust_config
            )
            print(f"  原始数据: {len(df)} 条")

            # 清洗数据
            df = clean_data(df, fields)
            adj_label = adj_type_label(actual_adj)
            print(f"  清洗后: {len(df)} 条, 日期 {df['trade_date'].min()} ~ {df['trade_date'].max()}")
            print(f"  复权状态: {adj_label}")

            # 保存 CSV
            csv_path = get_data_filepath(output_config, stock, output_config["csv_suffix"])
            save_csv(df, csv_path)
            print(f"  CSV: {os.path.basename(csv_path)}")

            # 保存 JSON（不含 ts_code 和 adj_factor）
            json_records = df.drop(columns=["ts_code"] + (["adj_factor"] if "adj_factor" in df.columns else [])).to_dict(orient="records")
            for record in json_records:
                for key, val in record.items():
                    if pd.isna(val):
                        record[key] = None

            json_path = get_data_filepath(output_config, stock, output_config["json_suffix"])
            save_json(df, json_path)
            print(f"  JSON: {os.path.basename(json_path)}")

            # 生成独立 HTML 面板
            html_path = get_html_filepath(output_config, stock)
            generate_individual_html(stock, json_records, individual_template, html_path, adj_label)
            print(f"  HTML: {os.path.basename(html_path)}")

            # 收集数据用于对比面板
            stocks_with_data.append((stock, json_records, actual_adj))

            # 打印摘要
            if len(df) > 0:
                last = df.iloc[-1]
                print(f"  最新收盘: {last['close']:.2f}  涨跌幅: {last['pct_chg']:.2f}%")

        except Exception as e:
            print(f"  [ERROR] {stock['name']} ({stock['ts_code']}) 获取失败: {e}")
            continue

        # 请求间隔
        if i < len(spec["stocks"]) - 1:
            time.sleep(request_interval)

    # 5. 生成多股对比面板
    if stocks_with_data:
        print(f"\n生成多股对比面板 ({len(stocks_with_data)} 只股票)...")
        combined_path = os.path.join(SCRIPT_DIR, output_config["combined_html"])
        # 对比面板使用第一个成功股票的复权标签
        first_adj = stocks_with_data[0][2] if stocks_with_data else "none"
        adj_label = adj_type_label(first_adj)
        generate_combined_html(stocks_with_data, comparison_template, combined_path, adj_label)
        print(f"  对比面板: {output_config['combined_html']}")

    # 6. 汇总
    print("\n" + "=" * 60)
    print("汇总")
    print("=" * 60)
    print(f"  成功: {len(stocks_with_data)}/{len(spec['stocks'])} 只股票")
    print(f"  复权类型: {adj_type_label(adj_type)}")
    print(f"  数据目录: {output_config['data_dir']}/")
    print(f"  面板目录: {output_config['html_dir']}/")
    if stocks_with_data:
        print(f"  对比面板: {output_config['combined_html']}")
    print("\n完成!")


if __name__ == "__main__":
    main()
