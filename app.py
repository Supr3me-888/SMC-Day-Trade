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
    with ThreadPoolExecutor(max_workers=6) as ex:
        for res in ex.map(_parse_single_ticker_news, [p["ticker"] for p in prelim]):
            news_map[res["ticker"]] = res

    rows = []
    for p in prelim:
        t = p["ticker"]
        n_info = news_map.get(t, {"news_24h": 0, "catalysts": "一般資訊", "headlines": []})
        news_24h = n_info["news_24h"]
        catalysts = n_info["catalysts"]

        # 綜合 SMC 熱度分數 (滿分 100)
        liq_score = 0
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

        move_score = min(12, int(p["atr_pct"] * 3))
        move_score += min(10, int(abs(p["gap_pct"]) * 2.5))
        if p["rvol"] >= 1.5:
            move_score += 8
        elif p["rvol"] >= 1.15:
            move_score += 4

        news_score = min(20, news_24h * 5)
        if catalysts != "一般資訊":
            news_score += 15

        heat_total = min(100, liq_score + move_score + news_score)

        rows.append({
            "代碼": t,
            "SMC 熱度分": heat_total,
            "現價": round(p["curr_price"], 2),
            "盤前/漲跌%": round(p["gap_pct"], 2),
            "24H新聞": news_24h,
            "催化劑標籤": catalysts,
            "RVOL": round(p["rvol"], 2),
            "日均量(M)": round(p["avg_vol_20"] / 1e6, 1),
            "ATR%": round(p["atr_pct"], 2),
            "趨勢偏向": p["bias"],
            "SMC 位置": p["smc_zone"],
            "PDH": round(p["pdh"], 2),
            "PDL": round(p["pdl"], 2),
            "PMH": round(p["pmh"], 2) if not np.isnan(p["pmh"]) else np.nan,
            "PML": round(p["pml"], 2) if not np.isnan(p["pml"]) else np.nan,
            "最後更新": p["last_time"],
        })

    df_out = pd.DataFrame(rows)
    if not df_out.empty:
        df_out = df_out.sort_values(by=["SMC 熱度分", "24H新聞", "日均量(M)"], ascending=[False, False, False]).reset_index(drop=True)
    return df_out, news_map


@st.cache_data(ttl=120, show_spinner=False)
def fetch_live_smc_chart(ticker, interval="15m"):
    period = "5d" if interval in ("5m", "15m") else "1mo"
    raw = yf.download(tickers=ticker, period=period, interval=interval, prepost=True, auto_adjust=False, progress=False)
    return _to_et_index(_extract_ticker_df(raw, ticker))


def build_live_smc_fig(df, ticker, interval, show_fvg=True, unlock_zoom=False):
    if df.empty:
        return go.Figure()

    dates = sorted(set(df.index.date))
    latest_date = dates[-1]
    today_bars = df[df.index.date == latest_date]
    pm_bars = today_bars.between_time("04:00", "09:29")

    prev_rth = pd.DataFrame()
    for dt in reversed(dates[:-1]):
        cand = df[df.index.date == dt].between_time("09:30", "15:59")
        if not cand.empty:
            prev_rth = cand
            break

    plot_df = df.tail(75).copy()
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
    x_mid = x_labels[max(0, n - 18)]

    if not prev_rth.empty:
        pdh = float(prev_rth["High"].max())
        pdl = float(prev_rth["Low"].min())
        eq50 = (pdh + pdl) / 2.0
        fig.add_hline(y=pdh, line=dict(color=BEAR, width=1.4, dash="dash"))
        fig.add_annotation(x=x_end, y=pdh, text=f"PDH {pdh:.2f}", showarrow=False, xanchor="right", yshift=9, font=dict(color=BEAR, size=10))
        fig.add_hline(y=pdl, line=dict(color=BULL, width=1.4, dash="dash"))
        fig.add_annotation(x=x_end, y=pdl, text=f"PDL {pdl:.2f}", showarrow=False, xanchor="right", yshift=-9, font=dict(color=BULL, size=10))
        fig.add_hline(y=eq50, line=dict(color="#94A3B8", width=1.0, dash="dot"))
        fig.add_annotation(x=x_labels[0], y=eq50, text=f"50% EQ {eq50:.2f}", showarrow=False, xanchor="left", yshift=8, font=dict(color="#CBD5E1", size=9))

    if not pm_bars.empty:
        pmh = float(pm_bars["High"].max())
        pml = float(pm_bars["Low"].min())
        fig.add_hline(y=pmh, line=dict(color="#A855F7", width=1.3, dash="dot"))
        fig.add_annotation(x=x_mid, y=pmh, text=f"PMH {pmh:.2f}", showarrow=False, yshift=9, font=dict(color="#D8B4FE", size=10))
        fig.add_hline(y=pml, line=dict(color="#A855F7", width=1.3, dash="dot"))
        fig.add_annotation(x=x_mid, y=pml, text=f"PML {pml:.2f}", showarrow=False, yshift=-9, font=dict(color="#D8B4FE", size=10))

    if show_fvg and n >= 5:
        highs = plot_df["High"].values
        lows = plot_df["Low"].values
        closes = plot_df["Close"].values
        fvgs = []
        for i in range(1, n - 1):
            min_gap = closes[i] * 0.0012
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

    fig.update_layout(
        title=dict(text=f"{ticker} ({interval} · 含盤前盤後) 自動 SMC 關鍵位", font=dict(size=14, color="#E2E8F0"), x=0.02, y=0.96),
        paper_bgcolor=BG, plot_bgcolor=BG, height=400,
        margin=dict(l=8, r=46, t=40, b=34),
        xaxis=dict(type="category", nticks=6, rangeslider=dict(visible=False), gridcolor=GRID, tickfont=dict(color="#94A3B8", size=9), fixedrange=not unlock_zoom),
        yaxis=dict(side="right", gridcolor=GRID, tickfont=dict(color="#94A3B8", size=10), fixedrange=not unlock_zoom),
        showlegend=False, dragmode="pan" if unlock_zoom else False, hovermode="x unified",
    )
    return fig


# ==========================================
# 4. 頁首與分頁導航
# ==========================================
st.markdown("### 🔥 SMC 美股實戰學院 & 每日熱度新聞 Screener")
st.caption("全市場高流通熱股掃描 · 24H 新聞催化劑 · 自動 SMC 畫線 · 風控計算")

unlock_zoom = st.toggle("🔓 解鎖圖表雙指縮放（默認鎖定方便手機上下碌）", value=False)

tab0, tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🔥 每日熱股掃描",
    "📘 核心概念",
    "🎬 MTF 步進",
    "⚡ TSLA 實盤",
    "🧮 風控計算",
    "🎯 實戰測驗",
])

# ==========================================
# TAB 0: 每日高流通 + 新聞熱度 SMC Screener
# ==========================================
with tab0:
    st.markdown("#### 🔥 每日 SMC 熱股 Screener（流通性 + 新聞催化劑）")
    scan_mode = st.radio(
        "選擇掃描模式：",
        ["🚀 全市場自動搵熱股（Yahoo 熱門 + 異動 + 核心池）", "📝 只掃我自訂嘅觀察清單"],
        horizontal=False,
    )

    if "全市場" in scan_mode:
        extra_input = st.text_input("額外想加入掃描嘅代碼（選填，用逗號隔開）：", value="")
        base_tickers = discover_hot_us_tickers()
        extra_tickers = [t.strip().upper() for t in extra_input.replace("，", ",").split(",") if t.strip()]
        tickers_list = tuple(dict.fromkeys(extra_tickers + list(base_tickers)))
    else:
        custom_str = st.text_input("自訂觀察清單：", value=", ".join(CORE_LIQUID_POOL[:16]))
        tickers_list = tuple(dict.fromkeys([t.strip().upper() for t in custom_str.replace("，", ",").split(",") if t.strip()]))

    f1, f2, f3, f4 = st.columns(4)
    min_price = f1.number_input("最低股價 ($)", min_value=0.0, value=10.0, step=5.0)
    min_vol_m = f2.number_input("最低均量 (M)", min_value=0.0, value=5.0, step=2.0)
    min_atr = f3.number_input("最低 ATR%", min_value=0.0, value=2.0, step=0.5)
    min_news = f4.number_input("最少24H新聞", min_value=0, value=1, step=1)

    b1, b2 = st.columns([2, 1])
    only_pass = b1.checkbox("嚴格過濾（自動踢走細價妖股同無新聞冷門股）", value=True)
    if b2.button("🔄 即時全市場重掃", use_container_width=True, type="primary"):
        discover_hot_us_tickers.clear()
        run_smc_heat_screener.clear()
        fetch_live_smc_chart.clear()

    with st.spinner(f"正在掃描 {len(tickers_list)} 隻美股嘅成交量、盤前異動同 24 小時催化劑新聞..."):
        try:
            df_scan, news_map = run_smc_heat_screener(tickers_list)
        except Exception as e:
            st.error(f"掃描 Yahoo Finance 時出現錯誤：{e}")
            df_scan, news_map = pd.DataFrame(), {}

    if df_scan.empty:
        st.warning("暫時讀取唔到數據，請稍後按「即時全市場重掃」。")
    else:
        mask = (
            (df_scan["現價"] >= min_price)
            & (df_scan["日均量(M)"] >= min_vol_m)
            & (df_scan["ATR%"] >= min_atr)
            & (df_scan["24H新聞"] >= min_news)
        )
        filtered = df_scan[mask].copy() if only_pass else df_scan.copy()
        if filtered.empty and only_pass:
            st.info("嚴格條件下暫時冇股票完全達標（可能係休市/盤前較靜），已自動顯示熱度最高前 10 隻俾你參考。")
            filtered = df_scan.head(10).copy()

        top_stock = filtered.iloc[0]
        m1, m2, m3 = st.columns(3)
        m1.metric("已掃描候選股", f"{len(df_scan)} 隻")
        m2.metric("達標熱股", f"{int(mask.sum())} 隻")
        m3.metric("今日 SMC 焦點王", f"{top_stock['代碼']}", f"熱度 {top_stock['SMC 熱度分']}/100")

        st.dataframe(
            filtered,
            use_container_width=True,
            hide_index=True,
            column_config={
                "SMC 熱度分": st.column_config.ProgressColumn("SMC 熱度分", min_value=0, max_value=100, format="%d 分"),
                "盤前/漲跌%": st.column_config.NumberColumn("盤前/漲跌%", format="%+.2f%%"),
                "ATR%": st.column_config.NumberColumn("ATR%", format="%.2f%%"),
                "24H新聞": st.column_config.NumberColumn("24H新聞", format="%d 則"),
            },
        )
        st.caption(f"數據來源：Yahoo Finance（最後 K 線：{df_scan['最後更新'].iloc[0]}）。已自動剔除股價低於 ${min_price:.0f} 嘅細價妖股。")

        st.divider()
        st.markdown("#### 📊 揀一隻熱股：自動睇 SMC 圖 + 今日最新催化劑新聞")
        sc1, sc2, sc3 = st.columns([2, 1.3, 1.3])
        selected_ticker = sc1.selectbox("揀選焦點股：", filtered["代碼"].tolist(), index=0)
        selected_tf = sc2.selectbox("時間週期：", ["15m", "5m", "1h"], index=0)
        show_auto_fvg = sc3.checkbox("自動畫 FVG", value=True)

        with st.spinner(f"正在載入 {selected_ticker} ({selected_tf}) K 線圖..."):
            live_df = fetch_live_smc_chart(selected_ticker, selected_tf)

        if not live_df.empty:
            render_chart(build_live_smc_fig(live_df, selected_ticker, selected_tf, show_auto_fvg, unlock_zoom), unlock_zoom)

        row_info = df_scan[df_scan["代碼"] == selected_ticker].iloc[0]
        pmh_txt = f"${row_info['PMH']}" if pd.notna(row_info["PMH"]) else "暫無盤前"
        pml_txt = f"${row_info['PML']}" if pd.notna(row_info["PML"]) else "暫無盤前"
        st.markdown(f"""
        <div class="tv-card">
            <b>⚡ {selected_ticker} SMC 盤前重點（熱度 {row_info['SMC 熱度分']}/100）：</b><br>
            • <b>催化劑類型</b>：{row_info['催化劑標籤']}（24H 內有 <b>{row_info['24H新聞']}</b> 則新聞）<br>
            • <b>前一日流動性</b>：PDH <code>${row_info['PDH']}</code> ｜ PDL <code>${row_info['PDL']}</code><br>
            • <b>今日盤前流動性</b>：PMH <code>{pmh_txt}</code> ｜ PML <code>{pml_txt}</code><br>
            • <b>即時狀態</b>：{row_info['趨勢偏向']} ｜ {row_info['SMC 位置']} ｜ RVOL = <b>{row_info['RVOL']}x</b>
        </div>
        """, unsafe_allow_html=True)

        st.markdown(f"**📰 {selected_ticker} 最新催化劑新聞（Yahoo Finance）**")
        t_news = news_map.get(selected_ticker, {}).get("headlines", [])
        if not t_news:
            st.caption("暫時未有最新財經新聞標題。")
        else:
            for item in t_news:
                badge = "🔥" if item["fresh"] else "📄"
                if item["link"]:
                    st.markdown(f"- {badge} [{item['title']}]({item['link']})  `{item['publisher']} · {item['age']}`")
                else:
                    st.markdown(f"- {badge} {item['title']}  `{item['publisher']} · {item['age']}`")

# ==========================================
# TAB 1: 核心概念互動圖
# ==========================================
with tab1:
    concept = st.radio("選擇學習單元：", ["市場結構 (BOS/CHoCH)", "真假 Order Block", "50% 折價 / 溢價區"], horizontal=True)

    if concept == "市場結構 (BOS/CHoCH)":
        col_a, col_b, col_c = st.columns(3)
        show_hl = col_a.checkbox("顯示 HH/HL", value=True)
        show_bos = col_b.checkbox("顯示 BOS", value=True)
        show_choch = col_c.checkbox("顯示 CHoCH", value=True)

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
        fig = make_candle_fig(ms_candles, "市場結構：由多轉空 (BOS → CHoCH)", unlock_zoom=unlock_zoom)
        if show_hl:
            for px, py, txt, col in [
                (2, 104.7, "H", "#94A3B8"), (4, 100.4, "HL", BULL), (6, 107.8, "HH", BULL),
                (8, 103.2, "HL", BULL), (10, 110.8, "HH", BULL), (12, 104.9, "關鍵 HL", "#F59E0B"),
                (15, 102.2, "LL", BEAR), (16, 106.9, "LH", BEAR), (18, 99.5, "LL", BEAR),
            ]:
                fig.add_annotation(x=px, y=py, text=f"<b>{txt}</b>", showarrow=False, font=dict(color=col, size=11))
        if show_bos:
            fig.add_shape(type="line", x0=2, y0=104.2, x1=5.4, y1=104.2, line=dict(color=BULL, width=1.5, dash="dash"))
            fig.add_annotation(x=3.7, y=104.7, text="BOS", showarrow=False, font=dict(color=BULL, size=10))
            fig.add_shape(type="line", x0=6, y0=107.2, x1=9.4, y1=107.2, line=dict(color=BULL, width=1.5, dash="dash"))
            fig.add_annotation(x=7.7, y=107.7, text="BOS", showarrow=False, font=dict(color=BULL, size=10))
            fig.add_shape(type="line", x0=15, y0=103.0, x1=17.4, y1=103.0, line=dict(color=BEAR, width=1.5, dash="dash"))
            fig.add_annotation(x=16.3, y=102.3, text="BOS (空)", showarrow=False, font=dict(color=BEAR, size=10))
        if show_choch:
            fig.add_shape(type="line", x0=12, y0=105.6, x1=14.6, y1=105.6, line=dict(color=BEAR, width=2, dash="dot"))
            fig.add_annotation(x=14, y=105.6, text="<b>CHoCH 轉勢!</b>", showarrow=True, arrowhead=2, arrowcolor=BEAR, ax=32, ay=-26, font=dict(color="#FFF", size=11), bgcolor=BEAR, borderpad=3)
        render_chart(fig, unlock_zoom)
        st.markdown("""
        <div class="tv-card">
            <span class="tv-badge-bull">BOS 結構突破</span> 順勢突破前高（上升）或前低（下跌），確認趨勢延續。<br>
            <span class="tv-badge-bear">CHoCH 特徵改變</span> 逆勢實體跌穿最後一個有效 <b>HL</b>，係趨勢反轉第一個訊號。<br>
            <span class="tv-badge-warn">鐵律</span> 必須以 <b>K 線實體收線（Body Close）</b>為準；淨係影線拮穿即縮係掃流動性。
        </div>
        """, unsafe_allow_html=True)

    elif concept == "真假 Order Block":
        ob_mode = st.radio("切換圖表對比：", ["✅ 有效高勝率 OB", "❌ 無效假 OB（陷阱）"], horizontal=True)
        if ob_mode.startswith("✅"):
            entry_style = st.radio("選擇入場派別：", ["穩陣派：OB 頂部 (Open)", "狙擊派：OB 50% 中間位 (MT)"], horizontal=True)
            ob_candles = [
                (1, 104.0, 104.4, 102.5, 102.8), (2, 102.8, 103.2, 101.6, 101.9),
                (3, 101.9, 103.4, 101.8, 103.0), (4, 103.0, 103.2, 101.65, 102.0),
                (5, 102.0, 102.1, 100.4, 100.8), (6, 100.8, 103.8, 100.7, 103.6),
                (7, 103.6, 106.5, 103.4, 106.2), (8, 106.2, 107.2, 105.2, 105.6),
                (9, 105.6, 105.8, 103.6, 103.9), (10, 103.9, 104.1, 101.9, 102.2),
                (11, 102.2, 102.4, 101.1, 102.3), (12, 102.3, 105.4, 102.2, 105.1),
                (13, 105.1, 108.4, 104.9, 108.0),
            ]
            fig = make_candle_fig(ob_candles, "有效 Bullish OB：掃 SSL + FVG + BOS + 首次回踩", unlock_zoom=unlock_zoom)
            fig.add_shape(type="line", x0=1.5, y0=101.6, x1=5.4, y1=101.6, line=dict(color=BEAR, width=1.4, dash="dot"))
            fig.add_annotation(x=3.0, y=101.15, text="SSL 止損池", showarrow=False, font=dict(color=BEAR, size=10))
            fig.add_shape(type="rect", x0=4.6, y0=100.4, x1=12.6, y1=102.1, fillcolor=BLUE_FILL, line=dict(color="#2962FF", width=1.5))
            fig.add_annotation(x=7.2, y=100.75, text="<b>Bullish OB</b>", showarrow=False, font=dict(color="#93C5FD", size=11))
            fig.add_shape(type="rect", x0=5.5, y0=102.1, x1=10.5, y1=103.4, fillcolor=YELLOW_FILL, line=dict(color="#F59E0B", width=1, dash="dot"))
            fig.add_annotation(x=8.2, y=102.75, text="FVG 缺口", showarrow=False, font=dict(color="#FCD34D", size=10))
            fig.add_shape(type="line", x0=1, y0=104.4, x1=7.5, y1=104.4, line=dict(color=BULL, width=1.4, dash="dash"))
            fig.add_annotation(x=6.6, y=104.85, text="BOS", showarrow=False, font=dict(color=BULL, size=10))
            entry_p = 102.0 if "穩陣派" in entry_style else 101.25
            entry_lbl = "Entry: OB Open (102.0)" if "穩陣派" in entry_style else "Entry: 50% MT (101.25)"
            fig.add_shape(type="line", x0=9.5, y0=entry_p, x1=13.4, y1=entry_p, line=dict(color="#FFF", width=1.6, dash="dash"))
            fig.add_annotation(x=12.1, y=entry_p + 0.35, text=f"<b>{entry_lbl}</b>", showarrow=False, font=dict(color="#FFF", size=10))
            fig.add_shape(type="line", x0=4.6, y0=100.15, x1=13.4, y1=100.15, line=dict(color=BEAR, width=1.6))
            fig.add_annotation(x=11.8, y=99.7, text="SL: OB 最低點下方 (100.15)", showarrow=False, font=dict(color=BEAR, size=10))
            render_chart(fig, unlock_zoom)
        else:
            fake_candles = [
                (1, 106.0, 106.4, 104.8, 105.0), (2, 105.0, 105.2, 103.5, 103.8),
                (3, 103.8, 104.5, 103.6, 104.3), (4, 104.3, 104.8, 104.0, 104.5),
                (5, 104.5, 104.6, 103.7, 104.0), (6, 104.0, 104.3, 103.6, 104.1),
                (7, 104.1, 104.2, 101.8, 102.0), (8, 102.0, 102.3, 100.5, 100.8),
            ]
            fig = make_candle_fig(fake_candles, "無效假 OB：冇掃流動性 + 冇 FVG + 冇 BOS = 一掂即穿", unlock_zoom=unlock_zoom)
            fig.add_shape(type="rect", x0=1.6, y0=103.5, x1=7.5, y1=105.0, fillcolor=RED_FILL, line=dict(color=BEAR, width=1.4, dash="dot"))
            fig.add_annotation(x=4.5, y=105.35, text="❌ 假 OB（冇 FVG / 冇 BOS / 重複回踩）", showarrow=False, font=dict(color=BEAR, size=11))
            fig.add_annotation(x=7.0, y=102.0, text="<b>直接打穿止損!</b>", showarrow=True, arrowhead=2, arrowcolor=BEAR, ax=-35, ay=28, bgcolor=BEAR, font=dict(color="#FFF", size=10))
            render_chart(fig, unlock_zoom)
    else:
        sim_price = st.slider("模擬現價（波段低點 $100 → 高點 $110）", min_value=100.0, max_value=110.0, value=103.2, step=0.1)
        retrace_pct = (110.0 - sim_price) / 10.0 * 100
        fig = go.Figure()
        fig.add_shape(type="rect", x0=0, y0=105, x1=10, y1=110, fillcolor=RED_FILL, line=dict(width=0))
        fig.add_shape(type="rect", x0=0, y0=100, x1=10, y1=105, fillcolor=GREEN_FILL, line=dict(width=0))
        fig.add_shape(type="rect", x0=0, y0=102.1, x1=10, y1=103.82, fillcolor=YELLOW_FILL, line=dict(color="#F59E0B", width=1, dash="dot"))
        fig.add_shape(type="line", x0=0, y0=105, x1=10, y1=105, line=dict(color="#FFF", width=1.8, dash="dash"))
        fig.add_trace(go.Scatter(x=[1, 5, 8], y=[100, 110, sim_price], mode="lines+markers", line=dict(color="#E2E8F0", width=2.5), marker=dict(size=[7, 7, 13], color=[BULL, BULL, "#2962FF"])))
        fig.add_annotation(x=2.2, y=108.5, text="Premium 溢價區 (>50%)<br>做多太貴，唔好追高", showarrow=False, font=dict(color="#FCA5A5", size=11))
        fig.add_annotation(x=2.2, y=105.45, text="50% 均衡點 ($105.0)", showarrow=False, font=dict(color="#FFF", size=10))
        fig.add_annotation(x=2.2, y=102.95, text="✨ OTE 黃金區 (61.8% - 79%)", showarrow=False, font=dict(color="#FCD34D", size=11))
        fig.add_annotation(x=2.2, y=100.9, text="Discount 折價區 (<50%)：搵 OB / FVG 做多", showarrow=False, font=dict(color="#6EE7B7", size=11))
        fig.add_annotation(x=8, y=sim_price + 0.65, text=f"<b>現價 ${sim_price:.1f}</b>", showarrow=False, font=dict(color="#FFF", size=11), bgcolor="#2962FF", borderpad=3)
        fig.update_layout(paper_bgcolor=BG, plot_bgcolor=BG, height=340, margin=dict(l=8, r=42, t=20, b=20), xaxis=dict(visible=False, range=[0, 10], fixedrange=True), yaxis=dict(side="right", range=[99.2, 111.0], gridcolor=GRID, tickfont=dict(color="#94A3B8"), fixedrange=True), showlegend=False)
        render_chart(fig, False)
        if sim_price > 105.0:
            st.warning(f"⚠️ 現價 **${sim_price:.1f}**（回調僅 {retrace_pct:.0f}%）處於 **Premium 溢價區**：忍手唔好追高！")
        elif 102.1 <= sim_price <= 103.82:
            st.success(f"🔥 現價 **${sim_price:.1f}**（回調 {retrace_pct:.0f}%）踩入 **OTE 黃金折價區 (61.8%–79%)**！")
        else:
            st.info(f"✅ 現價 **${sim_price:.1f}**（回調 {retrace_pct:.0f}%）處於 **Discount 折價區**。")

# ==========================================
# TAB 2: MTF 慢速步進教學
# ==========================================
with tab2:
    if "mtf_step" not in st.session_state:
        st.session_state.mtf_step = 1
    c_prev, c_lbl, c_next = st.columns([1, 2, 1])
    if c_prev.button("⬅️ 上一步", use_container_width=True):
        st.session_state.mtf_step = max(1, st.session_state.mtf_step - 1)
    if c_next.button("下一步 ➡️", use_container_width=True, type="primary"):
        st.session_state.mtf_step = min(6, st.session_state.mtf_step + 1)
    c_lbl.markdown(f"<div style='text-align:center; padding-top:6px; font-weight:700;'>Step {st.session_state.mtf_step} / 6</div>", unsafe_allow_html=True)
    step = st.session_state.mtf_step
    st.progress(step / 6)

    if step in (1, 2):
        htf_c = [(1, 98.0, 99.5, 97.6, 99.2), (2, 99.2, 102.0, 99.0, 101.6), (3, 101.6, 101.9, 100.0, 100.3), (4, 100.3, 104.2, 100.2, 103.9), (5, 103.9, 106.8, 103.7, 106.4), (6, 106.4, 108.0, 106.0, 107.6), (7, 107.6, 107.8, 105.6, 106.0), (8, 106.0, 106.3, 104.0, 104.3)]
        if step == 2:
            htf_c.append((9, 104.3, 104.5, 101.4, 101.8))
        fig = make_candle_fig(htf_c, f"Step {step}｜HTF (1H 圖)：定方向與畫埋伏區", unlock_zoom=unlock_zoom)
        fig.add_shape(type="line", x0=2, y0=102.0, x1=5, y1=102.0, line=dict(color=BULL, width=1.4, dash="dash"))
        fig.add_shape(type="line", x0=5.5, y0=108.0, x1=9.5, y1=108.0, line=dict(color=BEAR, width=1.4, dash="dot"))
        if step == 2:
            fig.add_shape(type="rect", x0=2.6, y0=100.0, x1=9.5, y1=101.9, fillcolor=BLUE_FILL, line=dict(color="#2962FF", width=1.6))
        render_chart(fig, unlock_zoom)
        st.info("Step 1–2：喺 1H 確認向上 BOS 定大方向，再喺 50% 折價區畫出 1H OB 藍框等回調。")
    elif step in (3, 4):
        mtf_c = [(1, 103.0, 103.2, 101.8, 102.0), (2, 102.0, 102.2, 100.9, 101.2), (3, 101.2, 102.1, 101.1, 101.9), (4, 101.9, 102.0, 100.92, 101.3), (5, 101.3, 101.8, 101.1, 101.6)]
        if step == 4:
            mtf_c.extend([(6, 101.6, 101.7, 100.25, 101.45), (7, 101.45, 102.4, 101.35, 102.3)])
        fig = make_candle_fig(mtf_c, f"Step {step}｜MTF (15M 圖)：藍框內等掃流動性", unlock_zoom=unlock_zoom)
        fig.add_shape(type="rect", x0=0.5, y0=100.0, x1=7.5, y1=101.9, fillcolor=BLUE_FILL, line=dict(color="#2962FF", width=1.2))
        fig.add_shape(type="line", x0=1.5, y0=100.9, x1=6.5, y1=100.9, line=dict(color=BEAR, width=1.6, dash="dash"))
        if step == 4:
            fig.add_annotation(x=6, y=100.25, text="<b>Liquidity Sweep!</b>", showarrow=True, arrowhead=2, arrowcolor="#F59E0B", ax=-15, ay=30, bgcolor="#F59E0B", font=dict(color="#000", size=10))
        render_chart(fig, unlock_zoom)
        st.info("Step 3–4：喺 15M 等價格插穿雙底 SSL 掃走散戶止損並快速縮腳收回。")
    else:
        ltf_c = [(1, 101.6, 101.7, 100.9, 101.1), (2, 101.1, 101.2, 100.25, 100.6), (3, 100.6, 101.5, 100.55, 101.4), (4, 101.4, 102.7, 101.35, 102.5), (5, 102.5, 103.2, 102.2, 102.9)]
        if step == 6:
            ltf_c.extend([(6, 102.9, 103.0, 101.9, 102.1), (7, 102.1, 102.2, 101.45, 102.0), (8, 102.0, 103.8, 101.9, 103.6), (9, 103.6, 105.0, 103.4, 104.8), (10, 104.8, 107.6, 104.6, 107.3)])
        fig = make_candle_fig(ltf_c, f"Step {step}｜LTF (1M/5M 圖)：CHoCH 確認、掛單與 SL/TP", unlock_zoom=unlock_zoom)
        fig.add_shape(type="line", x0=1, y0=101.7, x1=4.5, y1=101.7, line=dict(color=BULL, width=1.6, dash="dash"))
        fig.add_shape(type="rect", x0=3.5, y0=101.5, x1=8.0, y1=102.2, fillcolor=YELLOW_FILL, line=dict(color="#F59E0B", width=1.3))
        if step == 6:
            fig.add_shape(type="rect", x0=7.0, y0=100.15, x1=10.4, y1=101.8, fillcolor=RED_FILL, line=dict(color=BEAR, width=1.2))
            fig.add_shape(type="rect", x0=7.0, y0=101.8, x1=10.4, y1=107.6, fillcolor=GREEN_FILL, line=dict(color=BULL, width=1.2))
        render_chart(fig, unlock_zoom)
        st.success("Step 5–6：等 1M/5M 實體 CHoCH + 留 FVG，回踩掛 Limit 單，SL 放 Sweep 低點下方，1:2 先平一半加保本！")

# ==========================================
# TAB 3: TSLA 實盤復盤
# ==========================================
with tab3:
    tsla_view = st.radio("選擇 TSLA 視角：", ["1H 大方向", "15M 關鍵位 & 夜盤", "1M 入場復盤", "劇本 A / B"], horizontal=True)
    if tsla_view == "1H 大方向":
        t_1h = [("Nov 24", 374, 393.5, 372, 391), ("Nov 25", 391, 392, 376, 383), ("Nov 26", 383, 384, 358, 363), ("Nov 27", 363, 383, 362, 381), ("Nov 28", 381, 401, 380, 399), ("Nov 30a", 399, 416.5, 398, 406), ("Nov 30b", 406, 414.5, 404.5, 413), ("Dec 1a", 413, 421, 411.2, 419.5), ("Dec 1b", 419.5, 425.5, 418.8, 424.8)]
        fig = make_candle_fig(t_1h, "TSLA 1H：強勢雙 BOS（$404–$412 藍框需求區）", unlock_zoom=unlock_zoom)
        fig.add_shape(type="rect", x0="Nov 30a", y0=404, x1="Dec 1b", y1=412, fillcolor=BLUE_FILL, line=dict(color="#2962FF", width=1.4))
        render_chart(fig, unlock_zoom)
    elif tsla_view == "15M 關鍵位 & 夜盤":
        t_15m = [("30日尾", 412.5, 414.5, 412.0, 413.5), ("開市掃", 413.5, 414.0, 411.2, 413.8), ("急升1", 413.8, 418.8, 413.6, 418.2), ("回踩", 418.2, 420.5, 417.5, 419.8), ("急升2", 419.8, 425.4, 419.5, 424.6), ("午盤1", 424.6, 424.9, 421.6, 422.4), ("午盤2", 422.4, 423.8, 421.5, 422.2), ("尾市", 422.2, 425.38, 422.0, 424.8), ("夜盤", 424.8, 424.8, 419.0, 419.16)]
        fig = make_candle_fig(t_15m, "TSLA 15M：EQH ($425.4) / SSL ($421.5) / 黃框 ($416–$419.5)", unlock_zoom=unlock_zoom)
        fig.add_shape(type="rect", x0="急升1", y0=416.0, x1="夜盤", y1=419.5, fillcolor=YELLOW_FILL, line=dict(color="#F59E0B", width=1.4))
        fig.add_shape(type="line", x0="30日尾", y0=419.16, x1="夜盤", y1=419.16, line=dict(color="#A855F7", width=1.6, dash="dash"))
        render_chart(fig, unlock_zoom)
    elif tsla_view == "1M 入場復盤":
        t_1m = [("20:00", 413.2, 414.0, 412.6, 413.4), ("09:30", 413.4, 413.6, 411.2, 412.8), ("09:38", 412.8, 417.5, 412.6, 417.2), ("09:45", 417.2, 420.8, 416.8, 420.2), ("10:05", 420.2, 420.5, 418.7, 419.0), ("10:20", 419.0, 422.4, 418.8, 422.0), ("10:45", 422.0, 425.4, 421.6, 424.9)]
        fig = make_candle_fig(t_1m, "TSLA 1M：Entry $419｜SL $416.5｜TP $425.4 (1:2.56)", unlock_zoom=unlock_zoom)
        fig.add_shape(type="rect", x0="10:05", y0=416.5, x1="10:45", y1=419.0, fillcolor=RED_FILL, line=dict(color=BEAR, width=1.2))
        fig.add_shape(type="rect", x0="10:05", y0=419.0, x1="10:45", y1=425.4, fillcolor=GREEN_FILL, line=dict(color=BULL, width=1.2))
        render_chart(fig, unlock_zoom)
    else:
        st.markdown("""
        <div class="tv-card">
            <span class="tv-badge-bull">劇本 A（淺回調）</span> 守穩 $416–$419.50 黃框 + LTF CHoCH + FVG → 做多睇 $425.40。<br><br>
            <span class="tv-badge-warn">劇本 B（深回調）</span> 實體跌穿 $416 唔接飛刀，等跌入 $405–$412 藍框再等 5M CHoCH 做多。
        </div>
        """, unsafe_allow_html=True)

# ==========================================
# TAB 4: 風控計算機 + 5秒檢查表
# ==========================================
with tab4:
    st.markdown("#### 🧮 SMC 倉位與盈虧比計算機")
    c1, c2 = st.columns(2)
    cap = c1.number_input("總本金 (USD)", min_value=100.0, value=10000.0, step=500.0)
    risk_pct = c2.number_input("單筆最大風險 (%)", min_value=0.1, max_value=5.0, value=1.0, step=0.25)
    c3, c4, c5 = st.columns(3)
    entry = c3.number_input("入場價 Entry", min_value=0.01, value=419.0, step=0.5, format="%.2f")
    sl = c4.number_input("止損價 SL", min_value=0.01, value=416.5, step=0.5, format="%.2f")
    tp = c5.number_input("止盈價 TP", min_value=0.01, value=425.4, step=0.5, format="%.2f")

    risk_per_share = abs(entry - sl)
    reward_per_share = abs(tp - entry)
    max_loss_usd = cap * (risk_pct / 100.0)
    if risk_per_share > 0:
        direction = "做多 (Long)" if entry > sl else "做空 (Short)"
        valid_tp = (tp > entry) if entry > sl else (tp < entry)
        shares = int(max_loss_usd // risk_per_share)
        rr = reward_per_share / risk_per_share if valid_tp else 0.0
        est_profit = shares * reward_per_share if valid_tp else 0.0
        m1, m2, m3 = st.columns(3)
        m1.metric("建議買入股數", f"{shares} 股", direction)
        m2.metric("盈虧比 (R:R)", f"1 : {rr:.2f}", "✅ 達標" if rr >= 2.0 else "⚠️ <1:2")
        m3.metric("打中 TP 淨賺", f"+${est_profit:,.1f}", f"最大蝕 -${max_loss_usd:,.0f}")

    st.divider()
    st.markdown("#### ✅ 落單前 5 秒 Check-list")
    score = sum([
        st.checkbox("1. 順大勢：同 1H 結構一致"),
        st.checkbox("2. 到關鍵位：已進入 50% 折價區 OB / FVG"),
        st.checkbox("3. 掃咗流動性：入場前有明顯掃穿 SSL / 盤前低點"),
        st.checkbox("4. 有確認訊號：1M/5M 出現帶 FVG 嘅實體 CHoCH"),
        st.checkbox("5. 盈虧比夠靚：至少 1:2 或以上"),
    ])
    if score == 5:
        st.success("🚀 5/5 條件全齊！可以按計劃掛 Limit 單並設好 SL！")
    else:
        st.warning(f"🛑 目前符合 {score}/5 項：未齊晒唔好衝動落單。")

# ==========================================
# TAB 5: 實戰測驗
# ==========================================
with tab5:
    st.markdown("#### 🎯 SMC 實戰小測驗")
    q1 = st.radio("Q1. 上升趨勢中，K 線只用下影線拮穿前一個 HL，收線時實體收返喺上方，屬於？", ["A. 真 CHoCH", "B. 流動性獵殺 (Sweep)，唔算真轉勢", "C. Bearish BOS"], index=None)
    if q1:
        st.success("✅ 啱晒！") if q1.startswith("B") else st.error("❌ 影線拮穿即縮屬於掃流動性，必須睇實體收線！")
    q2 = st.radio("Q2. 邊一項「唔係」高勝率有效 Bullish OB 嘅必備條件？", ["A. 留低明顯 FVG", "B. 實體突破前高 (BOS)", "C. 價格已來回踩過 3 次以上"], index=None)
    if q2:
        st.success("✅ 啱晒！踩過幾次代表大戶單已消化。") if q2.startswith("C") else st.error("❌ 有效 OB 要係未曾回踩過（Unmitigated）。")
    q3 = st.radio("Q3. $10,000 本金、單筆風險 1% ($100)，入場 $200、止損 $198，應買幾多股？", ["A. 20 股", "B. 50 股", "C. 100 股"], index=None)
    if q3:
        st.success("✅ 正確！$100 ÷ $2 = 50 股。") if q3.startswith("B") else st.error("❌ 公式：最大虧損 ÷ 每股止損距離 = 50 股。")
