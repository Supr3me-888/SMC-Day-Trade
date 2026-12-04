import re
import datetime
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
import yfinance as yf

# ==========================================
# 1. 頁面設定與「真．手機優先」暗黑 UI (TradingView App 風格)
# ==========================================
st.set_page_config(
    page_title="SMC 港美股手機實戰 App",
    page_icon="📱",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
    .block-container {
        padding-top: 0.75rem;
        padding-bottom: 4.5rem;
        padding-left: 0.7rem;
        padding-right: 0.7rem;
        max-width: 720px;
    }
    footer {visibility: hidden;}
    header[data-testid="stHeader"] {background: rgba(11,14,20,0.85); height: 2.6rem;}

    .stButton > button {
        min-height: 44px;
        border-radius: 10px;
        font-weight: 700;
        font-size: 0.92rem;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
        scrollbar-width: none;
        white-space: nowrap;
        padding: 4px 2px 8px 2px;
    }
    .stTabs [data-baseweb="tab-list"]::-webkit-scrollbar {display: none;}
    .stTabs [data-baseweb="tab"] {
        background-color: #131722;
        border: 1px solid #2A2E39;
        border-radius: 20px;
        padding: 8px 14px;
        color: #94A3B8;
        font-weight: 700;
        font-size: 0.85rem;
        flex-shrink: 0;
    }
    .stTabs [aria-selected="true"] {
        background-color: #2962FF !important;
        color: #FFFFFF !important;
        border-color: #2962FF !important;
    }

    .stock-card {
        background: linear-gradient(145deg, #131722 0%, #171C2B 100%);
        border: 1px solid #2A2E39;
        border-radius: 14px;
        padding: 13px 14px;
        margin-bottom: 10px;
    }
    .stock-card-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 6px;
    }
    .stock-sym {
        font-size: 1.08rem;
        font-weight: 800;
        color: #F8FAFC;
        letter-spacing: 0.2px;
    }
    .stock-name {
        font-size: 0.82rem;
        color: #94A3B8;
        margin-left: 6px;
        font-weight: 500;
    }
    .stock-price {
        font-size: 1.05rem;
        font-weight: 800;
        text-align: right;
    }
    .stock-chg-up {color: #26A69A; font-size: 0.82rem; font-weight: 700;}
    .stock-chg-dn {color: #EF5350; font-size: 0.82rem; font-weight: 700;}
    .stock-meta {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        margin-top: 6px;
        font-size: 0.76rem;
    }
    .pill {
        background: #1E2436;
        color: #CBD5E1;
        border: 1px solid #2E364D;
        padding: 2px 8px;
        border-radius: 999px;
        font-weight: 600;
    }
    .pill-hot {
        background: rgba(245, 158, 11, 0.18);
        color: #FBBF24;
        border: 1px solid rgba(245, 158, 11, 0.55);
    }
    .pill-bull {
        background: rgba(38, 166, 154, 0.16);
        color: #2DD4BF;
        border: 1px solid rgba(38, 166, 154, 0.5);
    }
    .pill-bear {
        background: rgba(239, 83, 80, 0.16);
        color: #F87171;
        border: 1px solid rgba(239, 83, 80, 0.5);
    }
    .pill-neu {
        background: rgba(148, 163, 184, 0.16);
        color: #CBD5E1;
        border: 1px solid rgba(148, 163, 184, 0.45);
    }
    .stock-levels {
        margin-top: 8px;
        padding-top: 7px;
        border-top: 1px dashed #2A2E39;
        font-size: 0.77rem;
        color: #94A3B8;
        display: flex;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 4px;
    }
    .tv-card {
        background-color: #131722;
        border: 1px solid #2A2E39;
        border-radius: 12px;
        padding: 13px 15px;
        margin-bottom: 10px;
        line-height: 1.65;
        font-size: 0.89rem;
    }
    .tf-card {
        background: #131722;
        border-left: 4px solid #2962FF;
        border-top: 1px solid #2A2E39;
        border-right: 1px solid #2A2E39;
        border-bottom: 1px solid #2A2E39;
        border-radius: 10px;
        padding: 12px 14px;
        margin-bottom: 10px;
        line-height: 1.65;
        font-size: 0.88rem;
    }
    .tf-card-bull {border-left-color: #26A69A;}
    .tf-card-bear {border-left-color: #EF5350;}
    .tf-card-neu {border-left-color: #F59E0B;}
    .tf-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 6px;
        font-weight: 800;
        font-size: 0.95rem;
        color: #F8FAFC;
    }
    .tv-badge-bull {
        display: inline-block; background: rgba(8,153,129,0.2); color: #26A69A;
        border: 1px solid #26A69A; padding: 2px 8px; border-radius: 6px;
        font-size: 0.76rem; font-weight: 700;
    }
    .tv-badge-bear {
        display: inline-block; background: rgba(242,54,69,0.2); color: #F23645;
        border: 1px solid #F23645; padding: 2px 8px; border-radius: 6px;
        font-size: 0.76rem; font-weight: 700;
    }
    .tv-badge-warn {
        display: inline-block; background: rgba(245,158,11,0.2); color: #F59E0B;
        border: 1px solid #F59E0B; padding: 2px 8px; border-radius: 6px;
        font-size: 0.76rem; font-weight: 700;
    }
    div[data-testid="stMetric"] {
        background: #131722;
        border: 1px solid #2A2E39;
        border-radius: 10px;
        padding: 8px 10px;
    }
    div[data-testid="stMetricValue"] {font-size: 1.2rem;}
    div[data-testid="stMetricLabel"] {font-size: 0.76rem;}
</style>
""", unsafe_allow_html=True)

# 顏色常數
BULL = "#26A69A"
BEAR = "#EF5350"
BG = "#0B0E14"
GRID = "#1E222D"
BLUE_FILL = "rgba(41, 98, 255, 0.22)"
YELLOW_FILL = "rgba(245, 158, 11, 0.22)"
GREEN_FILL = "rgba(38, 166, 154, 0.20)"
RED_FILL = "rgba(239, 83, 80, 0.20)"

# 港美股高流通核心觀察池
US_CORE_POOL = [
    "SPY", "QQQ", "NVDA", "TSLA", "AAPL", "MSFT", "META", "AMZN",
    "AMD", "PLTR", "COIN", "NFLX", "GOOGL", "AVGO", "MSTR", "MU",
    "IBIT", "SOXL", "CRWD", "PANW", "SMCI", "ARM", "INTC", "BABA",
]

HK_NAME_MAP = {
    "0700.HK": ("騰訊", 100),
    "9988.HK": ("阿里巴巴", 100),
    "3690.HK": ("美團", 100),
    "1810.HK": ("小米", 200),
    "1211.HK": ("比亞迪", 500),
    "0981.HK": ("中芯國際", 500),
    "0388.HK": ("港交所", 100),
    "0005.HK": ("匯豐控股", 400),
    "9618.HK": ("京東", 50),
    "9888.HK": ("百度", 50),
    "1024.HK": ("快手", 100),
    "9999.HK": ("網易", 100),
    "9868.HK": ("小鵬汽車", 100),
    "2015.HK": ("理想汽車", 100),
    "0941.HK": ("中國移動", 500),
    "1299.HK": ("友邦保險", 200),
    "0883.HK": ("中海油", 1000),
    "2318.HK": ("中國平安", 500),
    "2800.HK": ("盈富基金", 500),
    "3033.HK": ("南方恒生科技", 200),
    "0992.HK": ("聯想集團", 2000),
    "1347.HK": ("華虹半導體", 1000),
    "0175.HK": ("吉利汽車", 1000),
    "3968.HK": ("招商銀行", 500),
}
HK_CORE_POOL = list(HK_NAME_MAP.keys())

CATALYST_RULES = {
    "📊 業績/指引": ["earnings", "guidance", "q1", "q2", "q3", "q4", "revenue", "eps", "beats", "misses", "profit", "outlook", "業績", "盈利", "盈喜", "盈警", "營收"],
    "🏦 大行評級": ["upgrade", "downgrade", "price target", "goldman", "morgan stanley", "jpmorgan", "analyst", "rating", "overweight", "underweight", "大行", "目標價", "評級", "高盛", "摩通"],
    "🤖 AI/晶片/科技": ["ai", "chip", "gpu", "nvidia", "quantum", "cyber", "cloud", "data center", "robotaxi", "autonomous", "晶片", "半導體", "人工智能", "大模型"],
    "🏛️ 宏觀/政策": ["fed", "tariff", "jobs", "nfp", "cpi", "rate", "china", "sec", "fda", "stimulus", "antitrust", "政策", "減息", "關稅", "北水", "人行"],
    "💥 併購/資本動作": ["merger", "acquire", "buyout", "buyback", "contract", "deal", "offering", "dilution", "split", "回購", "配股", "收購", "中標", "合作"],
}

BULLISH_NEWS_KW = [
    "beat", "beats", "surge", "surges", "soar", "soars", "rally", "rallies", "jump", "jumps",
    "upgrade", "upgrades", "raised", "raises", "buyback", "record", "breakout", "strong",
    "approval", "approved", "partnership", "contract", "deal", "outperform", "bullish",
    "growth", "profit", "tactical buy", "higher", "gains",
    "盈喜", "勝預期", "上調", "回購", "急升", "勁升", "突破", "創新高", "利好", "大增", "增持",
]

BEARISH_NEWS_KW = [
    "miss", "misses", "plunge", "plunges", "sink", "sinks", "crash", "tumble", "tumbles",
    "drop", "drops", "slump", "downgrade", "downgrades", "cut", "cuts", "lowered", "weak",
    "warning", "lawsuit", "probe", "investigation", "recall", "tariff", "ban", "offering",
    "dilution", "bearish", "underperform", "loss", "layoff", "selloff", "falls", "fell",
    "盈警", "遜預期", "下調", "配股", "減持", "急跌", "插水", "訴訟", "調查", "召回", "利淡", "虧損",
]


def _md_to_html(text):
    text = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`(.*?)`", r"<code>\1</code>", text)
    return text


def normalize_ticker(raw_sym, market):
    s = raw_sym.strip().upper()
    if not s:
        return ""
    if market == "HK":
        base = s.replace(".HK", "")
        if base.isdigit():
            return f"{base.zfill(4)}.HK"
        return s if s.endswith(".HK") else f"{s}.HK"
    return s.replace(".US", "")


def get_stock_display_name(ticker, market):
    if market == "HK":
        return HK_NAME_MAP.get(ticker, (ticker.replace(".HK", ""), 100))[0]
    return ""


# ==========================================
# 2. 共用手機 K 線繪圖函數
# ==========================================
def make_candle_fig(candles, title="", height=330, unlock_zoom=False):
    x = [c[0] for c in candles]
    o = [c[1] for c in candles]
    h = [c[2] for c in candles]
    l = [c[3] for c in candles]
    cl = [c[4] for c in candles]

    fig = go.Figure(
        data=[
            go.Candlestick(
                x=x, open=o, high=h, low=l, close=cl,
                increasing=dict(line=dict(color=BULL, width=1.4), fillcolor=BULL),
                decreasing=dict(line=dict(color=BEAR, width=1.4), fillcolor=BEAR),
                name="Price",
            )
        ]
    )
    fig.update_layout(
        title=dict(text=title, font=dict(size=13, color="#E2E8F0"), x=0.02, y=0.96),
        paper_bgcolor=BG, plot_bgcolor=BG, height=height,
        margin=dict(l=4, r=42, t=34, b=24),
        xaxis=dict(rangeslider=dict(visible=False), gridcolor=GRID, tickfont=dict(color="#94A3B8", size=9), fixedrange=not unlock_zoom),
        yaxis=dict(side="right", gridcolor=GRID, tickfont=dict(color="#94A3B8", size=9), fixedrange=not unlock_zoom),
        showlegend=False, dragmode="pan" if unlock_zoom else False, hovermode="x unified",
    )
    return fig


def render_chart(fig, unlock_zoom=False):
    st.plotly_chart(
        fig,
        use_container_width=True,
        config={"displayModeBar": unlock_zoom, "scrollZoom": unlock_zoom},
    )


# ==========================================
# 3. Yahoo Finance 港美股雙市場數據 + 新聞引擎
# ==========================================
@st.cache_data(ttl=300, show_spinner=False)
def discover_hot_tickers(market="US"):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    found = []

    if market == "HK":
        try:
            r = requests.get("https://query1.finance.yahoo.com/v1/finance/trending/HK?count=20", headers=headers, timeout=6)
            if r.status_code == 200:
                quotes = r.json().get("finance", {}).get("result", [{}])[0].get("quotes", [])
                for q in quotes:
                    sym = q.get("symbol", "")
                    if sym.endswith(".HK") and sym.replace(".HK", "").isdigit():
                        found.append(normalize_ticker(sym, "HK"))
        except Exception:
            pass
        merged = list(dict.fromkeys(found + HK_CORE_POOL))
        return tuple(merged[:28])
    else:
        try:
            r = requests.get("https://query1.finance.yahoo.com/v1/finance/trending/US?count=20", headers=headers, timeout=6)
            if r.status_code == 200:
                quotes = r.json().get("finance", {}).get("result", [{}])[0].get("quotes", [])
                for q in quotes:
                    sym = q.get("symbol", "")
                    if sym.isalpha() and 1 <= len(sym) <= 5:
                        found.append(sym.upper())
        except Exception:
            pass

        for scr_id in ("most_actives", "day_gainers", "day_losers"):
            try:
                url = f"https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?scrIds={scr_id}&count=12"
                r = requests.get(url, headers=headers, timeout=6)
                if r.status_code == 200:
                    quotes = r.json().get("finance", {}).get("result", [{}])[0].get("quotes", [])
                    for q in quotes:
                        sym = q.get("symbol", "")
                        price = q.get("regularMarketPrice", 0) or 0
                        if sym.isalpha() and 1 <= len(sym) <= 5 and price >= 5:
                            found.append(sym.upper())
            except Exception:
                pass

        merged = list(dict.fromkeys(found + US_CORE_POOL))
        return tuple(merged[:32])


def _extract_ticker_df(raw_df, ticker):
    if raw_df is None or raw_df.empty:
        return pd.DataFrame()
    if isinstance(raw_df.columns, pd.MultiIndex):
        lvl0 = raw_df.columns.get_level_values(0)
        lvl1 = raw_df.columns.get_level_values(1)
        if ticker in lvl0:
            df = raw_df[ticker].copy()
        elif ticker in lvl1:
            df = raw_df.xs(ticker, axis=1, level=1).copy()
        else:
            return pd.DataFrame()
    else:
        df = raw_df.copy()

    df = df.loc[:, ~df.columns.duplicated()]
    needed = ["Open", "High", "Low", "Close", "Volume"]
    if not all(col in df.columns for col in needed):
        return pd.DataFrame()
    return df[needed].dropna(subset=["Close"])


def _to_market_tz(df, market):
    if df.empty:
        return df
    tz_name = "Asia/Hong_Kong" if market == "HK" else "America/New_York"
    df = df.copy()
    idx = pd.to_datetime(df.index)
    if idx.tz is None:
        idx = idx.tz_localize("UTC").tz_convert(tz_name)
    else:
        idx = idx.tz_convert(tz_name)
    df.index = idx
    return df


def _parse_single_ticker_news(ticker):
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    recent_24h = 0
    tags = set()
    headlines = []

    try:
        raw_news = yf.Ticker(ticker).news or []
        for item in raw_news[:10]:
            content = item.get("content") if isinstance(item.get("content"), dict) else item
            title = content.get("title") or item.get("title") or ""
            link = (
                (content.get("canonicalUrl") or {}).get("url")
                or (content.get("clickThroughUrl") or {}).get("url")
                or item.get("link")
                or ""
            )
            publisher = (
                (content.get("provider") or {}).get("displayName")
                or item.get("publisher")
                or "Yahoo Finance"
            )

            pub_dt = None
            pub_str = content.get("pubDate")
            if pub_str:
                try:
                    pub_dt = datetime.datetime.fromisoformat(pub_str.replace("Z", "+00:00"))
                except Exception:
                    pub_dt = None
            elif item.get("providerPublishTime"):
                try:
                    pub_dt = datetime.datetime.fromtimestamp(int(item["providerPublishTime"]), tz=datetime.timezone.utc)
                except Exception:
                    pub_dt = None

            hours_ago = (now_utc - pub_dt).total_seconds() / 3600.0 if pub_dt else 999.0
            is_fresh = hours_ago <= 24.0
            if is_fresh:
                recent_24h += 1

            lower_t = title.lower()
            item_tags = []
            for tag_name, kw_list in CATALYST_RULES.items():
                if any(kw in lower_t for kw in kw_list):
                    item_tags.append(tag_name)
                    if is_fresh or len(headlines) < 3:
                        tags.add(tag_name)

            b_hits = sum(1 for kw in BULLISH_NEWS_KW if kw in lower_t)
            s_hits = sum(1 for kw in BEARISH_NEWS_KW if kw in lower_t)
            if b_hits > s_hits:
                sent = "bull"
            elif s_hits > b_hits:
                sent = "bear"
            else:
                sent = "neu"

            if title:
                age_txt = f"{max(1, int(hours_ago))}h前" if hours_ago < 48 else "2日前+"
                headlines.append({
                    "title": title, "publisher": publisher, "age": age_txt,
                    "link": link, "fresh": is_fresh, "sent": sent, "tags": item_tags,
                })
    except Exception:
        pass

    return {
        "ticker": ticker,
        "news_24h": recent_24h,
        "catalysts": " / ".join(sorted(tags)[:2]) if tags else "一般資訊",
        "headlines": headlines[:6],
    }


@st.cache_data(ttl=180, show_spinner=False)
def run_smc_heat_screener(tickers_tuple, market="US"):
    tickers = list(tickers_tuple)
    if not tickers:
        return pd.DataFrame(), {}

    daily_raw = yf.download(
        tickers=tickers, period="1mo", interval="1d",
        group_by="ticker", auto_adjust=False, progress=False, threads=True,
    )
    intraday_raw = yf.download(
        tickers=tickers, period="5d", interval="5m", prepost=(market == "US"),
        group_by="ticker", auto_adjust=False, progress=False, threads=True,
    )

    tz_label = "HKT" if market == "HK" else "ET"
    prelim = []

    for t in tickers:
        d_df = _extract_ticker_df(daily_raw, t)
        i_df = _to_market_tz(_extract_ticker_df(intraday_raw, t), market)
        if d_df.empty or len(d_df) < 5 or i_df.empty:
            continue

        high_s, low_s, prev_c_s = d_df["High"], d_df["Low"], d_df["Close"].shift(1)
        tr = pd.concat([(high_s - low_s), (high_s - prev_c_s).abs(), (low_s - prev_c_s).abs()], axis=1).max(axis=1)
        atr_14 = float(tr.tail(14).mean())
        avg_vol_20 = float(d_df["Volume"].tail(20).mean())
        last_day_vol = float(d_df["Volume"].iloc[-1])
        rvol = (last_day_vol / avg_vol_20) if avg_vol_20 > 0 else 1.0

        dates = sorted(set(i_df.index.date))
        latest_date = dates[-1]
        today_bars = i_df[i_df.index.date == latest_date]

        if market == "HK":
            sess_bars = today_bars.between_time("09:30", "10:00")
            prev_rth = pd.DataFrame()
            for dt in reversed(dates[:-1]):
                cand = i_df[i_df.index.date == dt]
                if not cand.empty:
                    prev_rth = cand
                    break
        else:
            sess_bars = today_bars.between_time("04:00", "09:29")
            prev_rth = pd.DataFrame()
            for dt in reversed(dates[:-1]):
                cand = i_df[i_df.index.date == dt].between_time("09:30", "15:59")
                if not cand.empty:
                    prev_rth = cand
                    break

        if not prev_rth.empty:
            prev_close = float(prev_rth["Close"].iloc[-1])
            pdh = float(prev_rth["High"].max())
            pdl = float(prev_rth["Low"].min())
        else:
            prev_close = float(d_df["Close"].iloc[-2])
            pdh = float(d_df["High"].iloc[-2])
            pdl = float(d_df["Low"].iloc[-2])

        curr_price = float(i_df["Close"].iloc[-1])
        dollar_vol_m = (avg_vol_20 * curr_price) / 1e6
        last_time_str = i_df.index[-1].strftime(f"%m-%d %H:%M {tz_label}")
        chg_pct = (curr_price - prev_close) / prev_close * 100.0
        atr_pct = (atr_14 / prev_close) * 100.0

        sess_h = float(sess_bars["High"].max()) if not sess_bars.empty else np.nan
        sess_l = float(sess_bars["Low"].min()) if not sess_bars.empty else np.nan

        ema5 = float(d_df["Close"].ewm(span=5, adjust=False).mean().iloc[-1])
        eq_50 = (pdh + pdl) / 2.0
        if curr_price > pdh:
            smc_zone = "🔥 升穿 PDH (掃買方流動性)"
        elif curr_price < pdl:
            smc_zone = "⚠️ 跌穿 PDL (掃賣方流動性)"
        elif curr_price >= eq_50:
            smc_zone = "🔴 Premium 溢價區"
        else:
            smc_zone = "🟢 Discount 折價區"

        prelim.append({
            "ticker": t, "name": get_stock_display_name(t, market),
            "curr_price": curr_price, "chg_pct": chg_pct,
            "avg_vol_20": avg_vol_20, "dollar_vol_m": dollar_vol_m,
            "rvol": rvol, "atr_pct": atr_pct,
            "pdh": pdh, "pdl": pdl, "sess_h": sess_h, "sess_l": sess_l,
            "bias": "🟢 偏多" if curr_price >= ema5 else "🔴 偏空",
            "smc_zone": smc_zone, "last_time": last_time_str,
        })

    news_map = {}
    with ThreadPoolExecutor(max_workers=6) as ex:
        for res in ex.map(_parse_single_ticker_news, [p["ticker"] for p in prelim]):
            news_map[res["ticker"]] = res

    rows = []
    for p in prelim:
        t = p["ticker"]
        n_info = news_map.get(t, {"news_24h": 0, "catalysts": "一般資訊", "headlines": []})
        news_24h = n_info["news_24h"]
        catalysts = n_info["catalysts"]

        liq_score = 0
        if market == "HK":
            if p["curr_price"] >= 5:
                liq_score += 10
            if p["dollar_vol_m"] >= 1500:
                liq_score += 25
            elif p["dollar_vol_m"] >= 500:
                liq_score += 18
            elif p["dollar_vol_m"] >= 150:
                liq_score += 10
        else:
            if p["curr_price"] >= 10:
                liq_score += 10
            if p["avg_vol_20"] >= 15_000_000:
                liq_score += 15
            elif p["avg_vol_20"] >= 5_000_000:
                liq_score += 10
            elif p["avg_vol_20"] >= 2_000_000:
                liq_score += 5
            if p["dollar_vol_m"] >= 500:
                liq_score += 10
            elif p["dollar_vol_m"] >= 150:
                liq_score += 5

        move_score = min(12, int(p["atr_pct"] * 3)) + min(10, int(abs(p["chg_pct"]) * 2.5))
        if p["rvol"] >= 1.5:
            move_score += 8
        elif p["rvol"] >= 1.15:
            move_score += 4

        news_score = min(20, news_24h * 5) + (15 if catalysts != "一般資訊" else 0)
        heat_total = min(100, liq_score + move_score + news_score)

        rows.append({
            "代碼": t,
            "名稱": p["name"],
            "SMC 熱度分": heat_total,
            "現價": round(p["curr_price"], 2),
            "漲跌%": round(p["chg_pct"], 2),
            "24H新聞": news_24h,
            "催化劑標籤": catalysts,
            "RVOL": round(p["rvol"], 2),
            "日均量(M)": round(p["avg_vol_20"] / 1e6, 1),
            "日均額(M)": round(p["dollar_vol_m"], 0),
            "ATR%": round(p["atr_pct"], 2),
            "趨勢偏向": p["bias"],
            "SMC 位置": p["smc_zone"],
            "PDH": round(p["pdh"], 2),
            "PDL": round(p["pdl"], 2),
            "SESS_H": round(p["sess_h"], 2) if not np.isnan(p["sess_h"]) else np.nan,
            "SESS_L": round(p["sess_l"], 2) if not np.isnan(p["sess_l"]) else np.nan,
            "最後更新": p["last_time"],
        })

    df_out = pd.DataFrame(rows)
    if not df_out.empty:
        df_out = df_out.sort_values(by=["SMC 熱度分", "日均額(M)"], ascending=[False, False]).reset_index(drop=True)
    return df_out, news_map


# ==========================================
# 4. 四週期 (1H / 15M / 5M / 1M) 廣東話 SMC 技術分析 + 新聞催化劑解讀引擎
# ==========================================
@st.cache_data(ttl=120, show_spinner=False)
def fetch_mtf_bundle(ticker, market="US"):
    """並行抓取單隻股票嘅 1h / 15m / 5m / 1m K 線，供畫圖與 4 週期分析共用"""
    specs = {
        "1h": "1mo",
        "15m": "5d",
        "5m": "5d",
        "1m": "2d",
    }

    def _one(tf_period):
        tf, prd = tf_period
        try:
            raw = yf.download(
                tickers=ticker, period=prd, interval=tf,
                prepost=(market == "US"), auto_adjust=False, progress=False,
            )
            return tf, _to_market_tz(_extract_ticker_df(raw, ticker), market)
        except Exception:
            return tf, pd.DataFrame()

    out = {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        for tf, df in ex.map(_one, specs.items()):
            out[tf] = df
    return out


def analyze_single_tf_cantonese(df, tf_key, ccy="$"):
    """針對單一時間週期計出 SMC 結構、Sweep、FVG、OB、折價區，輸出地道廣東話文字分析"""
    role_map = {
        "1h": ("1H 大級別 (HTF)", "定今日大方向與主力埋伏區"),
        "15m": ("15M 中級別 (MTF)", "觀察掃流動性 (Sweep) 與日內結構"),
        "5m": ("5M 微觀確認", "捕捉動能爆發與 CHoCH 轉勢確認"),
        "1m": ("1M 精準執行 (LTF)", "搵最新 FVG/OB 掛單入場位與止損參考"),
    }
    tf_title, tf_role = role_map[tf_key]

    if df is None or len(df) < 12:
        return {
            "tf": tf_key, "title": tf_title, "role": tf_role,
            "bias_code": "neu", "bias_badge": "⚪ 數據不足",
            "summary": f"暫時未抓到足夠嘅 {tf_key.upper()} K 線數據（可能啱啱休市或 Yahoo Finance 延遲），建議轉睇其他週期。",
            "details": [], "bull_zone": None, "bear_zone": None, "sweep_note": "",
        }

    sub = df.tail(60).copy()
    opens = sub["Open"].values
    highs = sub["High"].values
    lows = sub["Low"].values
    closes = sub["Close"].values
    n = len(sub)
    curr = float(closes[-1])

    # 1) 搵結構轉折點 (Swing Highs / Swing Lows)
    w = 2 if n >= 20 else 1
    swing_h = []
    swing_l = []
    for i in range(w, n - w):
        if highs[i] == np.max(highs[i - w : i + w + 1]):
            swing_h.append((i, float(highs[i])))
        if lows[i] == np.min(lows[i - w : i + w + 1]):
            swing_l.append((i, float(lows[i])))

    last_sh = swing_h[-1][1] if swing_h else float(np.max(highs[:-1]))
    prev_sh = swing_h[-2][1] if len(swing_h) >= 2 else last_sh
    last_sl = swing_l[-1][1] if swing_l else float(np.min(lows[:-1]))
    prev_sl = swing_l[-2][1] if len(swing_l) >= 2 else last_sl

    # 2) EMA 動能 + 結構判斷 (HH/HL vs LH/LL + BOS/CHoCH)
    ema9 = float(sub["Close"].ewm(span=9, adjust=False).mean().iloc[-1])
    ema21 = float(sub["Close"].ewm(span=21, adjust=False).mean().iloc[-1])

    score = 0
    struct_parts = []
    if len(swing_h) >= 2 and len(swing_l) >= 2:
        if last_sh > prev_sh and last_sl > prev_sl:
            score += 2
            struct_parts.append(f"走緊標準上升結構（HH {ccy}{last_sh:.2f} / HL {ccy}{last_sl:.2f}）")
        elif last_sh < prev_sh and last_sl < prev_sl:
            score -= 2
            struct_parts.append(f"走緊標準下跌結構（LH {ccy}{last_sh:.2f} / LL {ccy}{last_sl:.2f}）")
        else:
            struct_parts.append(f"結構處於區間震盪（高點 {ccy}{last_sh:.2f} / 低點 {ccy}{last_sl:.2f}）")

    recent_c = closes[-4:]
    recent_h = highs[-4:]
    recent_l = lows[-4:]
    sweep_note = ""

    if np.any(recent_c > last_sh):
        score += 2
        struct_parts.append(f"剛以<b>實體突破前高 {ccy}{last_sh:.2f}（向上 BOS / CHoCH）</b>，買盤動能強")
    elif np.any(recent_h > last_sh) and curr <= last_sh:
        score -= 1
        sweep_note = f"⚡ 上影線剛拮穿前高 {ccy}{last_sh:.2f} 後收回（疑似<b>掃買方流動性 BSL Sweep</b>，提防誘多回吐）"
    elif np.any(recent_c < last_sl):
        score -= 2
        struct_parts.append(f"剛以<b>實體跌穿前低 {ccy}{last_sl:.2f}（向下 BOS / CHoCH）</b>，沽壓主導")
    elif np.any(recent_l < last_sl) and curr >= last_sl:
        score += 1
        sweep_note = f"⚡ 下影線剛插穿前低 {ccy}{last_sl:.2f} 後迅速收回（疑似<b>掃賣方流動性 SSL Sweep</b>，大戶吸籌反彈訊號）"

    if curr > ema9 > ema21:
        score += 1
    elif curr < ema9 < ema21:
        score -= 1

    # 3) 計算 50% 折價 / 溢價區
    range_h = float(np.max(highs[-35:]))
    range_l = float(np.min(lows[-35:]))
    rng = max(range_h - range_l, 1e-6)
    pos_pct = (curr - range_l) / rng * 100.0
    eq_50 = (range_h + range_l) / 2.0

    if pos_pct <= 45:
        zone_txt = f"<b>Discount 折價區（{pos_pct:.0f}%，低於均衡點 {ccy}{eq_50:.2f}）</b>，做多性價比高"
    elif pos_pct >= 55:
        zone_txt = f"<b>Premium 溢價區（{pos_pct:.0f}%，高於均衡點 {ccy}{eq_50:.2f}）</b>，做多太貴唔好高追，適合等回調或做空"
    else:
        zone_txt = f"<b>50% 均衡區（{pos_pct:.0f}%，接近 {ccy}{eq_50:.2f}）</b>，方向博弈中"

    # 4) 搵最近未完全填補嘅 Bullish / Bearish FVG
    bull_fvg = None
    bear_fvg = None
    for i in range(n - 2, 0, -1):
        min_gap = closes[i] * 0.0008
        if bull_fvg is None and lows[i + 1] > highs[i - 1] + min_gap:
            g_low, g_high = float(highs[i - 1]), float(lows[i + 1])
            if np.min(lows[i + 1 :]) > g_low:
                bull_fvg = (g_low, g_high)
        if bear_fvg is None and highs[i + 1] < lows[i - 1] - min_gap:
            g_low, g_high = float(highs[i + 1]), float(lows[i - 1])
            if np.max(highs[i + 1 :]) < g_high:
                bear_fvg = (g_low, g_high)
        if bull_fvg and bear_fvg:
            break

    # 5) 搵最近強勢動能起漲/起跌前嘅 Order Block (OB)
    bull_ob = None
    bear_ob = None
    avg_body = float(np.mean(np.abs(closes - opens)))
    for i in range(n - 2, 1, -1):
        body = abs(closes[i] - opens[i])
        if body >= avg_body * 1.4:
            if bull_ob is None and closes[i] > opens[i]:
                for j in range(i - 1, max(-1, i - 4), -1):
                    if closes[j] < opens[j]:
                        ob_l, ob_h = float(lows[j]), float(highs[j])
                        if curr >= ob_l:
                            bull_ob = (ob_l, ob_h)
                        break
            if bear_ob is None and closes[i] < opens[i]:
                for j in range(i - 1, max(-1, i - 4), -1):
                    if closes[j] > opens[j]:
                        ob_l, ob_h = float(lows[j]), float(highs[j])
                        if curr <= ob_h:
                            bear_ob = (ob_l, ob_h)
                        break
        if bull_ob and bear_ob:
            break

    # 6) 判定該週期最終偏向
    if score >= 2:
        bias_code, bias_badge = "bull", "🟢 睇升 (偏多)"
    elif score <= -2:
        bias_code, bias_badge = "bear", "🔴 睇跌 (偏空)"
    else:
        bias_code, bias_badge = "neu", "🟡 震盪 / 等確認"

    # 7) 組合地道廣東話文字解說
    details = []
    details.append("• **結構走勢**：" + "；".join(struct_parts) + "。")
    if sweep_note:
        details.append(f"• **流動性異動**：{sweep_note}。")
    details.append(f"• **折價 / 溢價位置**：現價 {ccy}{curr:.2f} 處於{zone_txt}。")

    if bias_code == "bull":
        key_zone_parts = []
        if bull_fvg:
            key_zone_parts.append(f"Bullish FVG `{ccy}{bull_fvg[0]:.2f}–{ccy}{bull_fvg[1]:.2f}`")
        if bull_ob:
            key_zone_parts.append(f"Bullish OB `{ccy}{bull_ob[0]:.2f}–{ccy}{bull_ob[1]:.2f}`")
        if key_zone_parts:
            details.append("• **多頭接貨區**：留意回踩 " + " ／ ".join(key_zone_parts) + f"，防守低點參考 `{ccy}{last_sl:.2f}`。")
        else:
            details.append(f"• **多頭防守位**：暫無明顯新缺口，短線防守低點睇 `{ccy}{last_sl:.2f}`，上方阻力/目標睇 `{ccy}{last_sh:.2f}`。")
    elif bias_code == "bear":
        key_zone_parts = []
        if bear_fvg:
            key_zone_parts.append(f"Bearish FVG `{ccy}{bear_fvg[0]:.2f}–{ccy}{bear_fvg[1]:.2f}`")
        if bear_ob:
            key_zone_parts.append(f"Bearish OB `{ccy}{bear_ob[0]:.2f}–{ccy}{bear_ob[1]:.2f}`")
        if key_zone_parts:
            details.append("• **空頭壓制區**：留意反彈入 " + " ／ ".join(key_zone_parts) + f" 受阻做空，防守高點參考 `{ccy}{last_sh:.2f}`。")
        else:
            details.append(f"• **空頭防守位**：反彈唔穿 `{ccy}{last_sh:.2f}` 維持偏空，下方目標流動性睇 `{ccy}{last_sl:.2f}`。")
    else:
        zones_txt = []
        if bull_fvg:
            zones_txt.append(f"下方撐位 FVG `{ccy}{bull_fvg[0]:.2f}–{ccy}{bull_fvg[1]:.2f}`")
        if bear_fvg:
            zones_txt.append(f"上方阻力 FVG `{ccy}{bear_fvg[0]:.2f}–{ccy}{bear_fvg[1]:.2f}`")
        extra_z = "；" + "，".join(zones_txt) if zones_txt else ""
        details.append(f"• **操作提示**：區間未出明確單邊，忍手等實體升穿 `{ccy}{last_sh:.2f}` 或跌穿 `{ccy}{last_sl:.2f}` 先跟進{extra_z}。")

    return {
        "tf": tf_key,
        "title": tf_title,
        "role": tf_role,
        "bias_code": bias_code,
        "bias_badge": bias_badge,
        "score": score,
        "details": details,
        "bull_zone": bull_fvg or bull_ob,
        "bear_zone": bear_fvg or bear_ob,
        "last_sh": last_sh,
        "last_sl": last_sl,
        "sweep_note": sweep_note,
    }


def analyze_news_impact_cantonese(news_info, ticker, chg_pct):
    """將 Yahoo Finance 催化劑新聞轉化成廣東話「影響與操作解讀」"""
    headlines = news_info.get("headlines", []) if news_info else []
    news_24h = news_info.get("news_24h", 0) if news_info else 0
    catalysts = news_info.get("catalysts", "一般資訊") if news_info else "一般資訊"

    if not headlines:
        return {
            "sent_code": "neu",
            "sent_badge": "⚪ 暫無重大消息",
            "impact_text": (
                f"過去 24 小時 Yahoo Finance 未錄得 {ticker} 嘅重大突發新聞，今日走勢主要跟隨大盤資金流與純技術面流動性運行。"
                "冇重磅消息催化下，**切忌高追突破**，集中做掃完 PDH/PDL 或盤前高低點後嘅區間反轉單會更穩陣。"
            ),
            "catalyst_tags": "純技術 / 跟大市",
        }

    bull_cnt = sum(1 for h in headlines if h["sent"] == "bull")
    bear_cnt = sum(1 for h in headlines if h["sent"] == "bear")
    fresh_cnt = sum(1 for h in headlines if h["fresh"])

    if bull_cnt > bear_cnt:
        sent_code, sent_badge = "bull", f"🟢 消息偏利好（利好 {bull_cnt} / 利淡 {bear_cnt}）"
    elif bear_cnt > bull_cnt:
        sent_code, sent_badge = "bear", f"🔴 消息偏利淡（利淡 {bear_cnt} / 利好 {bull_cnt}）"
    else:
        sent_code, sent_badge = "neu", f"🟡 多空交織 / 中性（24H 共 {news_24h} 則）"

    lines = []
    lines.append(f"過去 24 小時內有 **{fresh_cnt} 則**新消息，核心催化劑屬於 **{catalysts}**。")

    if "業績" in catalysts:
        lines.append("• **催化劑影響**：業績 / 營收指引係機構重新定價嘅最強引擎，開市極易出現跳空同巨型 FVG，波幅會明顯放大，切記用細倉位並等 15M/5M 結構走穩先入場。")
    elif "大行評級" in catalysts:
        lines.append("• **催化劑影響**：大行調整評級或目標價會吸引早盤散戶追價，機構好常喺開市頭 15 分鐘借消息反向掃一次止損（Judas Swing）先沿評級方向行。")
    elif "AI" in catalysts:
        lines.append("• **催化劑影響**：AI / 晶片題材資金熱度極高、板塊聯動強，可同時對照納指（QQQ）或龍頭 NVDA 走勢做共振確認。")
    elif "宏觀" in catalysts:
        lines.append("• **催化劑影響**：屬於政策 / 宏觀消息驅動，容易出現上下插針雙向掃流動性，止損必須放喺結構極值外少少。")
    elif "併購" in catalysts:
        lines.append("• **催化劑影響**：回購、配股或併購消息對股價衝擊直接，特別係「配股/增發」通常會形成極強 Bearish OB 壓制位。")
    else:
        lines.append("• **催化劑影響**：以日常市場報導為主，未見極端單邊核彈消息，走勢會較尊重傳統 OB / FVG 技術位。")

    if sent_code == "bull" and chg_pct < -1.0:
        lines.append("• **⚠️ 價聞背馳警號**：新聞表面偏利好，但股價反而跌緊（疑似「好消息出貨 / Sell the News」），千祈唔好只睇新聞盲目撈底，必須等 15M/5M 出實體 CHoCH！")
    elif sent_code == "bear" and chg_pct > 1.0:
        lines.append("• **⚡ 利淡不跌警號**：新聞偏利淡但股價照升（疑似大戶借壞消息吸貨 / 夾空頭），做空要極度小心，留意上方 BSL 隨時被暴力掃穿。")
    elif sent_code == "bull" and chg_pct >= 0:
        lines.append("• **✅ 價聞共振**：利好催化劑配合股價偏強，順勢等回調入折價區 FVG / OB 做多勝率最高。")
    elif sent_code == "bear" and chg_pct <= 0:
        lines.append("• **✅ 價聞共振**：利淡消息配合沽壓，切忌手痕接飛刀，耐心等反彈入溢價區 Bearish OB 順勢做空或觀望。")

    return {
        "sent_code": sent_code,
        "sent_badge": sent_badge,
        "impact_text": "<br>".join(lines),
        "catalyst_tags": catalysts,
    }


def synthesize_mtf_verdict(tf_reports, news_report, ccy="$"):
    """綜合 1H / 15M / 5M / 1M + 新聞情緒，輸出最終一句話睇升/睇跌同實戰劇本"""
    weights = {"1h": 4, "15m": 3, "5m": 2, "1m": 1}
    total = 0
    for k, w in weights.items():
        code = tf_reports[k]["bias_code"]
        if code == "bull":
            total += w
        elif code == "bear":
            total -= w

    if news_report["sent_code"] == "bull":
        total += 1
    elif news_report["sent_code"] == "bear":
        total -= 1

    r1h = tf_reports["1h"]
    r15m = tf_reports["15m"]

    if total >= 6:
        verdict = "🟢 強烈睇升（多週期共振偏多）"
        v_cls = "tv-badge-bull"
        zone = r15m.get("bull_zone") or r1h.get("bull_zone")
        z_txt = f"{ccy}{zone[0]:.2f}–{ccy}{zone[1]:.2f}" if zone else "15M 回調折價區"
        plan = f"大細週期一致偏多，**只搵回調做多，唔好逆勢摸頂**。重點等價格回踩 `{z_txt}`，喺 1M/5M 見到掃低點＋陽燭實體 CHoCH 就掛 Limit 單上車。"
    elif total >= 2:
        verdict = "🟢 溫和睇升（偏多但有短線回調）"
        v_cls = "tv-badge-bull"
        plan = "大方向仍偏多，但小週期正震盪或回調消化獲利盤。**千祈唔好市價高追**，耐心等 15M/5M 跌落折價區掃完止損再轉強先跟車。"
    elif total <= -6:
        verdict = "🔴 強烈睇跌（多週期共振偏空）"
        v_cls = "tv-badge-bear"
        zone = r15m.get("bear_zone") or r1h.get("bear_zone")
        z_txt = f"{ccy}{zone[0]:.2f}–{ccy}{zone[1]:.2f}" if zone else "15M 反彈溢價區"
        plan = f"大細週期全面轉弱，**千祈唔好接飛刀撈底**。做空等反彈入 `{z_txt}` 並在 1M/5M 出陰燭實體 CHoCH 順勢沽；只做多嘅話今日建議忍手觀望。"
    elif total <= -2:
        verdict = "🔴 溫和睇跌（偏空震盪）"
        v_cls = "tv-badge-bear"
        plan = "整體受壓但短線有反彈抽水，提防假反彈誘多。等反彈去上方溢價區 Bearish OB / FVG 睇有冇上影線拒升再決定。"
    else:
        verdict = "🟡 多空分歧 / 區間震盪（忍手等突破）"
        v_cls = "tv-badge-warn"
        plan = f"大細週期方向唔一致（例如 1H 升但 15M/5M 跌），呢種市況最易左右捱巴掌！建議等到 15M 掃穿區間高低點（`{ccy}{r15m.get('last_sh', 0):.2f}` / `{ccy}{r15m.get('last_sl', 0):.2f}`）並出明確 CHoCH 先出手。"

    return verdict, v_cls, plan


def build_live_smc_fig(df, ticker, interval, market="US", show_fvg=True, unlock_zoom=False):
    if df is None or df.empty:
        return go.Figure()

    dates = sorted(set(df.index.date))
    latest_date = dates[-1]
    today_bars = df[df.index.date == latest_date]

    if market == "HK":
        sess_bars = today_bars.between_time("09:30", "10:00")
        sess_lbl_h, sess_lbl_l = "ORH", "ORL"
        prev_rth = pd.DataFrame()
        for dt in reversed(dates[:-1]):
            cand = df[df.index.date == dt]
            if not cand.empty:
                prev_rth = cand
                break
    else:
        sess_bars = today_bars.between_time("04:00", "09:29")
        sess_lbl_h, sess_lbl_l = "PMH", "PML"
        prev_rth = pd.DataFrame()
        for dt in reversed(dates[:-1]):
            cand = df[df.index.date == dt].between_time("09:30", "15:59")
            if not cand.empty:
                prev_rth = cand
                break

    plot_df = df.tail(65).copy()
    x_labels = [ts.strftime("%m-%d %H:%M") for ts in plot_df.index]

    fig = go.Figure(
        data=[
            go.Candlestick(
                x=x_labels,
                open=plot_df["Open"], high=plot_df["High"], low=plot_df["Low"], close=plot_df["Close"],
                increasing=dict(line=dict(color=BULL, width=1.3), fillcolor=BULL),
                decreasing=dict(line=dict(color=BEAR, width=1.3), fillcolor=BEAR),
                name=ticker,
            )
        ]
    )

    n = len(plot_df)
    x_end = x_labels[-1]
    x_mid = x_labels[max(0, n - 16)]

    if not prev_rth.empty:
        pdh = float(prev_rth["High"].max())
        pdl = float(prev_rth["Low"].min())
        eq50 = (pdh + pdl) / 2.0
        fig.add_hline(y=pdh, line=dict(color=BEAR, width=1.4, dash="dash"))
        fig.add_annotation(x=x_end, y=pdh, text=f"PDH {pdh:.2f}", showarrow=False, xanchor="right", yshift=9, font=dict(color=BEAR, size=10))
        fig.add_hline(y=pdl, line=dict(color=BULL, width=1.4, dash="dash"))
        fig.add_annotation(x=x_end, y=pdl, text=f"PDL {pdl:.2f}", showarrow=False, xanchor="right", yshift=-9, font=dict(color=BULL, size=10))
        fig.add_hline(y=eq50, line=dict(color="#94A3B8", width=1.0, dash="dot"))
        fig.add_annotation(x=x_labels[0], y=eq50, text=f"50% {eq50:.2f}", showarrow=False, xanchor="left", yshift=8, font=dict(color="#CBD5E1", size=9))

    if not sess_bars.empty:
        sh = float(sess_bars["High"].max())
        sl = float(sess_bars["Low"].min())
        fig.add_hline(y=sh, line=dict(color="#A855F7", width=1.3, dash="dot"))
        fig.add_annotation(x=x_mid, y=sh, text=f"{sess_lbl_h} {sh:.2f}", showarrow=False, yshift=9, font=dict(color="#D8B4FE", size=10))
        fig.add_hline(y=sl, line=dict(color="#A855F7", width=1.3, dash="dot"))
        fig.add_annotation(x=x_mid, y=sl, text=f"{sess_lbl_l} {sl:.2f}", showarrow=False, yshift=-9, font=dict(color="#D8B4FE", size=10))

    if show_fvg and n >= 5:
        highs = plot_df["High"].values
        lows = plot_df["Low"].values
        closes = plot_df["Close"].values
        fvgs = []
        for i in range(1, n - 1):
            min_gap = closes[i] * 0.0010
            if lows[i + 1] > highs[i - 1] + min_gap:
                fvgs.append(("bull", i, float(highs[i - 1]), float(lows[i + 1])))
            elif highs[i + 1] < lows[i - 1] - min_gap:
                fvgs.append(("bear", i, float(highs[i + 1]), float(lows[i - 1])))

        for kind, idx_i, y0, y1 in fvgs[-3:]:
            fill_c = GREEN_FILL if kind == "bull" else RED_FILL
            line_c = BULL if kind == "bull" else BEAR
            lbl = "Bull FVG" if kind == "bull" else "Bear FVG"
            fig.add_shape(type="rect", x0=x_labels[idx_i], y0=y0, x1=x_end, y1=y1, fillcolor=fill_c, line=dict(color=line_c, width=1, dash="dot"))
            fig.add_annotation(x=x_labels[idx_i], y=(y0 + y1) / 2.0, text=lbl, showarrow=False, xanchor="left", font=dict(color=line_c, size=9))

    disp_name = get_stock_display_name(ticker, market)
    title_txt = f"{ticker} {disp_name} ({interval}) SMC 關鍵位".strip()
    fig.update_layout(
        title=dict(text=title_txt, font=dict(size=13, color="#E2E8F0"), x=0.02, y=0.96),
        paper_bgcolor=BG, plot_bgcolor=BG, height=360,
        margin=dict(l=4, r=46, t=36, b=30),
        xaxis=dict(type="category", nticks=5, rangeslider=dict(visible=False), gridcolor=GRID, tickfont=dict(color="#94A3B8", size=9), fixedrange=not unlock_zoom),
        yaxis=dict(side="right", gridcolor=GRID, tickfont=dict(color="#94A3B8", size=9), fixedrange=not unlock_zoom),
        showlegend=False, dragmode="pan" if unlock_zoom else False, hovermode="x unified",
    )
    return fig


# ==========================================
# 5. 頂部標題 + 手機單手市場切換列
# ==========================================
st.markdown("### 📱 SMC 港美股手機實戰 App")

top_c1, top_c2 = st.columns([1.4, 1])
mkt_choice = top_c1.radio("市場：", ["🇭🇰 港股 HK", "🇺🇸 美股 US"], horizontal=True, label_visibility="collapsed")
market = "HK" if "港股" in mkt_choice else "US"
ccy = "HK$" if market == "HK" else "$"
unlock_zoom = top_c2.toggle("🔓 解鎖縮放", value=False)

tab0, tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🔥 熱股+4週期分析",
    "📘 核心圖解",
    "🎬 MTF步進",
    "⚡ TSLA復盤",
    "🧮 風控計數",
    "🎯 測驗",
])

# ==========================================
# TAB 0: 港美股熱股掃描 + 廣東話 4 週期技術分析 + 新聞催化劑解讀
# ==========================================
with tab0:
    sess_hint = "港股：自動追蹤 PDH/PDL ＋ 開市頭 30 分鐘 (ORH/ORL)" if market == "HK" else "美股：自動追蹤 PDH/PDL ＋ 盤前區間 (PMH/PML)"
    st.caption(f"{'🇭🇰' if market == 'HK' else '🇺🇸'} {sess_hint}")

    with st.expander("⚙️ 篩選條件與自訂股票池（撳呢度展開）", expanded=False):
        scan_mode = st.radio(
            "掃描來源：",
            ["🚀 自動搵全市場熱股 + 核心池", "📝 只掃自訂觀察清單"],
            horizontal=False,
            key=f"mode_{market}",
        )
        if "自動" in scan_mode:
            extra_placeholder = "例：0700, 9988, 1810" if market == "HK" else "例：TSLA, NVDA, PATH"
            extra_input = st.text_input("額外加入代碼（逗號分隔）：", value="", placeholder=extra_placeholder, key=f"extra_{market}")
            base_tickers = discover_hot_tickers(market)
            extra_list = [normalize_ticker(t, market) for t in extra_input.replace("，", ",").split(",") if t.strip()]
            tickers_list = tuple(dict.fromkeys(extra_list + list(base_tickers)))
        else:
            default_custom = ", ".join(HK_CORE_POOL[:14]) if market == "HK" else ", ".join(US_CORE_POOL[:14])
            custom_str = st.text_input("自訂清單：", value=default_custom, key=f"cust_{market}")
            tickers_list = tuple(dict.fromkeys([normalize_ticker(t, market) for t in custom_str.replace("，", ",").split(",") if t.strip()]))

        fc1, fc2 = st.columns(2)
        min_price = fc1.number_input(f"最低股價 ({ccy})", min_value=0.0, value=5.0 if market == "HK" else 10.0, step=2.0, key=f"mp_{market}")
        min_atr = fc2.number_input("最低 ATR%", min_value=0.0, value=1.8 if market == "HK" else 2.0, step=0.5, key=f"matr_{market}")

        fc3, fc4 = st.columns(2)
        min_dvol = fc3.number_input(f"最低日均成交額 (百萬{ccy})", min_value=0.0, value=200.0 if market == "HK" else 150.0, step=50.0, key=f"mdv_{market}")
        min_news = fc4.number_input("最少 24H 新聞數", min_value=0, value=0 if market == "HK" else 1, step=1, key=f"mn_{market}")

        only_pass = st.checkbox("嚴格過濾（自動踢走細價股及冷門股）", value=True, key=f"op_{market}")

    bar1, bar2 = st.columns([1.4, 1])
    view_style = bar1.radio("顯示方式：", ["📱 手機卡片", "📊 完整表格"], horizontal=True, label_visibility="collapsed", key=f"vs_{market}")
    if bar2.button("🔄 即時重掃", use_container_width=True, type="primary", key=f"ref_{market}"):
        discover_hot_tickers.clear()
        run_smc_heat_screener.clear()
        fetch_mtf_bundle.clear()

    with st.spinner(f"正在掃描 {'港股' if market == 'HK' else '美股'} 流通性、波幅與最新新聞..."):
        try:
            df_scan, news_map = run_smc_heat_screener(tickers_list, market)
        except Exception as e:
            st.error(f"讀取 Yahoo Finance 失敗：{e}")
            df_scan, news_map = pd.DataFrame(), {}

    if df_scan.empty:
        st.warning("暫時讀取唔到數據，請按「🔄 即時重掃」。")
    else:
        mask = (
            (df_scan["現價"] >= min_price)
            & (df_scan["日均額(M)"] >= min_dvol)
            & (df_scan["ATR%"] >= min_atr)
            & (df_scan["24H新聞"] >= min_news)
        )
        filtered = df_scan[mask].copy() if only_pass else df_scan.copy()
        if filtered.empty and only_pass:
            st.info("嚴格篩選暫無完全達標股票，已顯示熱度最高前 8 隻：")
            filtered = df_scan.head(8).copy()

        top_row = filtered.iloc[0]
        k1, k2, k3 = st.columns(3)
        k1.metric("已掃描", f"{len(df_scan)} 隻")
        k2.metric("達標熱股", f"{int(mask.sum())} 隻")
        top_lbl = f"{top_row['名稱']}" if top_row["名稱"] else top_row["代碼"]
        k3.metric("焦點王", top_lbl, f"{top_row['SMC 熱度分']}分")

        sess_tag = "ORH/ORL" if market == "HK" else "PMH/PML"
        if "卡片" in view_style:
            show_n = st.slider("顯示熱股卡片數量", min_value=3, max_value=min(15, len(filtered)), value=min(5, len(filtered)), key=f"sn_{market}")
            for _, r in filtered.head(show_n).iterrows():
                chg_cls = "stock-chg-up" if r["漲跌%"] >= 0 else "stock-chg-dn"
                bias_cls = "pill-bull" if "偏多" in r["趨勢偏向"] else "pill-bear"
                sh_txt = f"{ccy}{r['SESS_H']}" if pd.notna(r["SESS_H"]) else "--"
                sl_txt = f"{ccy}{r['SESS_L']}" if pd.notna(r["SESS_L"]) else "--"
                dvol_txt = f"{r['日均額(M)']/100:.1f}億" if market == "HK" else f"${r['日均額(M)']:.0f}M"
                name_html = f"<span class='stock-name'>{r['名稱']}</span>" if r["名稱"] else ""

                st.markdown(f"""
                <div class="stock-card">
                    <div class="stock-card-top">
                        <div><span class="stock-sym">{r['代碼']}</span>{name_html}</div>
                        <div class="stock-price">{ccy}{r['現價']:.2f}<br><span class="{chg_cls}">{r['漲跌%']:+.2f}%</span></div>
                    </div>
                    <div class="stock-meta">
                        <span class="pill pill-hot">🔥 {r['SMC 熱度分']}分</span>
                        <span class="pill {bias_cls}">{r['趨勢偏向']}</span>
                        <span class="pill">📰 {r['24H新聞']}則 · {r['催化劑標籤']}</span>
                        <span class="pill">ATR {r['ATR%']}%</span>
                        <span class="pill">額 {dvol_txt}</span>
                        <span class="pill">{r['SMC 位置']}</span>
                    </div>
                    <div class="stock-levels">
                        <span>PDH <b>{ccy}{r['PDH']}</b> / PDL <b>{ccy}{r['PDL']}</b></span>
                        <span>{sess_tag} <b>{sh_txt}</b> / <b>{sl_txt}</b></span>
                    </div>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.dataframe(
                filtered, use_container_width=True, hide_index=True,
                column_config={
                    "SMC 熱度分": st.column_config.ProgressColumn("熱度", min_value=0, max_value=100, format="%d"),
                    "漲跌%": st.column_config.NumberColumn("漲跌%", format="%+.2f%%"),
                    "ATR%": st.column_config.NumberColumn("ATR%", format="%.2f%%"),
                },
            )

        st.caption(f"最後更新：{df_scan['最後更新'].iloc[0]}（Yahoo Finance 數據）")

        # ==============================================================
        # 個股深度剖析區：實時 SMC 圖 + 廣東話 1H/15M/5M/1M 技術分析 + 新聞催化劑
        # ==============================================================
        st.divider()
        st.markdown("#### 🧠 個股 SMC 深度分析（1H / 15M / 5M / 1M ＋ 新聞解讀）")
        pick_list = filtered["代碼"].tolist()
        fmt_func = (lambda x: f"{x} {get_stock_display_name(x, market)}") if market == "HK" else (lambda x: x)

        pc1, pc2 = st.columns([1.8, 1])
        selected_ticker = pc1.selectbox("揀一隻股出完整報告：", pick_list, format_func=fmt_func, key=f"sel_{market}")
        selected_tf = pc2.selectbox("睇邊張圖：", ["15m", "1h", "5m", "1m"], index=0, key=f"tf_{market}")
        show_auto_fvg = st.checkbox("圖表自動標記最新 FVG 缺口", value=True, key=f"fvg_{market}")

        with st.spinner(f"正在並行分析 {selected_ticker} 嘅 1H / 15M / 5M / 1M 結構與新聞影響..."):
            mtf_dfs = fetch_mtf_bundle(selected_ticker, market)

        active_df = mtf_dfs.get(selected_tf, pd.DataFrame())
        if not active_df.empty:
            render_chart(build_live_smc_fig(active_df, selected_ticker, selected_tf, market, show_auto_fvg, unlock_zoom), unlock_zoom)
        else:
            st.warning(f"暫時未有 {selected_ticker} 嘅 {selected_tf} 圖表數據（可切換去 15m 或 1h）。")

        sel_row = df_scan[df_scan["代碼"] == selected_ticker].iloc[0]
        tf_reports = {
            tf_k: analyze_single_tf_cantonese(mtf_dfs.get(tf_k), tf_k, ccy)
            for tf_k in ("1h", "15m", "5m", "1m")
        }
        news_report = analyze_news_impact_cantonese(news_map.get(selected_ticker), selected_ticker, float(sel_row["漲跌%"]))
        verdict_txt, verdict_cls, plan_txt = synthesize_mtf_verdict(tf_reports, news_report, ccy)

        def _pill(tf_k):
            bc = tf_reports[tf_k]["bias_code"]
            pcls = "pill-bull" if bc == "bull" else ("pill-bear" if bc == "bear" else "pill-neu")
            icon = "升" if bc == "bull" else ("跌" if bc == "bear" else "震")
            return f"<span class='pill {pcls}'>{tf_k.upper()} {icon}</span>"

        st.markdown(f"""
        <div class="tv-card">
            <div style="margin-bottom:8px;">
                <span class="{verdict_cls}">{verdict_txt}</span>
            </div>
            <div class="stock-meta" style="margin-bottom:10px;">
                {_pill('1h')} {_pill('15m')} {_pill('5m')} {_pill('1m')}
                <span class="pill pill-hot">{news_report['sent_badge']}</span>
            </div>
            <b>🎯 今日實戰劇本建議：</b><br>
            {_md_to_html(plan_txt)}
        </div>
        """, unsafe_allow_html=True)

        st.markdown("##### 📈 四大時間週期 SMC 技術分析（由大到小）")
        for tf_k in ("1h", "15m", "5m", "1m"):
            rep = tf_reports[tf_k]
            card_cls = "tf-card-bull" if rep["bias_code"] == "bull" else ("tf-card-bear" if rep["bias_code"] == "bear" else "tf-card-neu")
            body_html = "<br>".join(rep["details"]) if rep["details"] else rep.get("summary", "")
            body_html = _md_to_html(body_html)
            st.markdown(f"""
            <div class="tf-card {card_cls}">
                <div class="tf-header">
                    <span>{rep['title']}</span>
                    <span>{rep['bias_badge']}</span>
                </div>
                <div style="font-size:0.77rem; color:#94A3B8; margin-bottom:6px;">定位：{rep['role']}</div>
                <div>{body_html}</div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("##### 📰 新聞影響與催化劑分析（廣東話解讀）")
        imp_html = _md_to_html(news_report["impact_text"])
        st.markdown(f"""
        <div class="tv-card">
            <div style="margin-bottom:6px;"><b>新聞情緒：</b>{news_report['sent_badge']}</div>
            <div>{imp_html}</div>
        </div>
        """, unsafe_allow_html=True)

        t_news = (news_map.get(selected_ticker) or {}).get("headlines", [])
        if t_news:
            with st.expander(f"🗞️ 查看 {fmt_func(selected_ticker)} 最新 {len(t_news)} 則原文新聞標題", expanded=False):
                for item in t_news:
                    icon = "🟢" if item["sent"] == "bull" else ("🔴" if item["sent"] == "bear" else "⚪")
                    fresh_tag = "🔥24H" if item["fresh"] else ""
                    if item["link"]:
                        st.markdown(f"- {icon} [{item['title']}]({item['link']}) `{item['age']} {fresh_tag}`")
                    else:
                        st.markdown(f"- {icon} {item['title']} `{item['age']} {fresh_tag}`")

        if st.button(f"🧮 將 {selected_ticker} 現價 ({ccy}{sel_row['現價']}) 帶入風控計算機", use_container_width=True):
            st.session_state.calc_market = market
            st.session_state.calc_entry = float(sel_row["現價"])
            st.session_state.calc_sl = round(float(sel_row["現價"]) * 0.985, 2)
            st.session_state.calc_tp = round(float(sel_row["PDH"]) if float(sel_row["PDH"]) > float(sel_row["現價"]) else float(sel_row["現價"]) * 1.035, 2)
            if market == "HK":
                st.session_state.calc_lot = HK_NAME_MAP.get(selected_ticker, ("", 100))[1]
            st.toast(f"已將 {selected_ticker} 價位帶入「🧮 風控計數」分頁！", icon="✅")

# ==========================================
# TAB 1: 核心概念互動圖
# ==========================================
with tab1:
    concept = st.radio("選擇單元：", ["BOS / CHoCH", "真假 OB", "50% 折價區"], horizontal=True)

    if concept == "BOS / CHoCH":
        ca, cb, cc = st.columns(3)
        show_hl = ca.checkbox("HH/HL", value=True)
        show_bos = cb.checkbox("BOS", value=True)
        show_choch = cc.checkbox("CHoCH", value=True)
        ms_candles = [
            (1, 100.0, 102.0, 99.5, 101.6), (2, 101.6, 104.2, 101.2, 103.8),
            (3, 103.8, 104.0, 101.8, 102.1), (4, 102.1, 102.6, 101.0, 101.4),
            (5, 101.4, 104.8, 101.3, 104.5), (6, 104.5, 107.2, 104.2, 106.8),
            (7, 106.8, 107.0, 104.9, 105.2), (8, 105.2, 105.5, 103.8, 104.3),
            (9, 104.3, 107.9, 104.1, 107.5), (10, 107.5, 110.2, 107.2, 109.6),
            (11, 109.6, 109.8, 107.0, 107.4), (12, 107.4, 107.8, 105.6, 106.1),
            (13, 106.1, 108.5, 106.0, 108.1), (14, 108.1, 108.3, 104.8, 105.0),
            (15, 105.0, 105.4, 103.0, 103.4), (16, 103.4, 106.2, 103.3, 105.8),
            (17, 105.8, 106.0, 102.2, 102.5), (18, 102.5, 102.8, 100.2, 100.6),
        ]
        fig = make_candle_fig(ms_candles, "市場結構：BOS 順勢 → CHoCH 轉勢", unlock_zoom=unlock_zoom)
        if show_hl:
            for px, py, txt, col in [(4, 100.4, "HL", BULL), (6, 107.8, "HH", BULL), (8, 103.2, "HL", BULL), (10, 110.8, "HH", BULL), (12, 104.8, "關鍵HL", "#F59E0B"), (15, 102.2, "LL", BEAR), (16, 106.9, "LH", BEAR)]:
                fig.add_annotation(x=px, y=py, text=f"<b>{txt}</b>", showarrow=False, font=dict(color=col, size=10))
        if show_bos:
            fig.add_shape(type="line", x0=2, y0=104.2, x1=5.4, y1=104.2, line=dict(color=BULL, width=1.4, dash="dash"))
            fig.add_shape(type="line", x0=6, y0=107.2, x1=9.4, y1=107.2, line=dict(color=BULL, width=1.4, dash="dash"))
            fig.add_shape(type="line", x0=15, y0=103.0, x1=17.4, y1=103.0, line=dict(color=BEAR, width=1.4, dash="dash"))
        if show_choch:
            fig.add_shape(type="line", x0=12, y0=105.6, x1=14.6, y1=105.6, line=dict(color=BEAR, width=2, dash="dot"))
            fig.add_annotation(x=14, y=105.6, text="<b>CHoCH!</b>", showarrow=True, arrowhead=2, arrowcolor=BEAR, ax=28, ay=-24, bgcolor=BEAR, font=dict(color="#FFF", size=10))
        render_chart(fig, unlock_zoom)
        st.markdown("""
        <div class="tv-card">
            <span class="tv-badge-bull">BOS</span> 順勢實體突破前高/前低，趨勢延續。<br>
            <span class="tv-badge-bear">CHoCH</span> 逆勢實體跌穿最後有效 <b>HL</b>，反轉第一訊號。<br>
            <span class="tv-badge-warn">鐵律</span> 必須睇 <b>實體收線</b>；影線拮穿即縮係掃流動性。
        </div>
        """, unsafe_allow_html=True)

    elif concept == "真假 OB":
        ob_mode = st.radio("切換對比：", ["✅ 有效高勝率 OB", "❌ 假 OB（陷阱）"], horizontal=True)
        if ob_mode.startswith("✅"):
            entry_style = st.radio("入場派別：", ["穩陣派 (OB頂)", "狙擊派 (50% MT)"], horizontal=True)
            ob_candles = [
                (1, 104.0, 104.4, 102.5, 102.8), (2, 102.8, 103.2, 101.6, 101.9),
                (3, 101.9, 103.4, 101.8, 103.0), (4, 103.0, 103.2, 101.65, 102.0),
                (5, 102.0, 102.1, 100.4, 100.8), (6, 100.8, 103.8, 100.7, 103.6),
                (7, 103.6, 106.5, 103.4, 106.2), (8, 106.2, 107.2, 105.2, 105.6),
                (9, 105.6, 105.8, 103.6, 103.9), (10, 103.9, 104.1, 101.9, 102.2),
                (11, 102.2, 102.4, 101.1, 102.3), (12, 102.3, 105.4, 102.2, 105.1),
                (13, 105.1, 108.4, 104.9, 108.0),
            ]
            fig = make_candle_fig(ob_candles, "有效 OB：掃 SSL + FVG + BOS + 首次回踩", unlock_zoom=unlock_zoom)
            fig.add_shape(type="line", x0=1.5, y0=101.6, x1=5.4, y1=101.6, line=dict(color=BEAR, width=1.3, dash="dot"))
            fig.add_shape(type="rect", x0=4.6, y0=100.4, x1=12.6, y1=102.1, fillcolor=BLUE_FILL, line=dict(color="#2962FF", width=1.4))
            fig.add_shape(type="rect", x0=5.5, y0=102.1, x1=10.5, y1=103.4, fillcolor=YELLOW_FILL, line=dict(color="#F59E0B", width=1, dash="dot"))
            entry_p = 102.0 if "穩陣" in entry_style else 101.25
            fig.add_shape(type="line", x0=9.5, y0=entry_p, x1=13.4, y1=entry_p, line=dict(color="#FFF", width=1.5, dash="dash"))
            fig.add_shape(type="line", x0=4.6, y0=100.15, x1=13.4, y1=100.15, line=dict(color=BEAR, width=1.5))
            fig.add_annotation(x=12.0, y=entry_p + 0.35, text=f"<b>Entry {entry_p}</b>", showarrow=False, font=dict(color="#FFF", size=10))
            fig.add_annotation(x=11.6, y=99.7, text="SL 100.15", showarrow=False, font=dict(color=BEAR, size=10))
            render_chart(fig, unlock_zoom)
        else:
            fake_c = [(1, 106.0, 106.4, 104.8, 105.0), (2, 105.0, 105.2, 103.5, 103.8), (3, 103.8, 104.5, 103.6, 104.3), (4, 104.3, 104.8, 104.0, 104.5), (5, 104.5, 104.6, 103.7, 104.0), (6, 104.0, 104.3, 103.6, 104.1), (7, 104.1, 104.2, 101.8, 102.0), (8, 102.0, 102.3, 100.5, 100.8)]
            fig = make_candle_fig(fake_c, "假 OB：冇 FVG + 冇 BOS + 踩幾次 = 打穿", unlock_zoom=unlock_zoom)
            fig.add_shape(type="rect", x0=1.6, y0=103.5, x1=7.5, y1=105.0, fillcolor=RED_FILL, line=dict(color=BEAR, width=1.3, dash="dot"))
            render_chart(fig, unlock_zoom)
    else:
        sim_price = st.slider("拖動模擬現價（波段 $100 → $110）", min_value=100.0, max_value=110.0, value=103.2, step=0.1)
        fig = go.Figure()
        fig.add_shape(type="rect", x0=0, y0=105, x1=10, y1=110, fillcolor=RED_FILL, line=dict(width=0))
        fig.add_shape(type="rect", x0=0, y0=100, x1=10, y1=105, fillcolor=GREEN_FILL, line=dict(width=0))
        fig.add_shape(type="rect", x0=0, y0=102.1, x1=10, y1=103.82, fillcolor=YELLOW_FILL, line=dict(color="#F59E0B", width=1, dash="dot"))
        fig.add_shape(type="line", x0=0, y0=105, x1=10, y1=105, line=dict(color="#FFF", width=1.6, dash="dash"))
        fig.add_trace(go.Scatter(x=[1, 5, 8], y=[100, 110, sim_price], mode="lines+markers", line=dict(color="#E2E8F0", width=2.5), marker=dict(size=[7, 7, 13], color=[BULL, BULL, "#2962FF"])))
        fig.add_annotation(x=2.4, y=108.4, text="Premium 溢價區 (>50%) 唔追高", showarrow=False, font=dict(color="#FCA5A5", size=10))
        fig.add_annotation(x=2.4, y=102.95, text="✨ OTE 黃金區 (61.8%–79%)", showarrow=False, font=dict(color="#FCD34D", size=10))
        fig.add_annotation(x=8, y=sim_price + 0.6, text=f"<b>${sim_price:.1f}</b>", showarrow=False, bgcolor="#2962FF", font=dict(color="#FFF", size=10))
        fig.update_layout(paper_bgcolor=BG, plot_bgcolor=BG, height=300, margin=dict(l=4, r=40, t=16, b=16), xaxis=dict(visible=False, range=[0, 10], fixedrange=True), yaxis=dict(side="right", range=[99.2, 111.0], gridcolor=GRID, tickfont=dict(color="#94A3B8"), fixedrange=True), showlegend=False)
        render_chart(fig, False)

# ==========================================
# TAB 2: MTF 慢速步進教學
# ==========================================
with tab2:
    if "mtf_step" not in st.session_state:
        st.session_state.mtf_step = 1
    cp, cl, cn = st.columns([1, 1.3, 1])
    if cp.button("⬅️ 上一步", use_container_width=True):
        st.session_state.mtf_step = max(1, st.session_state.mtf_step - 1)
    if cn.button("下一步 ➡️", use_container_width=True, type="primary"):
        st.session_state.mtf_step = min(6, st.session_state.mtf_step + 1)
    cl.markdown(f"<div style='text-align:center; padding-top:10px; font-weight:800;'>Step {st.session_state.mtf_step} / 6</div>", unsafe_allow_html=True)
    step = st.session_state.mtf_step
    st.progress(step / 6)

    if step in (1, 2):
        htf_c = [(1, 98.0, 99.5, 97.6, 99.2), (2, 99.2, 102.0, 99.0, 101.6), (3, 101.6, 101.9, 100.0, 100.3), (4, 100.3, 104.2, 100.2, 103.9), (5, 103.9, 106.8, 103.7, 106.4), (6, 106.4, 108.0, 106.0, 107.6), (7, 107.6, 107.8, 105.6, 106.0), (8, 106.0, 106.3, 104.0, 104.3)]
        if step == 2:
            htf_c.append((9, 104.3, 104.5, 101.4, 101.8))
        fig = make_candle_fig(htf_c, f"Step {step}｜1H 定大方向 & 畫 OB 藍框", unlock_zoom=unlock_zoom)
        fig.add_shape(type="line", x0=2, y0=102.0, x1=5, y1=102.0, line=dict(color=BULL, width=1.4, dash="dash"))
        if step == 2:
            fig.add_shape(type="rect", x0=2.6, y0=100.0, x1=9.5, y1=101.9, fillcolor=BLUE_FILL, line=dict(color="#2962FF", width=1.5))
        render_chart(fig, unlock_zoom)
        st.info("1H 確認向上 BOS 定大方向，再喺 50% 折價區畫出 1H OB 藍框等回調。")
    elif step in (3, 4):
        mtf_c = [(1, 103.0, 103.2, 101.8, 102.0), (2, 102.0, 102.2, 100.9, 101.2), (3, 101.2, 102.1, 101.1, 101.9), (4, 101.9, 102.0, 100.92, 101.3), (5, 101.3, 101.8, 101.1, 101.6)]
        if step == 4:
            mtf_c.extend([(6, 101.6, 101.7, 100.25, 101.45), (7, 101.45, 102.4, 101.35, 102.3)])
        fig = make_candle_fig(mtf_c, f"Step {step}｜15M 等掃流動性 (Sweep)", unlock_zoom=unlock_zoom)
        fig.add_shape(type="rect", x0=0.5, y0=100.0, x1=7.5, y1=101.9, fillcolor=BLUE_FILL, line=dict(color="#2962FF", width=1.2))
        fig.add_shape(type="line", x0=1.5, y0=100.9, x1=6.5, y1=100.9, line=dict(color=BEAR, width=1.5, dash="dash"))
        if step == 4:
            fig.add_annotation(x=6, y=100.25, text="<b>Sweep!</b>", showarrow=True, arrowhead=2, arrowcolor="#F59E0B", ax=-15, ay=25, bgcolor="#F59E0B", font=dict(color="#000", size=10))
        render_chart(fig, unlock_zoom)
        st.info("喺 15M 藍框內等 K 線急插穿雙底 SSL 掃完散戶止損再縮腳收回。")
    else:
        ltf_c = [(1, 101.6, 101.7, 100.9, 101.1), (2, 101.1, 101.2, 100.25, 100.6), (3, 100.6, 101.5, 100.55, 101.4), (4, 101.4, 102.7, 101.35, 102.5), (5, 102.5, 103.2, 102.2, 102.9)]
        if step == 6:
            ltf_c.extend([(6, 102.9, 103.0, 101.9, 102.1), (7, 102.1, 102.2, 101.45, 102.0), (8, 102.0, 103.8, 101.9, 103.6), (9, 103.6, 105.0, 103.4, 104.8), (10, 104.8, 107.6, 104.6, 107.3)])
        fig = make_candle_fig(ltf_c, f"Step {step}｜1M/5M CHoCH + FVG 掛單", unlock_zoom=unlock_zoom)
        fig.add_shape(type="line", x0=1, y0=101.7, x1=4.5, y1=101.7, line=dict(color=BULL, width=1.5, dash="dash"))
        fig.add_shape(type="rect", x0=3.5, y0=101.5, x1=8.0, y1=102.2, fillcolor=YELLOW_FILL, line=dict(color="#F59E0B", width=1.3))
        if step == 6:
            fig.add_shape(type="rect", x0=7.0, y0=100.15, x1=10.4, y1=101.8, fillcolor=RED_FILL, line=dict(color=BEAR, width=1.2))
            fig.add_shape(type="rect", x0=7.0, y0=101.8, x1=10.4, y1=107.6, fillcolor=GREEN_FILL, line=dict(color=BULL, width=1.2))
        render_chart(fig, unlock_zoom)
        st.success("等 1M/5M 實體 CHoCH + 留 FVG，回踩掛 Limit 單，SL 放 Sweep 低點下，1:2 平一半加保本！")

# ==========================================
# TAB 3: TSLA 實盤復盤
# ==========================================
with tab3:
    tv = st.radio("TSLA 視角：", ["1H", "15M", "1M 入場", "劇本 A/B"], horizontal=True)
    if tv == "1H":
        t_1h = [("Nov 24", 374, 393.5, 372, 391), ("Nov 25", 391, 392, 376, 383), ("Nov 26", 383, 384, 358, 363), ("Nov 27", 363, 383, 362, 381), ("Nov 28", 381, 401, 380, 399), ("Nov 30a", 399, 416.5, 398, 406), ("Nov 30b", 406, 414.5, 404.5, 413), ("Dec 1a", 413, 421, 411.2, 419.5), ("Dec 1b", 419.5, 425.5, 418.8, 424.8)]
        fig = make_candle_fig(t_1h, "TSLA 1H：雙 BOS + $404–$412 藍框 OB", unlock_zoom=unlock_zoom)
        fig.add_shape(type="rect", x0="Nov 30a", y0=404, x1="Dec 1b", y1=412, fillcolor=BLUE_FILL, line=dict(color="#2962FF", width=1.4))
        render_chart(fig, unlock_zoom)
    elif tv == "15M":
        t_15m = [("30尾", 412.5, 414.5, 412.0, 413.5), ("掃低", 413.5, 414.0, 411.2, 413.8), ("急升", 413.8, 418.8, 413.6, 418.2), ("回踩", 418.2, 420.5, 417.5, 419.8), ("衝頂", 419.8, 425.4, 419.5, 424.6), ("午1", 424.6, 424.9, 421.6, 422.4), ("午2", 422.4, 423.8, 421.5, 422.2), ("尾市", 422.2, 425.38, 422.0, 424.8), ("夜盤", 424.8, 424.8, 419.0, 419.16)]
        fig = make_candle_fig(t_15m, "TSLA 15M：EQH $425.4 / 黃框 $416–$419.5", unlock_zoom=unlock_zoom)
        fig.add_shape(type="rect", x0="急升", y0=416.0, x1="夜盤", y1=419.5, fillcolor=YELLOW_FILL, line=dict(color="#F59E0B", width=1.4))
        fig.add_shape(type="line", x0="30尾", y0=419.16, x1="夜盤", y1=419.16, line=dict(color="#A855F7", width=1.5, dash="dash"))
        render_chart(fig, unlock_zoom)
    elif tv == "1M 入場":
        t_1m = [("20:00", 413.2, 414.0, 412.6, 413.4), ("09:30", 413.4, 413.6, 411.2, 412.8), ("09:38", 412.8, 417.5, 412.6, 417.2), ("09:45", 417.2, 420.8, 416.8, 420.2), ("10:05", 420.2, 420.5, 418.7, 419.0), ("10:20", 419.0, 422.4, 418.8, 422.0), ("10:45", 422.0, 425.4, 421.6, 424.9)]
        fig = make_candle_fig(t_1m, "TSLA 1M：Entry $419｜SL $416.5｜TP $425.4", unlock_zoom=unlock_zoom)
        fig.add_shape(type="rect", x0="10:05", y0=416.5, x1="10:45", y1=419.0, fillcolor=RED_FILL, line=dict(color=BEAR, width=1.2))
        fig.add_shape(type="rect", x0="10:05", y0=419.0, x1="10:45", y1=425.4, fillcolor=GREEN_FILL, line=dict(color=BULL, width=1.2))
        render_chart(fig, unlock_zoom)
    else:
        st.markdown("""
        <div class="tv-card">
            <span class="tv-badge-bull">劇本 A（淺回調）</span> 守穩 $416–$419.5 黃框 + LTF CHoCH + FVG → 做多睇 $425.4。<br><br>
            <span class="tv-badge-warn">劇本 B（深回調）</span> 實體跌穿 $416 唔撈底，等入 $405–$412 藍框再等 5M CHoCH 做多。
        </div>
        """, unsafe_allow_html=True)

# ==========================================
# TAB 4: 港美股雙幣風控計算機 + Killzones
# ==========================================
with tab4:
    st.markdown("#### 🧮 港美股 SMC 風控計算機")
    calc_mkt = st.radio(
        "計算市場：",
        ["🇭🇰 港股 (HKD · 自動計手數)", "🇺🇸 美股 (USD · 按股數)"],
        index=0 if st.session_state.get("calc_market", market) == "HK" else 1,
        horizontal=True,
    )
    is_hk_calc = "港股" in calc_mkt
    c_sym = "HK$" if is_hk_calc else "$"

    c1, c2 = st.columns(2)
    cap = c1.number_input(f"總本金 ({c_sym})", min_value=1000.0, value=100000.0 if is_hk_calc else 10000.0, step=5000.0 if is_hk_calc else 500.0)
    risk_pct = c2.number_input("單筆風險 (%)", min_value=0.1, max_value=5.0, value=1.0, step=0.25)

    lot_size = 1
    if is_hk_calc:
        lot_options = [50, 100, 200, 400, 500, 1000, 2000]
        default_lot = st.session_state.get("calc_lot", 100)
        lot_idx = lot_options.index(default_lot) if default_lot in lot_options else 1
        lot_size = st.selectbox("每手股數 (Lot Size)", lot_options, index=lot_idx)

    c3, c4, c5 = st.columns(3)
    entry = c3.number_input("入場價", min_value=0.01, value=float(st.session_state.get("calc_entry", 400.0 if is_hk_calc else 419.0)), step=0.5, format="%.2f")
    sl = c4.number_input("止損價 SL", min_value=0.01, value=float(st.session_state.get("calc_sl", 394.0 if is_hk_calc else 416.5)), step=0.5, format="%.2f")
    tp = c5.number_input("止盈價 TP", min_value=0.01, value=float(st.session_state.get("calc_tp", 415.0 if is_hk_calc else 425.4)), step=0.5, format="%.2f")

    risk_ps = abs(entry - sl)
    reward_ps = abs(tp - entry)
    max_loss = cap * (risk_pct / 100.0)

    if risk_ps == 0:
        st.error("入場價同止損價唔可以相同！")
    else:
        direction = "做多 Long" if entry > sl else "做空 Short"
        valid_tp = (tp > entry) if entry > sl else (tp < entry)
        raw_shares = int(max_loss // risk_ps)
        if is_hk_calc:
            lots = raw_shares // lot_size
            shares = lots * lot_size
            size_txt = f"{lots} 手 ({shares} 股)"
        else:
            shares = raw_shares
            size_txt = f"{shares} 股"

        actual_risk = shares * risk_ps
        rr = reward_ps / risk_ps if valid_tp else 0.0
        est_profit = shares * reward_ps if valid_tp else 0.0

        m1, m2, m3 = st.columns(3)
        m1.metric("建議倉位", size_txt, direction)
        m2.metric("盈虧比 R:R", f"1 : {rr:.2f}", "✅ 達標" if rr >= 2.0 else "⚠️ <1:2")
        m3.metric("打中 TP 賺", f"+{c_sym}{est_profit:,.0f}", f"實蝕 -{c_sym}{actual_risk:,.0f}")
        if is_hk_calc and shares == 0:
            st.warning(f"⚠️ 買 1 手 ({lot_size} 股) 止損已蝕 {c_sym}{lot_size*risk_ps:,.0f}，超出預算 {c_sym}{max_loss:,.0f}！建議收窄止損或換細入場費股份。")

    st.divider()
    st.markdown("#### ✅ 落單前 5 秒 Check-list")
    score = sum([
        st.checkbox("1. 順大勢：同 1H 結構一致"),
        st.checkbox("2. 到關鍵位：已進入 50% 折價區 OB / FVG"),
        st.checkbox("3. 掃咗流動性：已掃穿前低 / ORL / PML"),
        st.checkbox("4. 有確認：1M/5M 出現帶 FVG 嘅實體 CHoCH"),
        st.checkbox("5. 盈虧比夠靚：至少 1:2 或以上"),
    ])
    if score == 5:
        st.success("🚀 5/5 全齊！可以嚴格按計劃掛 Limit 單 + 擺好 SL！")
    else:
        st.warning(f"🛑 目前 {score}/5 項：未齊晒唔好手痕落單。")

    st.divider()
    st.markdown("#### 🕒 港美股黃金時段（香港時間 HKT）")
    st.markdown("""
    | 市場 | 黃金時段 (HKT) | SMC 操作重點 |
    | :--- | :--- | :--- |
    | **🇭🇰 港股早盤** | **09:30 – 10:30** | 開市頭 15–30 分鐘常掃昨日 PDH/PDL，等 10:00 前後確認方向 |
    | **🇭🇰 港股午市** | **13:00 – 14:00** | 午盤開市二次定價，專掃早盤高低點（AMH/AML） |
    | **🇺🇸 美股冬令** | **22:45 – 00:30** | 22:30–22:45 只睇唔做，等掃盤前高低點後入場 |
    | **🇺🇸 美股夏令** | **21:45 – 23:30** | 21:30–21:45 只睇唔做，避開開市假突破 |
    """)

# ==========================================
# TAB 5: 實戰測驗
# ==========================================
with tab5:
    st.markdown("#### 🎯 SMC 實戰小測驗")
    q1 = st.radio("Q1. K 線只用下影線拮穿前一個 HL，收線時實體收返上方，屬於？", ["A. 真 CHoCH", "B. 掃流動性 (Sweep)，唔算轉勢", "C. Bearish BOS"], index=None)
    if q1:
        st.success("✅ 啱晒！") if q1.startswith("B") else st.error("❌ 必須睇實體收線，影線拮穿即縮係掃流動性！")
    q2 = st.radio("Q2. 邊項「唔係」高勝率 Bullish OB 嘅條件？", ["A. 留低明顯 FVG", "B. 實體突破前高 (BOS)", "C. 已經來回踩過 3 次以上"], index=None)
    if q2:
        st.success("✅ 啱晒！踩過幾次代表籌碼已消化。") if q2.startswith("C") else st.error("❌ 有效 OB 要未曾回踩過（Unmitigated）。")
    q3 = st.radio("Q3. 港股本金 HK$100,000，風險 1% (HK$1,000)，騰訊每手 100 股，止損距離 HK$5，最多買幾手？", ["A. 1 手", "B. 2 手", "C. 5 手"], index=None)
    if q3:
        st.success("✅ 正確！每手蝕 100 × $5 = $500；$1,000 ÷ $500 = 2 手。") if q3.startswith("B") else st.error("❌ 每手 (100股) 止損蝕 $500，預算 $1,000 最多買 2 手。")
