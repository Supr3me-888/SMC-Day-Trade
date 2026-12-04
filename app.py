import datetime
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
import yfinance as yf

# ==========================================
# 1. 頁面設定與手機優先暗黑樣式 (TradingView 風格)
# ==========================================
st.set_page_config(
    page_title="SMC 美股實戰學院 & 熱度新聞 Screener",
    page_icon="🔥",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
    .block-container {
        padding-top: 1.0rem;
        padding-bottom: 3rem;
        padding-left: 0.85rem;
        padding-right: 0.85rem;
        max-width: 880px;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        overflow-x: auto;
        white-space: nowrap;
        padding-bottom: 4px;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: #131722;
        border: 1px solid #2A2E39;
        border-radius: 8px;
        padding: 8px 12px;
        color: #94A3B8;
        font-weight: 600;
        font-size: 0.88rem;
    }
    .stTabs [aria-selected="true"] {
        background-color: #2962FF !important;
        color: #FFFFFF !important;
        border-color: #2962FF !important;
    }
    .tv-card {
        background-color: #131722;
        border: 1px solid #2A2E39;
        border-radius: 12px;
        padding: 14px 16px;
        margin-bottom: 12px;
        line-height: 1.6;
    }
    .tv-badge-bull {
        display: inline-block;
        background: rgba(8, 153, 129, 0.2);
        color: #26A69A;
        border: 1px solid #26A69A;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 0.78rem;
        font-weight: 700;
    }
    .tv-badge-bear {
        display: inline-block;
        background: rgba(242, 54, 69, 0.2);
        color: #F23645;
        border: 1px solid #F23645;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 0.78rem;
        font-weight: 700;
    }
    .tv-badge-warn {
        display: inline-block;
        background: rgba(245, 158, 11, 0.2);
        color: #F59E0B;
        border: 1px solid #F59E0B;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 0.78rem;
        font-weight: 700;
    }
    div[data-testid="stMetricValue"] {
        font-size: 1.3rem;
    }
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

CORE_LIQUID_POOL = [
    "SPY", "QQQ", "NVDA", "TSLA", "AAPL", "MSFT", "META", "AMZN",
    "AMD", "PLTR", "COIN", "NFLX", "GOOGL", "AVGO", "MSTR", "MU",
    "IBIT", "SOXL", "CRWD", "PANW", "SMCI", "ARM", "INTC", "BABA",
]

CATALYST_RULES = {
    "📊 業績/指引": ["earnings", "guidance", "q1", "q2", "q3", "q4", "revenue", "eps", "beats", "misses", "outlook", "profit"],
    "🏦 大行評級": ["upgrade", "downgrade", "price target", "goldman", "morgan stanley", "jpmorgan", "bullish", "analyst", "rating"],
    "🤖 AI/晶片/科技": ["ai", "chip", "gpu", "nvidia", "quantum", "cyber", "cloud", "data center", "openai", "robotaxi"],
    "🏛️ 宏觀/政策": ["fed", "tariff", "jobs", "nfp", "cpi", "rate", "china", "sec", "fda", "antitrust", "approval"],
    "💥 併購/重大異動": ["merger", "acquire", "buyout", "buyback", "contract", "deal", "soars", "plunges", "sinks", "surges", "crash"],
}


# ==========================================
# 2. 共用繪圖函數
# ==========================================
def make_candle_fig(candles, title="", height=370, unlock_zoom=False):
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
        title=dict(text=title, font=dict(size=14, color="#E2E8F0"), x=0.02, y=0.96),
        paper_bgcolor=BG,
        plot_bgcolor=BG,
        height=height,
        margin=dict(l=8, r=42, t=38, b=28),
        xaxis=dict(rangeslider=dict(visible=False), gridcolor=GRID, tickfont=dict(color="#94A3B8", size=10), fixedrange=not unlock_zoom),
        yaxis=dict(side="right", gridcolor=GRID, tickfont=dict(color="#94A3B8", size=10), fixedrange=not unlock_zoom),
        showlegend=False,
        dragmode="pan" if unlock_zoom else False,
        hovermode="x unified",
    )
    return fig


def render_chart(fig, unlock_zoom=False):
    st.plotly_chart(
        fig,
        use_container_width=True,
        config={"displayModeBar": unlock_zoom, "scrollZoom": unlock_zoom},
    )


# ==========================================
# 3. Yahoo Finance 全市場熱股發現 + 新聞熱度引擎
# ==========================================
@st.cache_data(ttl=300, show_spinner=False)
def discover_hot_us_tickers():
    """從 Yahoo Finance 動態抓取全美股 Trending + 最活躍 + 升跌幅異動股"""
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    found = []

    # 1) Yahoo Trending Tickers (全市場熱度最高)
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

    # 2) Yahoo Predefined Screeners: most_actives / day_gainers / day_losers
    for scr_id in ("most_actives", "day_gainers", "day_losers"):
        try:
            url = f"https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?scrIds={scr_id}&count=15"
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

    # 合併高流通核心池並去重（保留前 35 隻確保手機掃描速度快）
    merged = list(dict.fromkeys(found + CORE_LIQUID_POOL))
    return tuple(merged[:35])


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


def _to_et_index(df):
    if df.empty:
        return df
    df = df.copy()
    idx = pd.to_datetime(df.index)
    if idx.tz is None:
        idx = idx.tz_localize("UTC").tz_convert("America/New_York")
    else:
        idx = idx.tz_convert("America/New_York")
    df.index = idx
    return df


def _parse_single_ticker_news(ticker):
    """抓取單隻股票最新 Yahoo Finance 新聞，計算 24H 熱度與催化劑標籤"""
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
            for tag_name, kw_list in CATALYST_RULES.items():
                if any(kw in lower_t for kw in kw_list):
                    if is_fresh or len(headlines) < 3:
                        tags.add(tag_name)

            if title:
                age_txt = f"{int(hours_ago)}h前" if hours_ago < 48 else "2日前+"
                headlines.append({"title": title, "publisher": publisher, "age": age_txt, "link": link, "fresh": is_fresh})
    except Exception:
        pass

    return {
        "ticker": ticker,
        "news_24h": recent_24h,
        "catalysts": " / ".join(sorted(tags)[:2]) if tags else "一般資訊",
        "headlines": headlines[:5],
    }


@st.cache_data(ttl=180, show_spinner=False)
def run_smc_heat_screener(tickers_tuple):
    """結合：流通性 (量能+成交額) + 波幅 (ATR/Gap/RVOL) + 24H 新聞催化劑熱度"""
    tickers = list(tickers_tuple)
    if not tickers:
        return pd.DataFrame(), {}

    daily_raw = yf.download(
        tickers=tickers, period="1mo", interval="1d",
        group_by="ticker", auto_adjust=False, progress=False, threads=True,
    )
    intraday_raw = yf.download(
        tickers=tickers, period="5d", interval="5m", prepost=True,
        group_by="ticker", auto_adjust=False, progress=False, threads=True,
    )

    prelim = []
    for t in tickers:
        d_df = _extract_ticker_df(daily_raw, t)
        i_df = _to_et_index(_extract_ticker_df(intraday_raw, t))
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
        pm_bars = today_bars.between_time("04:00", "09:29")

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
        last_time_str = i_df.index[-1].strftime("%m-%d %H:%M ET")
        gap_pct = (curr_price - prev_close) / prev_close * 100.0
        atr_pct = (atr_14 / prev_close) * 100.0

        pmh = float(pm_bars["High"].max()) if not pm_bars.empty else np.nan
        pml = float(pm_bars["Low"].min()) if not pm_bars.empty else np.nan
        pm_vol = int(pm_bars["Volume"].sum()) if not pm_bars.empty else 0

        ema5 = float(d_df["Close"].ewm(span=5, adjust=False).mean().iloc[-1])
        eq_50 = (pdh + pdl) / 2.0
        if curr_price > pdh:
            smc_zone = "🔥 升穿 PDH (掃買方流動性)"
        elif curr_price < pdl:
            smc_zone = "⚠️ 跌穿 PDL (掃賣方流動性)"
        elif curr_price >= eq_50:
            smc_zone = "🔴 Premium 溢價區 (>50%)"
        else:
            smc_zone = "🟢 Discount 折價區 (<50%)"

        prelim.append({
            "ticker": t, "curr_price": curr_price, "gap_pct": gap_pct,
            "avg_vol_20": avg_vol_20, "dollar_vol_m": dollar_vol_m,
            "rvol": rvol, "pm_vol": pm_vol, "atr_pct": atr_pct,
            "pdh": pdh, "pdl": pdl, "pmh": pmh, "pml": pml,
            "bias": "🟢 偏多" if curr_price >= ema5 else "🔴 偏空",
            "smc_zone": smc_zone, "last_time": last_time_str,
        })

    news_map = {}
