import requests
from datetime import datetime

# ==================== 配置参数 ====================

STOCK_CODE = "601633"
STOCK_NAME = "长城汽车"

TARGET_BUY_LOW = 18.0
TARGET_BUY_HIGH = 22.0
STRONG_BUY_THRESHOLD = 19.0
NEUTRAL_HIGH = 22.0
WATCH_THRESHOLD = 25.0

PE_TTM_CURRENT = 18.0
PE_TTM_PERCENTILE = 21
PB_CURRENT = 2.0
PB_PERCENTILE = 2

TARGET_PRICE_LOW = 25.0
TARGET_PRICE_HIGH = 35.0

PUSH_TOKEN = "dffa00a2afce4832930ba86e9baff924"

# ==================== 数据获取 ====================

def get_stock_realtime(code):
    try:
        symbol = f"sh{code}"
        url = f"https://hq.sinajs.cn/list={symbol}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://finance.sina.com.cn"
        }
        resp = requests.get(url, headers=headers, timeout=10)
        resp.encoding = "gbk"
        data_str = resp.text.split('"')[1]
        parts = data_str.split(',')
        
        return {
            "code": code,
            "name": parts[0],
            "open": float(parts[1]),
            "pre_close": float(parts[2]),
            "price": float(parts[3]),
            "high": float(parts[4]),
            "low": float(parts[5]),
            "volume": float(parts[8]),
            "amount": float(parts[9]),
            "change_amt": float(parts[3]) - float(parts[2]),
            "change_pct": (float(parts[3]) - float(parts[2])) / float(parts[2]) * 100,
        }
    except Exception as e:
        print(f"获取股票行情失败: {e}")
        return None

def get_market_index():
    try:
        indices = {
            "上证指数": "s_sh000001",
            "深证成指": "s_sz399001",
            "创业板指": "s_sz399006",
        }
        codes = ",".join(indices.values())
        url = f"https://hq.sinajs.cn/list={codes}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://finance.sina.com.cn"
        }
        resp = requests.get(url, headers=headers, timeout=10)
        resp.encoding = "gbk"
        
        result = {}
        lines = resp.text.strip().split('\n')
        for line in lines:
            if '=' in line and '"' in line:
                data_str = line.split('"')[1]
                parts = data_str.split(',')
                if len(parts) >= 4:
                    name = parts[0]
                    result[name] = {
                        "name": name,
                        "price": float(parts[1]),
                        "change_pct": float(parts[3]),
                    }
        return result
    except Exception as e:
        print(f"获取指数行情失败: {e}")
        return None

# ==================== 分析函数 ====================

def analyze_buy_rating(price):
    if price < STRONG_BUY_THRESHOLD:
        return "🟢 强烈买入", f"股价 {price:.2f}元 < {STRONG_BUY_THRESHOLD}元，处于目标买入区间下限"
    elif price <= NEUTRAL_HIGH:
        return "🟡 中性偏积极", f"股价 {price:.2f}元 在 {STRONG_BUY_THRESHOLD}-{NEUTRAL_HIGH}元区间，可择机建仓"
    elif price < WATCH_THRESHOLD:
        return "⚪ 观望", f"股价 {price:.2f}元 在 {NEUTRAL_HIGH}-{WATCH_THRESHOLD}元区间，等待回调"
    else:
        return "🔴 高位观望", f"股价 {price:.2f}元 > {WATCH_THRESHOLD}元，不建议追高"

def analyze_upside(price):
    upside_low = (TARGET_PRICE_LOW - price) / price * 100
    upside_high = (TARGET_PRICE_HIGH - price) / price * 100
    if upside_low > 0:
        return f"距离机构目标价 {TARGET_PRICE_LOW}-{TARGET_PRICE_HIGH}元，上涨空间 {upside_low:.1f}%-{upside_high:.1f}%"
    return f"当前价格已超过机构目标价下限 {TARGET_PRICE_LOW}元"

# ==================== 推送函数 ====================

def push_to_wechat(title, content):
    url = "http://www.pushplus.plus/send"
    data = {
        "token": PUSH_TOKEN,
        "title": title,
        "content": content,
        "template": "markdown"
    }
    try:
        resp = requests.post(url, json=data, timeout=10)
        result = resp.json()
        return result.get('code') == 200
    except Exception as e:
        print(f"推送失败: {e}")
        return False

# ==================== 主函数 ====================

def main():
    print(f"长城汽车行情监控启动 - {datetime.now()}")
    
    stock = get_stock_realtime(STOCK_CODE)
    if not stock:
        print("获取股票行情失败")
        return
    
    market = get_market_index()
    
    rating, reason = analyze_buy_rating(stock['price'])
    upside = analyze_upside(stock['price'])
    
    now = datetime.now().strftime("%Y年%m月%d日 %H:%M")
    
    market_str = ""
    if market:
        for name, data in market.items():
            emoji = "📈" if data['change_pct'] > 0 else "📉"
            market_str += f"- {name}：{data['price']:.2f} ({emoji} {data['change_pct']:+.2f}%)\n"
    
    report = f"""# 🚗 长城汽车每日行情监控

> 生成时间：{now}

## 📊 行情概览

| 项目 | 数值 |
|------|------|
| 股票 | {stock['name']}（{stock['code']}） |
| 最新价 | **{stock['price']:.2f}元** |
| 涨跌幅 | {stock['change_pct']:+.2f}% |
| 涨跌额 | {stock['change_amt']:+.2f}元 |
| 今开 | {stock['open']:.2f}元 |
| 最高 | {stock['high']:.2f}元 |
| 最低 | {stock['low']:.2f}元 |
| 昨收 | {stock['pre_close']:.2f}元 |

## 📈 大盘指数

{market_str if market_str else "获取失败"}

## 🎯 投资建议

**买入评级：{rating}**

{reason}

**空间分析：** {upside}

## 📋 估值参考

| 指标 | 当前值 | 5年分位 |
|------|--------|---------|
| PE-TTM | ~{PE_TTM_CURRENT}x | {PE_TTM_PERCENTILE}%分位 |
| PB | ~{PB_CURRENT}x | {PB_PERCENTILE}%分位 |

---

*GitHub Actions 自动推送*
"""
    
    title = f"【长城汽车】{stock['price']:.2f}元 {stock['change_pct']:+.2f}%"
    success = push_to_wechat(title, report)
    
    print(f"股票: {stock['name']} {stock['price']:.2f}元 ({stock['change_pct']:+.2f}%)")
    print(f"评级: {rating}")
    print(f"推送: {'成功' if success else '失败'}")

if __name__ == "__main__":
    main()
