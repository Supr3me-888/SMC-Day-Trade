import re
import json
import datetime
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
import streamlit.components.v1 as components
import yfinance as yf

# ==========================================
# 1. 頁面設定：寬螢幕自適應（電腦/平板全闊 + 手機滿版）
# ==========================================
st.set_page_config(
    page_title="SMC 港美股實戰 App",
    page_icon="📱",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
        background-color: #0B0E14 !important;
        color: #E2E8F0 !important;
    }
    [data-testid="stWidgetLabel"] p,
    .stRadio label p,
    .stCheckbox label p,
    .stSelectbox label p,
    .stSlider label p,
    .stNumberInput label p,
    .stTextInput label p {
        color: #E2E8F0 !important;
        font-weight: 600 !important;
    }
    [data-testid="stDialog"] div[role="dialog"] {
        background-color: #0B0E14 !important;
        color: #E2E8F0 !important;
        border: 1px solid #2A2E39;
        width: 96vw !important;
        max-width: 1450px !important;
    }
    .block-container {
        padding-top: 0.75rem;
        padding-bottom: 4.5rem;
        padding-left: 1.2rem;
        padding-right: 1.2rem;
        max-width: 1440px;
    }
    @media (max-width: 768px) {
        .block-container {
            padding-left: 0.55rem;
            padding-right: 0.55rem;
        }
    }
    footer {visibility: hidden;}
    header[data-testid="stHeader"] {background: rgba(11,14,20,0.88) !important; height: 2.6rem;}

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
    .stock-card-top1 {
        background: linear-gradient(145deg, #161E31 0%, #1C253B 100%);
        border: 1.5px solid #F59E0B;
        box-shadow: 0 0 14px rgba(245, 158, 11, 0.14);
    }
    .stock-card-top2 {
        border: 1.2px solid #3B82F6;
    }
    .stock-card-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 6px;
    }
    .rank-badge {
        display: inline-block;
        padding: 2px 9px;
        border-radius: 8px;
        font-size: 0.78rem;
        font-weight: 800;
        margin-right: 7px;
        vertical-align: middle;
    }
    .rank-1 {background: linear-gradient(90deg, #F59E0B, #D97706); color: #0B0E14;}
    .rank-2 {background: rgba(59,130,246,0.28); color: #93C5FD; border: 1px solid #3B82F6;}
    .rank-3 {background: rgba(168,85,247,0.24); color: #D8B4FE; border: 1px solid #A855F7;}
    .rank-n {background: #1E2436; color: #94A3B8; border: 1px solid #2E364D;}
    .stock-sym {font-size: 1.08rem; font-weight: 800; color: #F8FAFC; vertical-align: middle;}
    .stock-name {font-size: 0.82rem; color: #94A3B8; margin-left: 6px; font-weight: 500; vertical-align: middle;}
    .stock-price {font-size: 1.05rem; font-weight: 800; text-align: right; color: #F8FAFC;}
    .stock-chg-up {color: #26A69A; font-size: 0.82rem; font-weight: 700;}
    .stock-chg-dn {color: #EF5350; font-size: 0.82rem; font-weight: 700;}
    .stock-meta {display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; font-size: 0.76rem;}
    .pill {
        background: #1E2436; color: #CBD5E1; border: 1px solid #2E364D;
        padding: 2px 8px; border-radius: 999px; font-weight: 600;
    }
    .pill-rec {background: rgba(41,98,255,0.22); color: #93C5FD; border-color: rgba(59,130,246,0.65);}
    .pill-hot {background: rgba(245,158,11,0.18); color: #FBBF24; border-color: rgba(245,158,11,0.55);}
    .pill-bull {background: rgba(38,166,154,0.16); color: #2DD4BF; border-color: rgba(38,166,154,0.5);}
    .pill-bear {background: rgba(239,83,80,0.16); color: #F87171; border-color: rgba(239,83,80,0.5);}
    .pill-neu {background: rgba(148,163,184,0.16); color: #CBD5E1; border-color: rgba(148,163,184,0.45);}
    .rec-reason-box {
        margin-top: 7px;
        padding: 6px 10px;
        background: rgba(41, 98, 255, 0.10);
        border-left: 3px solid #3B82F6;
        border-radius: 6px;
        font-size: 0.8rem;
        color: #E2E8F0;
        line-height: 1.45;
    }
    .stock-levels {
        margin-top: 8px; padding-top: 7px; border-top: 1px dashed #2A2E39;
        font-size: 0.77rem; color: #94A3B8; display: flex;
        justify-content: space-between; flex-wrap: wrap; gap: 4px;
    }
    .tv-card {
        background-color: #131722; border: 1px solid #2A2E39; border-radius: 12px;
        padding: 13px 15px; margin-bottom: 10px; line-height: 1.65; font-size: 0.89rem;
    }
    .tf-card {
        background: #131722; border-left: 4px solid #2962FF;
        border-top: 1px solid #2A2E39; border-right: 1px solid #2A2E39; border-bottom: 1px solid #2A2E39;
        border-radius: 10px; padding: 12px 14px; margin-bottom: 10px; line-height: 1.65; font-size: 0.88rem;
    }
    .tf-card-bull {border-left-color: #26A69A;}
    .tf-card-bear {border-left-color: #EF5350;}
    .tf-card-neu {border-left-color: #F59E0B;}
    .tf-header {
        display: flex; justify-content: space-between; align-items: center;
        margin-bottom: 6px; font-weight: 800; font-size: 0.95rem; color: #F8FAFC;
    }
    .news-item-card {
        background: #10141F; border: 1px solid #262C3D; border-left: 3px solid #64748B;
        border-radius: 10px; padding: 11px 13px; margin-bottom: 9px; line-height: 1.6; font-size: 0.85rem;
    }
    .news-bull {border-left-color: #26A69A;}
    .news-bear {border-left-color: #EF5350;}
    .news-neu {border-left-color: #F59E0B;}
    .news-title-link {color: #E2E8F0 !important; text-decoration: none; font-weight: 700; font-size: 0.88rem;}
    .news-title-link:hover {text-decoration: underline; color: #60A5FA !important;}
    .tv-badge-bull {
        display: inline-block; background: rgba(8,153,129,0.2); color: #26A69A;
        border: 1px solid #26A69A; padding: 2px 8px; border-radius: 6px; font-size: 0.76rem; font-weight: 700;
    }
    .tv-badge-bear {
        display: inline-block; background: rgba(242,54,69,0.2); color: #F23645;
        border: 1px solid #F23645; padding: 2px 8px; border-radius: 6px; font-size: 0.76rem; font-weight: 700;
    }
    .tv-badge-warn {
        display: inline-block; background: rgba(245,158,11,0.2); color: #F59E0B;
        border: 1px solid #F59E0B; padding: 2px 8px; border-radius: 6px; font-size: 0.76rem; font-weight: 700;
    }
    div[data-testid="stMetric"] {
        background: #131722; border: 1px solid #2A2E39; border-radius: 10px; padding: 8px 10px;
    }
    div[data-testid="stMetricValue"] {font-size: 1.2rem; color: #F8FAFC;}
    div[data-testid="stMetricLabel"] {font-size: 0.76rem; color: #94A3B8;}
</style>
""", unsafe_allow_html=True)

# 顏色與股票池常數
BULL, BEAR, BG, GRID = "#26A69A", "#EF5350", "#0B0E14", "#1E222D"
BLUE_FILL = "rgba(41, 98, 255, 0.22)"
YELLOW_FILL = "rgba(245, 158, 11, 0.22)"
GREEN_FILL = "rgba(38, 166, 154, 0.20)"
RED_FILL = "rgba(239, 83, 80, 0.20)"

US_CORE_POOL = [
    "SPY", "QQQ", "NVDA", "TSLA", "AAPL", "MSFT", "META", "AMZN",
    "AMD", "PLTR", "COIN", "NFLX", "GOOGL", "AVGO", "MSTR", "MU",
    "IBIT", "SOXL", "CRWD", "PANW", "SMCI", "ARM", "INTC", "BABA",
]

HK_NAME_MAP = {
    "0700.HK": ("騰訊", 100), "9988.HK": ("阿里巴巴", 100), "3690.HK": ("美團", 100),
    "1810.HK": ("小米", 200), "1211.HK": ("比亞迪", 500), "0981.HK": ("中芯國際", 500),
    "0388.HK": ("港交所", 100), "0005.HK": ("匯豐控股", 400), "9618.HK": ("京東", 50),
    "9888.HK": ("百度", 50), "1024.HK": ("快手", 100), "9999.HK": ("網易", 100),
    "9868.HK": ("小鵬汽車", 100), "2015.HK": ("理想汽車", 100), "0941.HK": ("中國移動", 500),
    "1299.HK": ("友邦保險", 200), "0883.HK": ("中海油", 1000), "2318.HK": ("中國平安", 500),
    "2800.HK": ("盈富基金", 500), "3033.HK": ("南方恒生科技", 200), "0992.HK": ("聯想集團", 2000),
    "1347.HK": ("華虹半導體", 1000), "0175.HK": ("吉利汽車", 1000), "3968.HK": ("招商銀行", 500),
}
HK_CORE_POOL = list(HK_NAME_MAP.keys())

CATALYST_RULES = {
    "📊 業績/指引": ["earnings", "guidance", "q1", "q2", "q3", "q4", "revenue", "eps", "beats", "misses", "profit", "outlook", "業績", "盈利", "盈喜", "盈警", "營收"],
    "🏦 大行評級": ["upgrade", "downgrade", "price target", "goldman", "morgan stanley", "jpmorgan", "analyst", "rating", "overweight", "underweight", "bank of america", "citi", "barclays", "ubs", "jefferies", "大行", "目標價", "評級", "高盛", "摩通"],
    "🤖 AI/晶片/產品": ["ai", "chip", "gpu", "nvidia", "quantum", "cyber", "cloud", "data center", "robotaxi", "autonomous", "launch", "delivery", "deliveries", "晶片", "半導體", "人工智能", "大模型", "交付"],
    "🏛️ 宏觀/政策/監管": ["fed", "tariff", "jobs", "nfp", "cpi", "rate", "china", "sec", "fda", "stimulus", "antitrust", "lawsuit", "probe", "recall", "ban", "政策", "減息", "關稅", "北水", "人行", "訴訟", "調查", "召回"],
    "💥 併購/資本動作": ["merger", "acquire", "acquisition", "buyout", "buyback", "contract", "deal", "partnership", "offering", "dilution", "split", "dividend", "回購", "配股", "收購", "中標", "合作", "派息"],
}

BULLISH_NEWS_KW = [
    "beat", "beats", "surge", "surges", "soar", "soars", "rally", "rallies", "jump", "jumps",
    "upgrade", "upgrades", "raised", "raises", "buyback", "record", "breakout", "strong",
    "approval", "approved", "partnership", "contract", "deal", "outperform", "bullish",
    "growth", "profit", "tactical buy", "higher", "gains", "overweight", "boost", "expands",
    "盈喜", "勝預期", "上調", "回購", "急升", "勁升", "突破", "創新高", "利好", "大增", "增持",
]

BEARISH_NEWS_KW = [
    "miss", "misses", "plunge", "plunges", "sink", "sinks", "crash", "tumble", "tumbles",
    "drop", "drops", "slump", "downgrade", "downgrades", "cut", "cuts", "lowered", "weak",
    "warning", "lawsuit", "probe", "investigation", "recall", "tariff", "ban", "offering",
    "dilution", "bearish", "underperform", "loss", "layoff", "selloff", "falls", "fell",
    "slips", "tanks", "disappoints", "slowdown",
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
        return f"{base.zfill(4)}.HK" if base.isdigit() else (s if s.endswith(".HK") else f"{s}.HK")
    return s.replace(".US", "")


def get_stock_display_name(ticker, market):
    return HK_NAME_MAP.get(ticker, (ticker.replace(".HK", ""), 100))[0] if market == "HK" else ""


def to_tradingview_symbol(ticker, market):
    if market == "HK":
        num = ticker.replace(".HK", "").lstrip("0") or "0"
        return f"HKEX:{num}"
    return ticker.upper()


# ==========================================
# 2. 大尺寸 TradingView 官方圖 + Plotly 放大引擎
# ==========================================
def render_tradingview_widget(ticker, interval="15m", market="US", height=680, show_side_toolbar=True, theme_light=False):
    tf_map = {"1m": "1", "5m": "5", "15m": "15", "1h": "60"}
    tv_symbol = to_tradingview_symbol(ticker, market)
    tv_interval = tf_map.get(interval, "15")
    bg_hex = "#FFFFFF" if theme_light else "#0B0E14"
    grid_rgba = "rgba(42, 46, 57, 0.08)" if theme_light else "rgba(30, 34, 45, 0.5)"

    cfg = {
        "autosize": False,
        "width": "100%",
        "height": int(height),
        "symbol": tv_symbol,
        "interval": tv_interval,
        "timezone": "Asia/Hong_Kong",
        "theme": "light" if theme_light else "dark",
        "style": "1",
        "locale": "zh_TW",
        "backgroundColor": bg_hex,
        "gridColor": grid_rgba,
        "hide_top_toolbar": False,
        "hide_side_toolbar": not show_side_toolbar,
        "allow_symbol_change": True,
        "save_image": False,
        "calendar": False,
        "studies": ["STD;EMA", "STD;MACD"],
        "support_host": "https://www.tradingview.com",
    }
    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  html, body {{margin:0; padding:0; width:100%; height:{int(height)}px; background:{bg_hex}; overflow:hidden;}}
  .tradingview-widget-container {{width:100% !important; height:{int(height)}px !important; border-radius:10px; overflow:hidden; border:1px solid #2A2E39; box-sizing:border-box;}}
  .tradingview-widget-container__widget {{width:100% !important; height:{int(height)}px !important;}}
</style>
</head>
<body>
  <div class="tradingview-widget-container">
    <div class="tradingview-widget-container__widget"></div>
    <script type="text/javascript" src="https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js" async>
    {json.dumps(cfg)}
    </script>
  </div>
</body>
</html>"""
    components.html(html, height=int(height) + 8, scrolling=False)


def make_candle_fig(candles, title="", height=460, unlock_zoom=False):
    fig = go.Figure(data=[go.Candlestick(
        x=[c[0] for c in candles], open=[c[1] for c in candles],
        high=[c[2] for c in candles], low=[c[3] for c in candles], close=[c[4] for c in candles],
        increasing=dict(line=dict(color=BULL, width=1.4), fillcolor=BULL),
        decreasing=dict(line=dict(color=BEAR, width=1.4), fillcolor=BEAR),
        name="Price",
    )])
    fig.update_layout(
        title=dict(text=title, font=dict(size=14, color="#E2E8F0"), x=0.02, y=0.96),
        paper_bgcolor=BG, plot_bgcolor=BG, height=height,
        margin=dict(l=6, r=48, t=38, b=28),
        xaxis=dict(rangeslider=dict(visible=False), gridcolor=GRID, tickfont=dict(color="#94A3B8", size=10), fixedrange=not unlock_zoom, showspikes=True, spikemode="across", spikecolor="#64748B", spikethickness=1),
        yaxis=dict(side="right", gridcolor=GRID, tickfont=dict(color="#94A3B8", size=10), fixedrange=not unlock_zoom, showspikes=True, spikemode="across", spikecolor="#64748B", spikethickness=1),
        showlegend=False, dragmode="pan" if unlock_zoom else False, hovermode="x unified",
    )
    return fig


@st.dialog("🔍 全螢幕放大睇圖模式", width="large")
def open_static_zoom_dialog(fig_dict):
    zc1, zc2 = st.columns([1.4, 1])
    gesture = zc1.radio("觸控手勢：", ["🔍 框選放大 (Zoom)", "✋ 拖移視角 (Pan)"], horizontal=True, key="dlg_static_gesture")
    h_opt = zc2.select_slider("圖表高度", options=[560, 680, 800], value=680, key="dlg_static_height")
    z_fig = go.Figure(fig_dict)
    z_fig.update_layout(
        height=h_opt, dragmode="zoom" if "Zoom" in gesture else "pan",
        xaxis=dict(fixedrange=False, showspikes=True, spikemode="across", spikecolor="#94A3B8", spikethickness=1),
        yaxis=dict(fixedrange=False, showspikes=True, spikemode="across", spikecolor="#94A3B8", spikethickness=1),
        margin=dict(l=8, r=56, t=42, b=34),
    )
    st.plotly_chart(z_fig, use_container_width=True, config={"displayModeBar": True, "scrollZoom": True, "modeBarButtonsToRemove": ["lasso2d", "select2d"], "displaylogo": False})
    st.caption("💡 提示：用手指/滑鼠框住 K 線區間即可放大特寫；雙擊圖表可一鍵還原。")


@st.dialog("📺 TradingView 超大螢幕畫線模式", width="large")
def open_tv_zoom_dialog(ticker, market, default_tf, theme_light=False):
    tf_list = ["1m", "5m", "15m", "1h"]
    c1, c2, c3 = st.columns([1, 1.3, 1])
    dlg_tf = c1.selectbox("時間週期", tf_list, index=tf_list.index(default_tf) if default_tf in tf_list else 2, key="dlg_tv_tf")
    dlg_tools = c2.checkbox("左側畫線工具列 (OB/FVG/Fib)", value=True, key="dlg_tv_tools")
    dlg_light = c3.checkbox("白底模式", value=theme_light, key="dlg_tv_light")
    render_tradingview_widget(ticker, dlg_tf, market, height=760, show_side_toolbar=dlg_tools, theme_light=dlg_light)
    st.caption("💡 提示：電話橫置睇會更闊！左上角可自由改週期或加 EMA/VWAP 指標。")


@st.dialog("🔍 Plotly SMC 全螢幕放大睇圖", width="large")
def open_live_zoom_dialog(ticker, market, default_tf, default_fvg, default_eth, extra_levels):
    tf_list = ["1m", "5m", "15m", "1h"]
    r1a, r1b = st.columns([1.2, 1.8])
    dlg_tf = r1a.selectbox("時間週期", tf_list, index=tf_list.index(default_tf) if default_tf in tf_list else 2, key="dlg_live_tf")
    dlg_bars = r1b.slider("🔍 放大視野（最近 K 線支數，越細越放大）", 15, 140, 35, 5, key="dlg_live_bars")

    r2a, r2b, r2c = st.columns([1.2, 1, 1])
    dlg_gesture = r2a.radio("手勢：", ["🔍 框選", "✋ 拖移"], horizontal=True, label_visibility="collapsed", key="dlg_live_gest")
    dlg_fvg = r2b.checkbox("顯示 FVG", value=default_fvg, key="dlg_live_fvg")
    dlg_focus = r2c.checkbox("緊貼高低", value=True, key="dlg_live_focus")

    dlg_eth = default_eth
    if market == "US":
        dlg_eth = st.toggle("🌙 顯示盤前盤後 (ETH)｜關閉即只睇正股 (RTH)", value=default_eth, key="dlg_live_eth")
    dlg_h = st.select_slider("圖表高度 (px)", options=[560, 680, 800], value=680, key="dlg_live_h")

    df_live = fetch_mtf_bundle(ticker, market, use_eth=dlg_eth).get(dlg_tf, pd.DataFrame())
    if df_live.empty:
        st.warning(f"暫時未有 {ticker} 嘅 {dlg_tf} 數據，請切換其他時間週期。")
        return

    z_fig = build_live_smc_fig(
        df_live, ticker, dlg_tf, market, show_fvg=dlg_fvg, unlock_zoom=True,
        bars_to_show=dlg_bars, height=dlg_h, dragmode_opt="zoom" if "框選" in dlg_gesture else "pan",
        focus_candles=dlg_focus, use_eth=dlg_eth, extra_levels=extra_levels,
    )
    st.plotly_chart(z_fig, use_container_width=True, config={"displayModeBar": True, "scrollZoom": True, "modeBarButtonsToRemove": ["lasso2d", "select2d"], "displaylogo": False})
    st.caption("💡 提示：拉細滑桿（如 20–30 支）即可超清睇影線 Sweep 同 FVG；雙擊圖表重設視角。")


def render_chart(fig, unlock_zoom=False, zoom_key=None, show_zoom_btn=True):
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": unlock_zoom, "scrollZoom": unlock_zoom, "displaylogo": False})
    if show_zoom_btn and zoom_key:
        if st.button("🔍 放大全螢幕睇圖（框選特寫 / 十字線對價）", key=f"zbtn_{zoom_key}", use_container_width=True):
            open_static_zoom_dialog(fig.to_dict())


# ==========================================
# 3. Yahoo Finance 港美股雙市場數據 + SMC 綜合推薦評分引擎
# ==========================================
@st.cache_data(ttl=300, show_spinner=False)
def discover_hot_tickers(market="US"):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    found = []
    if market == "HK":
        try:
            r = requests.get("https://query1.finance.yahoo.com/v1/finance/trending/HK?count=20", headers=headers, timeout=6)
            if r.status_code == 200:
                for q in r.json().get("finance", {}).get("result", [{}])[0].get("quotes", []):
                    sym = q.get("symbol", "")
                    if sym.endswith(".HK") and sym.replace(".HK", "").isdigit():
                        found.append(normalize_ticker(sym, "HK"))
        except Exception:
            pass
        return tuple(list(dict.fromkeys(found + HK_CORE_POOL))[:28])

    try:
        r = requests.get("https://query1.finance.yahoo.com/v1/finance/trending/US?count=20", headers=headers, timeout=6)
        if r.status_code == 200:
            for q in r.json().get("finance", {}).get("result", [{}])[0].get("quotes", []):
                sym = q.get("symbol", "")
                if sym.isalpha() and 1 <= len(sym) <= 5:
                    found.append(sym.upper())
    except Exception:
        pass

    for scr_id in ("most_actives", "day_gainers", "day_losers"):
        try:
            r = requests.get(f"https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?scrIds={scr_id}&count=12", headers=headers, timeout=6)
            if r.status_code == 200:
                for q in r.json().get("finance", {}).get("result", [{}])[0].get("quotes", []):
                    sym = q.get("symbol", "")
                    if sym.isalpha() and 1 <= len(sym) <= 5 and (q.get("regularMarketPrice", 0) or 0) >= 5:
                        found.append(sym.upper())
        except Exception:
            pass
    return tuple(list(dict.fromkeys(found + US_CORE_POOL))[:32])


def _extract_ticker_df(raw_df, ticker):
    if raw_df is None or raw_df.empty:
        return pd.DataFrame()
    if isinstance(raw_df.columns, pd.MultiIndex):
        if ticker in raw_df.columns.get_level_values(0):
            df = raw_df[ticker].copy()
        elif ticker in raw_df.columns.get_level_values(1):
            df = raw_df.xs(ticker, axis=1, level=1).copy()
        else:
            return pd.DataFrame()
    else:
        df = raw_df.copy()
    df = df.loc[:, ~df.columns.duplicated()]
    needed = ["Open", "High", "Low", "Close", "Volume"]
    return df[needed].dropna(subset=["Close"]) if all(c in df.columns for c in needed) else pd.DataFrame()


def _to_market_tz(df, market):
    if df.empty:
        return df
    tz_name = "Asia/Hong_Kong" if market == "HK" else "America/New_York"
    df = df.copy()
    idx = pd.to_datetime(df.index)
    df.index = idx.tz_localize("UTC").tz_convert(tz_name) if idx.tz is None else idx.tz_convert(tz_name)
    return df


def _summarize_single_news_cantonese(title, summary, sent, ticker):
    full_txt = f"{title} {summary}".strip()
    low = full_txt.lower()
    pcts = re.findall(r"[+-]?\d+(?:\.\d+)?%", full_txt)
    dollars = re.findall(r"\$\d+(?:,\d{3})*(?:\.\d+)?(?:\s?(?:billion|million|B|M|bn|m))?", full_txt, flags=re.I)
    quarters = re.findall(r"\bQ[1-4]\b", full_txt)

    num_bits = ([quarters[0]] if quarters else []) + ([f"幅度 {', '.join(pcts[:2])}"] if pcts else []) + ([f"涉及金額/價位 {', '.join(dollars[:2])}"] if dollars else [])
    num_hint = f"（關鍵數字：{'；'.join(num_bits)}）" if num_bits else ""

    if any(k in low for k in ["earnings", "revenue", "eps", "guidance", "outlook", "q1", "q2", "q3", "q4", "業績", "盈喜", "盈警"]):
        has_pos = any(k in low for k in ["beat", "beats", "strong", "record", "raise", "raises", "raised", "higher", "盈喜", "勝預期", "大增"])
        has_neg = any(k in low for k in ["miss", "misses", "cut", "cuts", "weak", "lower", "disappoint", "loss", "plunge", "plunges", "sink", "sinks", "tumble", "slump", "盈警", "遜預期", "虧損", "插水", "急跌"])
        if has_neg and has_pos:
            return (
                f"最新業績雖然部分達標，但**未來指引遜預期或市場唔收貨**{num_hint}，引發資金急劇重新定價。",
                "🔴 **利淡主導（見光死/指引殺估值）**：機構最重視未來指引，開市易大幅低開並留低 Bearish FVG；切忌接飛刀，等反彈入溢價區 Bearish OB 先順勢沽。",
            )
        if has_neg or sent == "bear":
            return (
                f"最新業績或未來營收指引**遜於市場預期**{num_hint}，市場擔心增長放緩。",
                "🔴 **利淡衝擊**：容易引發機構止盈或調倉沽盤，開市可能低開砸穿前低並留低 Bearish FVG；切忌接飛刀，等反彈入溢價區 OB 受阻先順勢沽。",
            )
        if has_pos:
            return (
                f"公布最新業績或營運指引**好過市場預期**{num_hint}，反映基本面增長強勁。",
                "🟢 **利好催化**：機構大戶會上調估值並重新加倉，開市易高開留低 Bullish FVG；SMC 做法唔好高追，等 15M/5M 回踩 FVG 或掃低點後順勢做多。",
            )
        return (
            f"市場正聚焦 {ticker} 最新季績或營收展望{num_hint}，資金提早部署業績行情。",
            "🟡 **高波動預警**：業績前後波幅大幅擴張，大戶極常上下雙向掃流動性，建議收細倉位並嚴格等 5M 實體 CHoCH 確認。",
        )

    if any(k in low for k in ["upgrade", "downgrade", "price target", "analyst", "goldman", "morgan stanley", "jpmorgan", "bank of america", "citi", "barclays", "ubs", "jefferies", "大行", "目標價", "評級"]):
        brokers = [b for b in ["Goldman Sachs", "Morgan Stanley", "JPMorgan", "Bank of America", "Citigroup", "Citi", "Barclays", "UBS", "Jefferies", "Wedbush", "高盛", "摩通", "大摩"] if b.lower() in low]
        b_name = brokers[0] if brokers else "華爾街大行/分析師"
        if any(k in low for k in ["downgrade", "cut", "cuts", "lower", "underperform", "underweight", "sell", "下調"]):
            return f"**{b_name} 下調評級或劈目標價**{num_hint}，對短期估值轉趨審慎。", "🔴 **利淡壓力**：短線壓抑買盤並引發獲利回吐，留意反彈去昨日高點或上方 Bearish OB 會遇到明顯沽壓。"
        if any(k in low for k in ["upgrade", "raise", "raises", "raised", "bullish", "outperform", "overweight", "buy", "上調"]):
            return f"**{b_name} 調升評級或上調目標價**{num_hint}，公開唱好 {ticker} 前景。", "🟢 **利好催化**：易吸引早盤買盤湧入，但提防開市頭 15 分鐘借好消息先向下掃盤前低點（Judas Swing）先拉升。"
        return f"**{b_name} 發表最新研究報告**點評 {ticker} 估值同業務走勢{num_hint}。", "🟡 **市場關注度升溫**：有助推高成交量與流動性，觀察開市頭 30 分鐘機構選擇向邊面掃止損。"

    if any(k in low for k in ["offering", "dilution", "secondary", "配股", "增發"]):
        return f"公司傳出**配股 / 增發新股融資**消息{num_hint}，短期會攤薄現有股東權益。", "🔴 **直接利淡**：配股價附近會成為極強短期壓力位（容易形成 Bearish OB），多頭應避開，切勿急住撈底。"
    if any(k in low for k in ["buyback", "repurchase", "dividend", "回購", "派息"]):
        return f"公司宣布**股份回購或派息計劃**{num_hint}，管理層以真金白銀撐股價。", "🟢 **托底利好**：為股價下方提供實質買盤承接，回調入 1H / 15M Discount 折價區 OB 時支撐力特別強。"
    if any(k in low for k in ["merger", "acquire", "acquisition", "buyout", "contract", "deal", "partnership", "收購", "中標", "合作"]):
        return f"涉及**併購、重大合約或商業策略合作**進展{num_hint}，有機會改變中短期收入預期。", "🟢 **事件驅動**：資金會迅速重估前景並出現強勢單邊動能（Displacement），重點追蹤第一波急拉後留低嘅 FVG 回踩位。"
    if any(k in low for k in ["lawsuit", "probe", "investigation", "sec", "antitrust", "recall", "ban", "tariff", "訴訟", "調查", "召回", "關稅"]):
        return f"出現**監管調查、訴訟、產品召回或關稅政策風險**{num_hint}，增加短期不確定性。", "🔴 **避險沽壓**：機構傾向先行減倉避險，易出現突發急插掃穿止損，止損必須放喺結構極值之外。"
    if any(k in low for k in ["fed", "rate", "cpi", "nfp", "jobs", "inflation", "stimulus", "減息", "人行", "政策", "北水"]):
        return f"受**宏觀利率、經濟數據或政策消息**影響{num_hint}，牽動成個板塊嘅風險胃納。", "🟡 **板塊共振**：大盤同個股同步急波動，建議對照 SPY/QQQ（或恒指/科指）一齊睇，等假突破掃完先入場。"
    if any(k in low for k in ["ai", "chip", "gpu", "data center", "robotaxi", "autonomous", "delivery", "deliveries", "launch", "fda", "晶片", "半導體", "人工智能", "交付"]):
        if sent == "bull":
            return f"**AI / 晶片 / 新產品或交付數據傳出利好進展**{num_hint}，成為市場炒作焦點。", "🟢 **資金追捧**：科技熱點股易吸引動能資金湧入，適合順勢做 5M/1M 回踩 FVG 接力單，切忌喺溢價區頂位盲追。"
        if sent == "bear":
            return f"**新產品進度、供應鏈或交付數據受阻**{num_hint}，短線令市場失望。", "🔴 **情緒轉弱**：高估值科技股對進度放緩極為敏感，留意跌穿盤前低點/開市低點後嘅順勢空頭結構。"
        return f"市場熱議 {ticker} 喺 **AI、新產品或行業技術**上嘅最新動態{num_hint}。", "🟡 **熱度維持**：成交活躍度高，容易走標準 SMC 結構，按 15M/5M 技術方向順勢跟進即可。"
    if any(k in low for k in ["surge", "soar", "jump", "rally", "gains", "急升", "勁升"]):
        return f"市場報導 {ticker} 出現**明顯資金抽升異動**{num_hint}，交投轉趨活躍。", "🟢 **動能偏強**：大戶已啟動拉升，切忌睇到新聞先追高；等價格回落入起漲波段 50% 以下折價區 FVG 先上車。"
    if any(k in low for k in ["plunge", "sink", "crash", "tumble", "drop", "slump", "fall", "急跌", "插水"]):
        return f"市場報導 {ticker} 出現**顯著沽壓急挫**{num_hint}，引發市場恐慌討論。", "🔴 **沽壓釋放**：未見 15M/5M 掃低點收回＋實體 CHoCH 之前千祈唔好接飛刀，順勢等反彈入 Bearish FVG 觀察。"

    impact_default = (
        "🟢 **偏正面情緒**：有助帶動交投，配合技術面偏多結構可優先睇回調做多。" if sent == "bull" else
        "🔴 **偏謹慎情緒**：留意上方阻力區沽壓，做多要格外嚴格等 CHoCH 確認。" if sent == "bear" else
        "🟡 **中性背景資訊**：未見核彈級單邊消息，今日走勢以純技術面流動性（PDH/PDL、FVG/OB）為主導。"
    )
    return f"財經媒體最新焦點報導涉及 {ticker} 嘅業務動向或市場資金關注{num_hint}。", impact_default


def _parse_single_ticker_news(ticker):
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    recent_24h, tags, headlines = 0, set(), []
    try:
        for item in (yf.Ticker(ticker).news or [])[:10]:
            content = item.get("content") if isinstance(item.get("content"), dict) else item
            title = (content.get("title") or item.get("title") or "").strip()
            summary = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", (content.get("summary") or content.get("description") or "").strip())).strip()
            link = (content.get("canonicalUrl") or {}).get("url") or (content.get("clickThroughUrl") or {}).get("url") or item.get("link") or ""
            publisher = (content.get("provider") or {}).get("displayName") or item.get("publisher") or "Yahoo Finance"

            pub_dt = None
            if content.get("pubDate"):
                try:
                    pub_dt = datetime.datetime.fromisoformat(content["pubDate"].replace("Z", "+00:00"))
                except Exception:
                    pass
            elif item.get("providerPublishTime"):
                try:
                    pub_dt = datetime.datetime.fromtimestamp(int(item["providerPublishTime"]), tz=datetime.timezone.utc)
                except Exception:
                    pass

            hours_ago = (now_utc - pub_dt).total_seconds() / 3600.0 if pub_dt else 999.0
            is_fresh = hours_ago <= 24.0
            if is_fresh:
                recent_24h += 1

            lower_all = f"{title} {summary}".lower()
            item_tags = [tg for tg, kws in CATALYST_RULES.items() if any(kw in lower_all for kw in kws)]
            if is_fresh or len(headlines) < 3:
                tags.update(item_tags)

            b_hits = sum(1 for kw in BULLISH_NEWS_KW if kw in lower_all)
            s_hits = sum(1 for kw in BEARISH_NEWS_KW if kw in lower_all)
            sent = "bull" if b_hits > s_hits else ("bear" if s_hits > b_hits else "neu")

            if title:
                age_txt = f"{max(1, int(hours_ago))}h前" if hours_ago < 48 else "2日前+"
                what_yue, impact_yue = _summarize_single_news_cantonese(title, summary, sent, ticker)
                headlines.append({
                    "title": title, "summary": summary[:260], "publisher": publisher,
                    "age": age_txt, "link": link, "fresh": is_fresh, "sent": sent,
                    "tags": item_tags, "what_yue": what_yue, "impact_yue": impact_yue,
                })
    except Exception:
        pass
    return {"ticker": ticker, "news_24h": recent_24h, "catalysts": " / ".join(sorted(tags)[:2]) if tags else "一般資訊", "headlines": headlines[:6]}


@st.cache_data(ttl=300, show_spinner=False)
def generate_gemini_news_brief(ticker, disp_name, chg_pct, headlines_tuple, api_key):
    if not api_key or not headlines_tuple:
        return None
    news_lines = [f"{i}. [{age}] 標題: {t}\n   摘要: {s or '(無摘要)'}" for i, (t, s, age) in enumerate(headlines_tuple[:5], 1)]
    prompt = (
        f"你係專業港美股 SMC Day Trade 分析師。請用簡潔、地道香港廣東話分析股票 {ticker} {disp_name}（最新漲跌 {chg_pct:+.2f}%）嘅最新新聞：\n\n"
        + "\n".join(news_lines)
        + "\n\n請嚴格分 3 點回答（總字數 220 字內）：\n"
        "1. **發生咩事**：用 2 句講清核心事件、具體數字或大行名稱。\n"
        "2. **對股票實質影響**：講明係短線利好、利淡定消化完（有冇價聞背馳）。\n"
        "3. **SMC 日內操作留意位**：提點今日易唔易跳空留 FVG、或者開市會唔會借消息反向掃止損。"
    )
    try:
        resp = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}",
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=15,
        )
        return resp.json()["candidates"][0]["content"]["parts"][0]["text"] if resp.status_code == 200 else f"⚠️ Gemini API 異常 (HTTP {resp.status_code})"
    except Exception as e:
        return f"⚠️ 連接 Gemini API 失敗：{e}"


def _detect_recent_5m_fvg(i_df):
    """快速檢查最近 18 支 5M K 線有冇留低明顯機構動能 FVG"""
    if i_df is None or len(i_df) < 6:
        return None
    sub = i_df.tail(18)
    h, l, c = sub["High"].values, sub["Low"].values, sub["Close"].values
    for i in range(len(sub) - 2, 0, -1):
        min_gap = c[i] * 0.0010
        if l[i + 1] > h[i - 1] + min_gap:
            return "bull"
        if h[i + 1] < l[i - 1] - min_gap:
            return "bear"
    return None


@st.cache_data(ttl=180, show_spinner=False)
def run_smc_heat_screener(tickers_tuple, market="US"):
    """綜合計算『SMC 推薦分 (0-100)』：流通性 + 波幅動能 + 新聞催化劑共振 + SMC 掃盤/折溢價/FVG 結構，並自動將最推薦排頭"""
    tickers = list(tickers_tuple)
    if not tickers:
        return pd.DataFrame(), {}
    daily_raw = yf.download(tickers=tickers, period="1mo", interval="1d", group_by="ticker", auto_adjust=False, progress=False, threads=True)
    intraday_raw = yf.download(tickers=tickers, period="5d", interval="5m", prepost=(market == "US"), group_by="ticker", auto_adjust=False, progress=False, threads=True)

    tz_label = "HKT" if market == "HK" else "ET"
    prelim = []
    for t in tickers:
        d_df = _extract_ticker_df(daily_raw, t)
        i_df = _to_market_tz(_extract_ticker_df(intraday_raw, t), market)
        if d_df.empty or len(d_df) < 5 or i_df.empty:
            continue

        tr = pd.concat([(d_df["High"] - d_df["Low"]), (d_df["High"] - d_df["Close"].shift(1)).abs(), (d_df["Low"] - d_df["Close"].shift(1)).abs()], axis=1).max(axis=1)
        atr_14 = float(tr.tail(14).mean())
        avg_vol_20 = float(d_df["Volume"].tail(20).mean())
        rvol = (float(d_df["Volume"].iloc[-1]) / avg_vol_20) if avg_vol_20 > 0 else 1.0

        dates = sorted(set(i_df.index.date))
        today_bars = i_df[i_df.index.date == dates[-1]]
        sess_bars = today_bars.between_time("09:30", "10:00") if market == "HK" else today_bars.between_time("04:00", "09:29")

        prev_rth = pd.DataFrame()
        for dt in reversed(dates[:-1]):
            cand = i_df[i_df.index.date == dt] if market == "HK" else i_df[i_df.index.date == dt].between_time("09:30", "15:59")
            if not cand.empty:
                prev_rth = cand
                break

        prev_close = float(prev_rth["Close"].iloc[-1]) if not prev_rth.empty else float(d_df["Close"].iloc[-2])
        pdh = float(prev_rth["High"].max()) if not prev_rth.empty else float(d_df["High"].iloc[-2])
        pdl = float(prev_rth["Low"].min()) if not prev_rth.empty else float(d_df["Low"].iloc[-2])

        curr_price = float(i_df["Close"].iloc[-1])
        dollar_vol_m = (avg_vol_20 * curr_price) / 1e6
        chg_pct = (curr_price - prev_close) / prev_close * 100.0
        atr_pct = (atr_14 / prev_close) * 100.0
        ema5 = float(d_df["Close"].ewm(span=5, adjust=False).mean().iloc[-1])
        eq_50 = (pdh + pdl) / 2.0
        fvg_dir = _detect_recent_5m_fvg(i_df)

        is_bull_bias = curr_price >= ema5
        smc_zone = (
            "🔥 升穿 PDH (掃買方流動性)" if curr_price > pdh else
            "⚠️ 跌穿 PDL (掃賣方流動性)" if curr_price < pdl else
            "🔴 Premium 溢價區" if curr_price >= eq_50 else "🟢 Discount 折價區"
        )
        prelim.append({
            "ticker": t, "name": get_stock_display_name(t, market), "curr_price": curr_price,
            "chg_pct": chg_pct, "avg_vol_20": avg_vol_20, "dollar_vol_m": dollar_vol_m,
            "rvol": rvol, "atr_pct": atr_pct, "pdh": pdh, "pdl": pdl, "eq_50": eq_50,
            "sess_h": float(sess_bars["High"].max()) if not sess_bars.empty else np.nan,
            "sess_l": float(sess_bars["Low"].min()) if not sess_bars.empty else np.nan,
            "is_bull_bias": is_bull_bias,
            "bias": "🟢 偏多" if is_bull_bias else "🔴 偏空",
            "smc_zone": smc_zone, "fvg_dir": fvg_dir,
            "last_time": i_df.index[-1].strftime(f"%m-%d %H:%M {tz_label}"),
        })

    news_map = {}
    with ThreadPoolExecutor(max_workers=6) as ex:
        for res in ex.map(_parse_single_ticker_news, [p["ticker"] for p in prelim]):
            news_map[res["ticker"]] = res

    rows = []
    for p in prelim:
        n_info = news_map.get(p["ticker"], {"news_24h": 0, "catalysts": "一般資訊", "headlines": []})
        news_24h, catalysts, headlines = n_info["news_24h"], n_info["catalysts"], n_info.get("headlines", [])

        # (A) 流通性分 (最高 25 分)
        if market == "HK":
            liq = (7 if p["curr_price"] >= 5 else 0) + (18 if p["dollar_vol_m"] >= 1500 else 13 if p["dollar_vol_m"] >= 500 else 7 if p["dollar_vol_m"] >= 150 else 0)
        else:
            liq = (7 if p["curr_price"] >= 10 else 0) + (10 if p["avg_vol_20"] >= 15e6 else 7 if p["avg_vol_20"] >= 5e6 else 3 if p["avg_vol_20"] >= 2e6 else 0) + (8 if p["dollar_vol_m"] >= 500 else 4 if p["dollar_vol_m"] >= 150 else 0)

        # (B) 波幅與資金動能分 (最高 20 分)
        move = min(8, int(p["atr_pct"] * 2.2)) + min(6, int(abs(p["chg_pct"]) * 1.8)) + (6 if p["rvol"] >= 1.5 else 3 if p["rvol"] >= 1.15 else 0)

        # (C) 新聞催化劑與價聞共振分 (最高 25 分)
        bull_n = sum(1 for h in headlines if h["sent"] == "bull")
        bear_n = sum(1 for h in headlines if h["sent"] == "bear")
        news_sent = "bull" if bull_n > bear_n else ("bear" if bear_n > bull_n else "neu")
        news_sc = min(12, news_24h * 3) + (8 if catalysts != "一般資訊" else 0)
        resonance_note = ""
        if (news_sent == "bull" and p["chg_pct"] > 0.3) or (news_sent == "bear" and p["chg_pct"] < -0.3):
            news_sc += 5
            resonance_note = "價聞共振"
        elif (news_sent == "bull" and p["chg_pct"] < -1.0) or (news_sent == "bear" and p["chg_pct"] > 1.0):
            news_sc = max(0, news_sc - 3)
            resonance_note = "留意價聞背馳"

        # (D) SMC 結構與入場位置分 (最高 30 分)
        smc_sc = 0
        reasons = []
        if p["curr_price"] > p["pdh"] or p["curr_price"] < p["pdl"]:
            smc_sc += 14
            reasons.append("已突破/掃穿昨日高低點(PDH/PDL)")
        elif (p["is_bull_bias"] and p["curr_price"] < p["eq_50"]) or ((not p["is_bull_bias"]) and p["curr_price"] >= p["eq_50"]):
            smc_sc += 14
            reasons.append("順勢回調入靚價區(折/溢價對齊)")
        else:
            smc_sc += 5

        if p["fvg_dir"] is not None:
            if (p["fvg_dir"] == "bull" and p["is_bull_bias"]) or (p["fvg_dir"] == "bear" and not p["is_bull_bias"]):
                smc_sc += 10
                reasons.append("5M見順勢FVG動能")
            else:
                smc_sc += 5
                reasons.append("5M見FVG異動")

        if abs(p["chg_pct"]) >= 1.2 or p["rvol"] >= 1.3:
            smc_sc += 6
            reasons.append(f"資金活躍(RVOL {p['rvol']:.1f}x)")

        if catalysts != "一般資訊" and news_24h >= 1:
            reasons.append(f"有{catalysts}催化")
        if resonance_note:
            reasons.append(resonance_note)
        if not reasons:
            reasons.append("高流通大盤/龍頭，適合跟結構做單")

        rec_score = min(100, liq + move + news_sc + smc_sc)
        heat_score = min(100, int((liq + move + news_sc) * 100 / 70))
        rec_grade = "🔥 強烈推薦" if rec_score >= 72 else ("✅ 值得關注" if rec_score >= 55 else "👀 觀察名單")

        rows.append({
            "代碼": p["ticker"], "名稱": p["name"],
            "SMC 推薦分": rec_score, "推薦等級": rec_grade,
            "推薦理由": " ＋ ".join(reasons[:3]),
            "熱度分": heat_score,
            "現價": round(p["curr_price"], 2), "漲跌%": round(p["chg_pct"], 2),
            "24H新聞": news_24h, "催化劑標籤": catalysts,
            "RVOL": round(p["rvol"], 2), "日均量(M)": round(p["avg_vol_20"] / 1e6, 1),
            "日均額(M)": round(p["dollar_vol_m"], 0), "ATR%": round(p["atr_pct"], 2),
            "趨勢偏向": p["bias"], "SMC 位置": p["smc_zone"],
            "PDH": round(p["pdh"], 2), "PDL": round(p["pdl"], 2),
            "SESS_H": round(p["sess_h"], 2) if not np.isnan(p["sess_h"]) else np.nan,
            "SESS_L": round(p["sess_l"], 2) if not np.isnan(p["sess_l"]) else np.nan,
            "最後更新": p["last_time"],
        })

    df_out = pd.DataFrame(rows)
    if not df_out.empty:
        df_out = df_out.sort_values(by=["SMC 推薦分", "熱度分", "日均額(M)"], ascending=[False, False, False]).reset_index(drop=True)
    return df_out, news_map


# ==========================================
# 4. 四週期 (1H / 15M / 5M / 1M) 支援 RTH/ETH 嘅分析與畫圖引擎
# ==========================================
@st.cache_data(ttl=120, show_spinner=False)
def fetch_mtf_bundle(ticker, market="US", use_eth=False):
    specs = {"1h": "1mo", "15m": "5d", "5m": "5d", "1m": "2d"}
    prepost_flag = (market == "US" and use_eth)

    def _one(item):
        tf, prd = item
        try:
            raw = yf.download(tickers=ticker, period=prd, interval=tf, prepost=prepost_flag, auto_adjust=False, progress=False)
            df = _to_market_tz(_extract_ticker_df(raw, ticker), market)
            if market == "US" and not use_eth and not df.empty:
                df = df.between_time("09:30", "15:59")
            return tf, df
        except Exception:
            return tf, pd.DataFrame()

    with ThreadPoolExecutor(max_workers=4) as ex:
        return dict(ex.map(_one, specs.items()))


def analyze_single_tf_cantonese(df, tf_key, ccy="$"):
    role_map = {
        "1h": ("1H 大級別 (HTF)", "定今日大方向與主力埋伏區"),
        "15m": ("15M 中級別 (MTF)", "觀察掃流動性 (Sweep) 與日內結構"),
        "5m": ("5M 微觀確認", "捕捉動能爆發與 CHoCH 轉勢確認"),
        "1m": ("1M 精準執行 (LTF)", "搵最新 FVG/OB 掛單入場位與止損參考"),
    }
    tf_title, tf_role = role_map[tf_key]
    if df is None or len(df) < 12:
        return {"tf": tf_key, "title": tf_title, "role": tf_role, "bias_code": "neu", "bias_badge": "⚪ 數據不足", "summary": f"暫未抓到足夠 {tf_key.upper()} K 線數據，建議轉睇其他週期。", "details": [], "bull_zone": None, "bear_zone": None}

    sub = df.tail(60).copy()
    opens, highs, lows, closes = sub["Open"].values, sub["High"].values, sub["Low"].values, sub["Close"].values
    n, curr = len(sub), float(closes[-1])
    w = 2 if n >= 20 else 1

    swing_h = [(i, float(highs[i])) for i in range(w, n - w) if highs[i] == np.max(highs[i - w : i + w + 1])]
    swing_l = [(i, float(lows[i])) for i in range(w, n - w) if lows[i] == np.min(lows[i - w : i + w + 1])]
    last_sh = swing_h[-1][1] if swing_h else float(np.max(highs[:-1]))
    prev_sh = swing_h[-2][1] if len(swing_h) >= 2 else last_sh
    last_sl = swing_l[-1][1] if swing_l else float(np.min(lows[:-1]))
    prev_sl = swing_l[-2][1] if len(swing_l) >= 2 else last_sl

    ema9 = float(sub["Close"].ewm(span=9, adjust=False).mean().iloc[-1])
    ema21 = float(sub["Close"].ewm(span=21, adjust=False).mean().iloc[-1])

    score, struct_parts, sweep_note = 0, [], ""
    if len(swing_h) >= 2 and len(swing_l) >= 2:
        if last_sh > prev_sh and last_sl > prev_sl:
            score += 2
            struct_parts.append(f"走緊標準上升結構（HH {ccy}{last_sh:.2f} / HL {ccy}{last_sl:.2f}）")
        elif last_sh < prev_sh and last_sl < prev_sl:
            score -= 2
            struct_parts.append(f"走緊標準下跌結構（LH {ccy}{last_sh:.2f} / LL {ccy}{last_sl:.2f}）")
        else:
            struct_parts.append(f"結構處於區間震盪（高點 {ccy}{last_sh:.2f} / 低點 {ccy}{last_sl:.2f}）")

    if np.any(closes[-4:] > last_sh):
        score += 2
        struct_parts.append(f"剛以<b>實體突破前高 {ccy}{last_sh:.2f}（向上 BOS / CHoCH）</b>，買盤動能強")
    elif np.any(highs[-4:] > last_sh) and curr <= last_sh:
        score -= 1
        sweep_note = f"⚡ 上影線剛拮穿前高 {ccy}{last_sh:.2f} 後收回（疑似<b>掃買方流動性 BSL Sweep</b>，提防誘多回吐）"
    elif np.any(closes[-4:] < last_sl):
        score -= 2
        struct_parts.append(f"剛以<b>實體跌穿前低 {ccy}{last_sl:.2f}（向下 BOS / CHoCH）</b>，沽壓主導")
    elif np.any(lows[-4:] < last_sl) and curr >= last_sl:
        score += 1
        sweep_note = f"⚡ 下影線剛插穿前低 {ccy}{last_sl:.2f} 後迅速收回（疑似<b>掃賣方流動性 SSL Sweep</b>，大戶吸籌反彈訊號）"

    score += 1 if curr > ema9 > ema21 else (-1 if curr < ema9 < ema21 else 0)
    range_h, range_l = float(np.max(highs[-35:])), float(np.min(lows[-35:]))
    pos_pct = (curr - range_l) / max(range_h - range_l, 1e-6) * 100.0
    eq_50 = (range_h + range_l) / 2.0
    zone_txt = (
        f"<b>Discount 折價區（{pos_pct:.0f}%，低於均衡點 {ccy}{eq_50:.2f}）</b>，做多性價比高" if pos_pct <= 45 else
        f"<b>Premium 溢價區（{pos_pct:.0f}%，高於均衡點 {ccy}{eq_50:.2f}）</b>，做多太貴唔好高追" if pos_pct >= 55 else
        f"<b>50% 均衡區（{pos_pct:.0f}%，接近 {ccy}{eq_50:.2f}）</b>，方向博弈中"
    )

    bull_fvg, bear_fvg = None, None
    for i in range(n - 2, 0, -1):
        min_gap = closes[i] * 0.0008
        if bull_fvg is None and lows[i + 1] > highs[i - 1] + min_gap and np.min(lows[i + 1 :]) > highs[i - 1]:
            bull_fvg = (float(highs[i - 1]), float(lows[i + 1]))
        if bear_fvg is None and highs[i + 1] < lows[i - 1] - min_gap and np.max(highs[i + 1 :]) < lows[i - 1]:
            bear_fvg = (float(highs[i + 1]), float(lows[i - 1]))
        if bull_fvg and bear_fvg:
            break

    bull_ob, bear_ob, avg_body = None, None, float(np.mean(np.abs(closes - opens)))
    for i in range(n - 2, 1, -1):
        if abs(closes[i] - opens[i]) >= avg_body * 1.4:
            if bull_ob is None and closes[i] > opens[i]:
                for j in range(i - 1, max(-1, i - 4), -1):
                    if closes[j] < opens[j] and curr >= lows[j]:
                        bull_ob = (float(lows[j]), float(highs[j]))
                        break
            if bear_ob is None and closes[i] < opens[i]:
                for j in range(i - 1, max(-1, i - 4), -1):
                    if closes[j] > opens[j] and curr <= highs[j]:
                        bear_ob = (float(lows[j]), float(highs[j]))
                        break
        if bull_ob and bear_ob:
            break

    bias_code, bias_badge = ("bull", "🟢 睇升 (偏多)") if score >= 2 else (("bear", "🔴 睇跌 (偏空)") if score <= -2 else ("neu", "🟡 震盪 / 等確認"))
    details = ["• **結構走勢**：" + "；".join(struct_parts) + "。"]
    if sweep_note:
        details.append(f"• **流動性異動**：{sweep_note}。")
    details.append(f"• **折價 / 溢價位置**：現價 {ccy}{curr:.2f} 處於{zone_txt}。")

    if bias_code == "bull":
        parts = ([f"Bullish FVG `{ccy}{bull_fvg[0]:.2f}–{ccy}{bull_fvg[1]:.2f}`"] if bull_fvg else []) + ([f"Bullish OB `{ccy}{bull_ob[0]:.2f}–{ccy}{bull_ob[1]:.2f}`"] if bull_ob else [])
        details.append("• **多頭接貨區**：留意回踩 " + " ／ ".join(parts) + f"，防守低點 `{ccy}{last_sl:.2f}`。" if parts else f"• **多頭防守位**：短線防守低點 `{ccy}{last_sl:.2f}`，上方目標睇 `{ccy}{last_sh:.2f}`。")
    elif bias_code == "bear":
        parts = ([f"Bearish FVG `{ccy}{bear_fvg[0]:.2f}–{ccy}{bear_fvg[1]:.2f}`"] if bear_fvg else []) + ([f"Bearish OB `{ccy}{bear_ob[0]:.2f}–{ccy}{bear_ob[1]:.2f}`"] if bear_ob else [])
        details.append("• **空頭壓制區**：留意反彈入 " + " ／ ".join(parts) + f" 受阻做空，防守高點 `{ccy}{last_sh:.2f}`。" if parts else f"• **空頭防守位**：反彈唔穿 `{ccy}{last_sh:.2f}` 維持偏空，下方流動性睇 `{ccy}{last_sl:.2f}`。")
    else:
        zs = ([f"下方撐位 FVG `{ccy}{bull_fvg[0]:.2f}–{ccy}{bull_fvg[1]:.2f}`"] if bull_fvg else []) + ([f"上方阻力 FVG `{ccy}{bear_fvg[0]:.2f}–{ccy}{bear_fvg[1]:.2f}`"] if bear_fvg else [])
        details.append(f"• **操作提示**：區間未出單邊，忍手等實體升穿 `{ccy}{last_sh:.2f}` 或跌穿 `{ccy}{last_sl:.2f}` 先跟進" + ("；" + "，".join(zs) if zs else "") + "。")

    return {"tf": tf_key, "title": tf_title, "role": tf_role, "bias_code": bias_code, "bias_badge": bias_badge, "details": details, "bull_zone": bull_fvg or bull_ob, "bear_zone": bear_fvg or bear_ob, "last_sh": last_sh, "last_sl": last_sl}


def analyze_news_impact_cantonese(news_info, ticker, chg_pct):
    headlines = (news_info or {}).get("headlines", [])
    news_24h = (news_info or {}).get("news_24h", 0)
    catalysts = (news_info or {}).get("catalysts", "一般資訊")
    if not headlines:
        return {
            "sent_code": "neu", "sent_badge": "⚪ 暫無重大消息",
            "what_happened_brief": f"過去 24 小時 Yahoo Finance 未錄得 {ticker} 嘅重大突發事件或業績新聞。",
            "impact_text": "今日主要跟隨大盤資金流與純技術面流動性運行。冇重磅消息下**切忌高追突破**，集中做掃完 PDH/PDL 或區間高低點後嘅反轉單更穩陣。",
        }

    bull_cnt = sum(1 for h in headlines if h["sent"] == "bull")
    bear_cnt = sum(1 for h in headlines if h["sent"] == "bear")
    fresh_cnt = sum(1 for h in headlines if h["fresh"])
    lead = headlines[0]
    sent_code, sent_badge = (
        ("bull", f"🟢 消息偏利好（利好 {bull_cnt} / 利淡 {bear_cnt}）") if bull_cnt > bear_cnt else
        ("bear", f"🔴 消息偏利淡（利淡 {bear_cnt} / 利好 {bull_cnt}）") if bear_cnt > bull_cnt else
        ("neu", f"🟡 多空交織 / 中性（24H 共 {news_24h} 則）")
    )
    lines = [f"過去 24 小時共有 **{fresh_cnt} 則**新消息，主要催化劑為 **{catalysts}**。", f"• **主事件即時影響**：{lead['impact_yue']}"]
    if sent_code == "bull" and chg_pct < -1.0:
        lines.append("• **⚠️ 價聞背馳警號**：新聞偏利好但股價反跌（疑似好消息出貨），唔好盲目撈底，等 15M/5M 出實體 CHoCH！")
    elif sent_code == "bear" and chg_pct > 1.0:
        lines.append("• **⚡ 利淡不跌警號**：新聞偏利淡但股價照升（疑似大戶借壞消息吸貨/夾空頭），做空要極度小心。")
    elif sent_code == "bull" and chg_pct >= 0:
        lines.append("• **✅ 價聞共振**：利好催化劑配合股價偏強，順勢等回調入折價區 FVG / OB 做多勝率最高。")
    elif sent_code == "bear" and chg_pct <= 0:
        lines.append("• **✅ 價聞共振**：利淡消息配合沽壓，切忌接飛刀，耐心等反彈入溢價區 Bearish OB 順勢做空或觀望。")

    return {"sent_code": sent_code, "sent_badge": sent_badge, "what_happened_brief": f"最新焦點（{lead['age']} · {lead['publisher']}）：{lead['what_yue']}", "impact_text": "<br>".join(lines)}


def synthesize_mtf_verdict(tf_reports, news_report, ccy="$"):
    total = sum(w if tf_reports[k]["bias_code"] == "bull" else (-w if tf_reports[k]["bias_code"] == "bear" else 0) for k, w in [("1h", 4), ("15m", 3), ("5m", 2), ("1m", 1)])
    total += 1 if news_report["sent_code"] == "bull" else (-1 if news_report["sent_code"] == "bear" else 0)
    r1h, r15m = tf_reports["1h"], tf_reports["15m"]

    if total >= 6:
        z = r15m.get("bull_zone") or r1h.get("bull_zone")
        z_txt = f"{ccy}{z[0]:.2f}–{ccy}{z[1]:.2f}" if z else "15M 回調折價區"
        return "🟢 強烈睇升（多週期共振偏多）", "tv-badge-bull", f"大細週期一致偏多，**只搵回調做多，唔好逆勢摸頂**。重點等回踩 `{z_txt}`，喺 1M/5M 見掃低點＋陽燭實體 CHoCH 掛 Limit 單上車。"
    if total >= 2:
        return "🟢 溫和睇升（偏多但有短線回調）", "tv-badge-bull", "大方向偏多但小週期震盪回調中。**千祈唔好市價高追**，耐心等 15M/5M 跌落折價區掃完止損再轉強先跟車。"
    if total <= -6:
        z = r15m.get("bear_zone") or r1h.get("bear_zone")
        z_txt = f"{ccy}{z[0]:.2f}–{ccy}{z[1]:.2f}" if z else "15M 反彈溢價區"
        return "🔴 強烈睇跌（多週期共振偏空）", "tv-badge-bear", f"大細週期全面轉弱，**千祈唔好接飛刀撈底**。做空等反彈入 `{z_txt}` 並在 1M/5M 出陰燭實體 CHoCH 順勢沽；只做多建議忍手。"
    if total <= -2:
        return "🔴 溫和睇跌（偏空震盪）", "tv-badge-bear", "整體受壓但短線有反彈抽水，提防假反彈誘多。等反彈去上方溢價區 Bearish OB / FVG 睇有冇上影線拒升。"
    return "🟡 多空分歧 / 區間震盪（忍手等突破）", "tv-badge-warn", f"大細週期方向唔一致，最易左右捱巴掌！等 15M 掃穿區間高低點（`{ccy}{r15m.get('last_sh', 0):.2f}` / `{ccy}{r15m.get('last_sl', 0):.2f}`）並出明確 CHoCH 先出手。"


def build_live_smc_fig(
    df, ticker, interval, market="US", show_fvg=True, unlock_zoom=False,
    bars_to_show=60, height=580, dragmode_opt="pan", focus_candles=False,
    use_eth=False, extra_levels=None
):
    if df is None or df.empty:
        return go.Figure()
    extra_levels = extra_levels or {}
    dates = sorted(set(df.index.date))
    today_bars = df[df.index.date == dates[-1]]
    sess_lbl_h, sess_lbl_l = ("ORH", "ORL") if market == "HK" else ("PMH", "PML")

    prev_rth = pd.DataFrame()
    for dt in reversed(dates[:-1]):
        cand = df[df.index.date == dt] if market == "HK" else df[df.index.date == dt].between_time("09:30", "15:59")
        if not cand.empty:
            prev_rth = cand
            break

    plot_df = df.tail(int(bars_to_show)).copy()
    x_labels = [ts.strftime("%m-%d %H:%M") for ts in plot_df.index]
    fig = go.Figure(data=[go.Candlestick(
        x=x_labels, open=plot_df["Open"], high=plot_df["High"], low=plot_df["Low"], close=plot_df["Close"],
        increasing=dict(line=dict(color=BULL, width=1.4), fillcolor=BULL),
        decreasing=dict(line=dict(color=BEAR, width=1.4), fillcolor=BEAR), name=ticker,
    )])

    n, x_end, x_mid = len(plot_df), x_labels[-1], x_labels[max(0, len(plot_df) - max(6, len(plot_df) // 4))]

    pdh = float(prev_rth["High"].max()) if not prev_rth.empty else extra_levels.get("pdh")
    pdl = float(prev_rth["Low"].min()) if not prev_rth.empty else extra_levels.get("pdl")
    if pdh is not None and pdl is not None and not np.isnan(pdh) and not np.isnan(pdl):
        eq50 = (pdh + pdl) / 2.0
        fig.add_hline(y=pdh, line=dict(color=BEAR, width=1.4, dash="dash"))
        fig.add_annotation(x=x_end, y=pdh, text=f"PDH {pdh:.2f}", showarrow=False, xanchor="right", yshift=9, font=dict(color=BEAR, size=10))
        fig.add_hline(y=pdl, line=dict(color=BULL, width=1.4, dash="dash"))
        fig.add_annotation(x=x_end, y=pdl, text=f"PDL {pdl:.2f}", showarrow=False, xanchor="right", yshift=-9, font=dict(color=BULL, size=10))
        fig.add_hline(y=eq50, line=dict(color="#94A3B8", width=1.0, dash="dot"))
        fig.add_annotation(x=x_labels[0], y=eq50, text=f"50% {eq50:.2f}", showarrow=False, xanchor="left", yshift=8, font=dict(color="#CBD5E1", size=9))

    sess_bars = today_bars.between_time("09:30", "10:00") if market == "HK" else today_bars.between_time("04:00", "09:29")
    sh = float(sess_bars["High"].max()) if not sess_bars.empty else extra_levels.get("sess_h")
    sl = float(sess_bars["Low"].min()) if not sess_bars.empty else extra_levels.get("sess_l")
    if sh is not None and sl is not None and not pd.isna(sh) and not pd.isna(sl):
        fig.add_hline(y=float(sh), line=dict(color="#A855F7", width=1.3, dash="dot"))
        fig.add_annotation(x=x_mid, y=float(sh), text=f"{sess_lbl_h} {float(sh):.2f}", showarrow=False, yshift=9, font=dict(color="#D8B4FE", size=10))
        fig.add_hline(y=float(sl), line=dict(color="#A855F7", width=1.3, dash="dot"))
        fig.add_annotation(x=x_mid, y=float(sl), text=f"{sess_lbl_l} {float(sl):.2f}", showarrow=False, yshift=-9, font=dict(color="#D8B4FE", size=10))

    if show_fvg and n >= 5:
        highs, lows, closes = plot_df["High"].values, plot_df["Low"].values, plot_df["Close"].values
        fvgs = []
        for i in range(1, n - 1):
            min_gap = closes[i] * 0.0010
            if lows[i + 1] > highs[i - 1] + min_gap:
                fvgs.append(("bull", i, float(highs[i - 1]), float(lows[i + 1])))
            elif highs[i + 1] < lows[i - 1] - min_gap:
                fvgs.append(("bear", i, float(highs[i + 1]), float(lows[i - 1])))
        for kind, idx_i, y0, y1 in fvgs[-3:]:
            line_c = BULL if kind == "bull" else BEAR
            fig.add_shape(type="rect", x0=x_labels[idx_i], y0=y0, x1=x_end, y1=y1, fillcolor=GREEN_FILL if kind == "bull" else RED_FILL, line=dict(color=line_c, width=1, dash="dot"))
            fig.add_annotation(x=x_labels[idx_i], y=(y0 + y1) / 2.0, text="Bull FVG" if kind == "bull" else "Bear FVG", showarrow=False, xanchor="left", font=dict(color=line_c, size=9))

    yaxis_cfg = dict(side="right", gridcolor=GRID, tickfont=dict(color="#94A3B8", size=10), fixedrange=not unlock_zoom, showspikes=True, spikemode="across", spikecolor="#64748B", spikethickness=1)
    if focus_candles:
        vis_lo, vis_hi = float(plot_df["Low"].min()), float(plot_df["High"].max())
        pad = max((vis_hi - vis_lo) * 0.12, vis_hi * 0.002)
        yaxis_cfg["range"] = [vis_lo - pad, vis_hi + pad]

    sess_mode_txt = "ETH 含盤前盤後" if (market == "US" and use_eth) else "RTH 正股"
    fig.update_layout(
        title=dict(text=f"{ticker} {get_stock_display_name(ticker, market)} ({interval} · {sess_mode_txt})".strip(), font=dict(size=14, color="#E2E8F0"), x=0.02, y=0.96),
        paper_bgcolor=BG, plot_bgcolor=BG, height=height, margin=dict(l=6, r=52, t=38, b=32),
        xaxis=dict(type="category", nticks=7, rangeslider=dict(visible=False), gridcolor=GRID, tickfont=dict(color="#94A3B8", size=10), fixedrange=not unlock_zoom, showspikes=True, spikemode="across", spikecolor="#64748B", spikethickness=1),
        yaxis=yaxis_cfg, showlegend=False, dragmode=dragmode_opt if unlock_zoom else False, hovermode="x unified",
    )
    return fig


# ==========================================
# 5. 主介面：頂部切換列 + 六大分頁
# ==========================================
st.markdown("### 📱 SMC 港美股實戰 App")
top_c1, top_c2 = st.columns([2, 1])
mkt_choice = top_c1.radio("市場：", ["🇭🇰 港股 HK", "🇺🇸 美股 US"], horizontal=True, label_visibility="collapsed")
market = "HK" if "港股" in mkt_choice else "US"
ccy = "HK$" if market == "HK" else "$"
unlock_zoom = top_c2.toggle("🔓 Plotly 雙指縮放", value=False)

tab0, tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🏆 最推薦熱股+分析", "📘 核心圖解", "🎬 MTF步進", "⚡ TSLA復盤", "🧮 風控計數", "🎯 測驗",
])

# --- TAB 0: 港美股最推薦排名 + 大尺寸 TradingView/Plotly + RTH/ETH + 廣東話分析 ---
with tab0:
    st.caption(f"{'🇭🇰 港股：自動按 SMC 推薦度由高至低排頭（流通性 + 掃盤/折溢價 + FVG + 新聞共振）' if market == 'HK' else '🇺🇸 美股：自動按 SMC 推薦度由高至低排頭（支援 TradingView 原生大圖 ＋ RTH/ETH）'}")
    try:
        secret_gemini_key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        secret_gemini_key = ""

    with st.expander("⚙️ 篩選條件、股票池 & AI 新聞翻譯設定（選填）", expanded=False):
        scan_mode = st.radio("掃描來源：", ["🚀 自動搵全市場熱股 + 核心池", "📝 只掃自訂觀察清單"], key=f"mode_{market}")
        if "自動" in scan_mode:
            extra_input = st.text_input("額外加入代碼（逗號分隔）：", value="", placeholder="例：0700, 9988" if market == "HK" else "例：TSLA, NVDA, SNDK", key=f"extra_{market}")
            tickers_list = tuple(dict.fromkeys([normalize_ticker(t, market) for t in extra_input.replace("，", ",").split(",") if t.strip()] + list(discover_hot_tickers(market))))
        else:
            custom_str = st.text_input("自訂清單：", value=", ".join((HK_CORE_POOL if market == "HK" else US_CORE_POOL)[:14]), key=f"cust_{market}")
            tickers_list = tuple(dict.fromkeys([normalize_ticker(t, market) for t in custom_str.replace("，", ",").split(",") if t.strip()]))

        fc1, fc2, fc3, fc4 = st.columns(4)
        min_price = fc1.number_input(f"最低股價 ({ccy})", 0.0, value=5.0 if market == "HK" else 10.0, step=2.0, key=f"mp_{market}")
        min_atr = fc2.number_input("最低 ATR%", 0.0, value=1.8 if market == "HK" else 2.0, step=0.5, key=f"matr_{market}")
        min_dvol = fc3.number_input("最低日均額(M)", 0.0, value=200.0 if market == "HK" else 150.0, step=50.0, key=f"mdv_{market}")
        min_news = fc4.number_input("最少 24H 新聞", 0, value=0 if market == "HK" else 1, step=1, key=f"mn_{market}")
        only_pass = st.checkbox("嚴格過濾（踢走細價妖股及冷門股）", value=True, key=f"op_{market}")
        st.divider()
        gemini_api_key = st.text_input("🤖 （可選）免費 Gemini API Key（AI 精準翻譯總結英文新聞原文）：", value=secret_gemini_key, type="password", key="gemini_api_key_input")

    bar1, bar2, bar3 = st.columns([1.4, 1.4, 1])
    sort_mode = bar1.selectbox("排序方式：", ["🏆 最推薦排頭 (SMC 綜合)", "🔥 新聞熱度排頭", "⚡ 波幅最大排頭"], index=0, label_visibility="collapsed", key=f"sm_{market}")
    view_style = bar2.radio("顯示：", ["📱 推薦卡片", "📊 完整表格"], horizontal=True, label_visibility="collapsed", key=f"vs_{market}")
    if bar3.button("🔄 即時重掃", use_container_width=True, type="primary", key=f"ref_{market}"):
        discover_hot_tickers.clear()
        run_smc_heat_screener.clear()
        fetch_mtf_bundle.clear()
        generate_gemini_news_brief.clear()

    with st.spinner(f"正在掃描 {'港股' if market == 'HK' else '美股'} 並計算 SMC 綜合推薦排名..."):
        try:
            df_scan, news_map = run_smc_heat_screener(tickers_list, market)
        except Exception as e:
            st.error(f"讀取 Yahoo Finance 失敗：{e}")
            df_scan, news_map = pd.DataFrame(), {}

    if df_scan.empty:
        st.warning("暫時讀取唔到數據，請按「🔄 即時重掃」。")
    else:
        mask = (df_scan["現價"] >= min_price) & (df_scan["日均額(M)"] >= min_dvol) & (df_scan["ATR%"] >= min_atr) & (df_scan["24H新聞"] >= min_news)
        filtered = df_scan[mask].copy() if only_pass else df_scan.copy()
        if filtered.empty and only_pass:
            st.info("嚴格篩選暫無完全達標股票，已自動列出 SMC 推薦分最高前 8 隻：")
            filtered = df_scan.head(8).copy()

        # 按選定排序方式重排，預設『最推薦排頭』
        if "新聞熱度" in sort_mode:
            filtered = filtered.sort_values(by=["熱度分", "24H新聞", "SMC 推薦分"], ascending=[False, False, False])
        elif "波幅最大" in sort_mode:
            filtered = filtered.sort_values(by=["漲跌%"], ascending=False, key=lambda s: s.abs())
        else:
            filtered = filtered.sort_values(by=["SMC 推薦分", "熱度分", "日均額(M)"], ascending=[False, False, False])
        filtered = filtered.reset_index(drop=True)

        # 加上排名標籤（🥇 #1、🥈 #2、🥉 #3...）
        medals = {0: "🥇 #1", 1: "🥈 #2", 2: "🥉 #3"}
        filtered.insert(0, "排名", [medals.get(i, f"#{i+1}") for i in range(len(filtered))])

        top1 = filtered.iloc[0]
        k1, k2, k3 = st.columns(3)
        k1.metric("🥇 今日最推薦 #1", f"{top1['代碼']} {top1['名稱']}".strip(), f"推薦 {top1['SMC 推薦分']}分 · {top1['漲跌%']:+.2f}%")
        k2.metric("達標 SMC 股", f"{int(mask.sum())} / {len(df_scan)} 隻", f"{top1['推薦等級']}")
        k3.metric("首選 SMC 位置", top1["趨勢偏向"], top1["SMC 位置"].split(" ")[-1])

        sess_tag = "ORH/ORL" if market == "HK" else "PMH/PML"
        if "卡片" in view_style:
            show_n = st.slider("顯示推薦排名卡片數量", 3, max(3, min(15, len(filtered))), min(5, len(filtered)), key=f"sn_{market}")
            for idx_row, r in filtered.head(show_n).iterrows():
                chg_cls = "stock-chg-up" if r["漲跌%"] >= 0 else "stock-chg-dn"
                bias_cls = "pill-bull" if "偏多" in r["趨勢偏向"] else "pill-bear"
                card_extra = "stock-card-top1" if idx_row == 0 else ("stock-card-top2" if idx_row == 1 else "")
                rank_cls = "rank-1" if idx_row == 0 else ("rank-2" if idx_row == 1 else ("rank-3" if idx_row == 2 else "rank-n"))
                sh_txt = f"{ccy}{r['SESS_H']}" if pd.notna(r["SESS_H"]) else "--"
                sl_txt = f"{ccy}{r['SESS_L']}" if pd.notna(r["SESS_L"]) else "--"
                dvol_txt = f"{r['日均額(M)']/100:.1f}億" if market == "HK" else f"${r['日均額(M)']:.0f}M"
                lead_h = (news_map.get(r["代碼"]) or {}).get("headlines", [])
                brief_line = _md_to_html(lead_h[0]["what_yue"]) if lead_h else "暫無重大突發新聞，純技術流動性主導。"

                st.markdown(f"""
                <div class="stock-card {card_extra}">
                    <div class="stock-card-top">
                        <div>
                            <span class="rank-badge {rank_cls}">{r['排名']}</span>
                            <span class="stock-sym">{r['代碼']}</span>{f"<span class='stock-name'>{r['名稱']}</span>" if r['名稱'] else ""}
                        </div>
                        <div class="stock-price">{ccy}{r['現價']:.2f}<br><span class="{chg_cls}">{r['漲跌%']:+.2f}%</span></div>
                    </div>
                    <div class="stock-meta">
                        <span class="pill pill-rec">🏆 推薦 {r['SMC 推薦分']}分 ({r['推薦等級']})</span>
                        <span class="pill {bias_cls}">{r['趨勢偏向']}</span>
                        <span class="pill pill-hot">🔥 熱度 {r['熱度分']}</span>
                        <span class="pill">📰 {r['24H新聞']}則 · {r['催化劑標籤']}</span>
                        <span class="pill">ATR {r['ATR%']}%</span>
                        <span class="pill">額 {dvol_txt}</span>
                        <span class="pill">{r['SMC 位置']}</span>
                    </div>
                    <div class="rec-reason-box">⭐ <b>點解推薦：</b>{r['推薦理由']}</div>
                    <div style="margin-top:6px; font-size:0.79rem; color:#CBD5E1; line-height:1.45;">💬 <b>最新事件：</b>{brief_line}</div>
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
                    "SMC 推薦分": st.column_config.ProgressColumn("🏆 推薦分", min_value=0, max_value=100, format="%d"),
                    "熱度分": st.column_config.NumberColumn("熱度", format="%d"),
                    "漲跌%": st.column_config.NumberColumn("漲跌%", format="%+.2f%%"),
                    "ATR%": st.column_config.NumberColumn("ATR%", format="%.2f%%"),
                },
            )

        st.caption(f"最後更新：{df_scan['最後更新'].iloc[0]}（Yahoo Finance 數據 · 預設由最推薦 #1 排起）")

        # ==============================================================
        # 個股大圖剖析區：預設自動打開 🥇 #1 最推薦股票！
        # ==============================================================
        st.divider()
        st.markdown("#### 🧠 個股 SMC 深度分析（預設載入 🥇 #1 最推薦股票）")

        rank_lookup = {r["代碼"]: f"{r['排名']} {r['代碼']} {r['名稱']} (推薦 {r['SMC 推薦分']}分)".replace("  ", " ") for _, r in filtered.iterrows()}
        pc1, pc2, pc3 = st.columns([2.2, 0.9, 1.2])
        selected_ticker = pc1.selectbox("揀一隻股出完整報告：", filtered["代碼"].tolist(), format_func=lambda x: rank_lookup.get(x, x), index=0, key=f"sel_{market}")
        selected_tf = pc2.selectbox("時間週期：", ["15m", "1h", "5m", "1m"], index=0, key=f"tf_{market}")
        chart_height = pc3.select_slider("圖表高度 (px)", options=[540, 680, 820], value=680, key=f"ch_{market}")

        default_engine_idx = 0 if market == "US" else 1
        eng_c1, eng_c2 = st.columns([1.8, 1.2])
        chart_engine = eng_c1.radio(
            "圖表引擎：",
            ["📺 TradingView 官方大圖", "📐 Plotly SMC 自動畫線圖"],
            index=default_engine_idx,
            horizontal=True,
            key=f"eng_{market}",
        )

        use_eth = False
        if market == "US":
            sess_choice = eng_c2.radio(
                "美股時段 (Plotly/4週期分析)：",
                ["🕒 正股 RTH", "🌙 含盤前盤後 ETH"],
                index=0,
                horizontal=True,
                key="us_rth_eth_toggle",
            )
            use_eth = "ETH" in sess_choice

        sel_row = filtered[filtered["代碼"] == selected_ticker].iloc[0]
        extra_lvls = {"pdh": float(sel_row["PDH"]), "pdl": float(sel_row["PDL"]), "sess_h": sel_row["SESS_H"], "sess_l": sel_row["SESS_L"]}

        with st.spinner(f"正在並行分析 {selected_ticker} 嘅 1H / 15M / 5M / 1M 結構與新聞事件..."):
            mtf_dfs = fetch_mtf_bundle(selected_ticker, market, use_eth=use_eth)

        if "TradingView" in chart_engine:
            tv_opt1, tv_opt2 = st.columns(2)
            tv_tools = tv_opt1.checkbox("顯示左側畫線工具列 (OB框/水平線/Fib)", value=True, key=f"tvt_{market}")
            tv_light = tv_opt2.checkbox("白底 TradingView 模式（似你截圖風格）", value=False, key=f"tvl_{market}")
            if market == "HK":
                st.caption("💡 提示：如港股受免費授權限制未能顯示，轉去「📐 Plotly SMC 自動畫線圖」即可。")
            render_tradingview_widget(selected_ticker, selected_tf, market, height=chart_height, show_side_toolbar=tv_tools, theme_light=tv_light)
            if st.button("📺 超大螢幕彈窗睇 TradingView（760px 滿屏）", key=f"tv_zoom_btn_{market}", use_container_width=True, type="primary"):
                open_tv_zoom_dialog(selected_ticker, market, selected_tf, tv_light)
        else:
            zm1, zm2, zm3 = st.columns([1.8, 1, 1])
            zoom_preset = zm1.radio("倍率：", ["🔍 特寫 (25支)", "📏 標準 (55支)", "🌐 全景 (110支)"], index=1, horizontal=True, label_visibility="collapsed", key=f"zp_{market}")
            bars_num = 25 if "25" in zoom_preset else (110 if "110" in zoom_preset else 55)
            focus_y = zm2.checkbox("緊貼 K 線高低", value=("25" in zoom_preset), key=f"fy_{market}")
            show_auto_fvg = zm3.checkbox("自動標 FVG", value=True, key=f"fvg_{market}")

            active_df = mtf_dfs.get(selected_tf, pd.DataFrame())
            if not active_df.empty:
                render_chart(
                    build_live_smc_fig(
                        active_df, selected_ticker, selected_tf, market,
                        show_fvg=show_auto_fvg, unlock_zoom=unlock_zoom,
                        bars_to_show=bars_num, height=chart_height, focus_candles=focus_y,
                        use_eth=use_eth, extra_levels=extra_lvls,
                    ),
                    unlock_zoom, show_zoom_btn=False,
                )
                if st.button("🔍 全螢幕放大 Plotly SMC 圖（拉桿特寫 / 框選放大）", key=f"live_zoom_btn_{market}", use_container_width=True, type="primary"):
                    open_live_zoom_dialog(selected_ticker, market, selected_tf, show_auto_fvg, use_eth, extra_lvls)
            else:
                st.warning(f"暫時未有 {selected_ticker} 嘅 {selected_tf} 圖表數據（可切換去 15m 或 1h）。")

        # 4 週期廣東話分析 + 新聞事件拆解
        tf_reports = {k: analyze_single_tf_cantonese(mtf_dfs.get(k), k, ccy) for k in ("1h", "15m", "5m", "1m")}
        news_report = analyze_news_impact_cantonese(news_map.get(selected_ticker), selected_ticker, float(sel_row["漲跌%"]))
        verdict_txt, verdict_cls, plan_txt = synthesize_mtf_verdict(tf_reports, news_report, ccy)

        def _pill(tf_k):
            bc = tf_reports[tf_k]["bias_code"]
            return f"<span class='pill {'pill-bull' if bc == 'bull' else 'pill-bear' if bc == 'bear' else 'pill-neu'}'>{tf_k.upper()} {'升' if bc == 'bull' else '跌' if bc == 'bear' else '震'}</span>"

        st.markdown(f"""
        <div class="tv-card">
            <div style="margin-bottom:8px;">
                <span class="pill pill-rec">{sel_row['排名']} · SMC 推薦 {sel_row['SMC 推薦分']}分</span>
                <span class="{verdict_cls}" style="margin-left:6px;">{verdict_txt}</span>
            </div>
            <div class="stock-meta" style="margin-bottom:10px;">{_pill('1h')} {_pill('15m')} {_pill('5m')} {_pill('1m')} <span class="pill pill-hot">{news_report['sent_badge']}</span></div>
            <div style="margin-bottom:6px;">⭐ <b>入選原因：</b>{sel_row['推薦理由']}</div>
            <b>🎯 今日實戰劇本建議：</b><br>{_md_to_html(plan_txt)}
        </div>
        """, unsafe_allow_html=True)

        st.markdown("##### 📰 新聞 / 催化劑拆解：發生咩事 ＆ 對股價影響")
        st.markdown(f"""
        <div class="tv-card">
            <div style="margin-bottom:6px;"><b>新聞情緒：</b>{news_report['sent_badge']}</div>
            <div style="margin-bottom:8px;"><b>📌 發生咩事（焦點簡介）：</b><br>{_md_to_html(news_report['what_happened_brief'])}</div>
            <div><b>💥 對股票影響與 SMC 提示：</b><br>{_md_to_html(news_report['impact_text'])}</div>
        </div>
        """, unsafe_allow_html=True)

        t_news = (news_map.get(selected_ticker) or {}).get("headlines", [])
        if t_news and gemini_api_key.strip():
            if st.button(f"🤖 用 Gemini AI 精準翻譯總結 {selected_ticker} 所有新聞原文", key=f"ai_news_{market}_{selected_ticker}", use_container_width=True):
                with st.spinner("Gemini 正在閱讀英文新聞原文並寫出廣東話總結..."):
                    ai_txt = generate_gemini_news_brief(selected_ticker, get_stock_display_name(selected_ticker, market), float(sel_row["漲跌%"]), tuple((x["title"], x["summary"], x["age"]) for x in t_news), gemini_api_key.strip())
                if ai_txt:
                    st.info(ai_txt)

        if t_news:
            disp_n = f"{selected_ticker} {get_stock_display_name(selected_ticker, market)}".strip()
            st.markdown(f"**🗞️ {disp_n} 逐則新聞催化劑拆解（最新 {min(4, len(t_news))} 則）**")
            for item in t_news[:4]:
                nc_cls = "news-bull" if item["sent"] == "bull" else ("news-bear" if item["sent"] == "bear" else "news-neu")
                sent_pill = "<span class='pill pill-bull'>利好</span>" if item["sent"] == "bull" else ("<span class='pill pill-bear'>利淡</span>" if item["sent"] == "bear" else "<span class='pill pill-neu'>中性</span>")
                title_html = f"<a class='news-title-link' href='{item['link']}' target='_blank'>{item['title']} ↗</a>" if item["link"] else f"<b>{item['title']}</b>"
                sum_snippet = f"<div style='font-size:0.76rem; color:#94A3B8; margin:4px 0 6px 0;'>原文摘要：{item['summary'][:160]}...</div>" if item["summary"] else ""
                st.markdown(f"""
                <div class="news-item-card {nc_cls}">
                    <div style="margin-bottom:4px;">{title_html}</div>
                    <div class="stock-meta" style="margin:0 0 6px 0;">{sent_pill} {'<span class="pill pill-hot">🔥24H</span>' if item['fresh'] else ''} {''.join([f"<span class='pill'>{tg}</span>" for tg in item['tags'][:2]])} <span class="pill">{item['publisher']} · {item['age']}</span></div>
                    {sum_snippet}
                    <div><b>📌 發生咩事：</b>{_md_to_html(item['what_yue'])}</div>
                    <div style="margin-top:3px;"><b>📊 對股價影響：</b>{_md_to_html(item['impact_yue'])}</div>
                </div>
                """, unsafe_allow_html=True)

        st.markdown("##### 📈 四大時間週期 SMC 技術分析（由大到小）")
        tf_col1, tf_col2 = st.columns(2)
        for idx_tf, tf_k in enumerate(("1h", "15m", "5m", "1m")):
            rep = tf_reports[tf_k]
            card_cls = "tf-card-bull" if rep["bias_code"] == "bull" else ("tf-card-bear" if rep["bias_code"] == "bear" else "tf-card-neu")
            body_html = _md_to_html("<br>".join(rep["details"]) if rep["details"] else rep.get("summary", ""))
            target_col = tf_col1 if idx_tf % 2 == 0 else tf_col2
            target_col.markdown(f"""
            <div class="tf-card {card_cls}">
                <div class="tf-header"><span>{rep['title']}</span><span>{rep['bias_badge']}</span></div>
                <div style="font-size:0.77rem; color:#94A3B8; margin-bottom:6px;">定位：{rep['role']}</div>
                <div>{body_html}</div>
            </div>
            """, unsafe_allow_html=True)

        if st.button(f"🧮 將 {selected_ticker} 現價 ({ccy}{sel_row['現價']}) 帶入風控計算機", use_container_width=True):
            st.session_state.calc_market = market
            st.session_state.calc_entry = float(sel_row["現價"])
            st.session_state.calc_sl = round(float(sel_row["現價"]) * 0.985, 2)
            st.session_state.calc_tp = round(float(sel_row["PDH"]) if float(sel_row["PDH"]) > float(sel_row["現價"]) else float(sel_row["現價"]) * 1.035, 2)
            if market == "HK":
                st.session_state.calc_lot = HK_NAME_MAP.get(selected_ticker, ("", 100))[1]
            st.toast(f"已將 {selected_ticker} 價位帶入「🧮 風控計數」分頁！", icon="✅")

# --- TAB 1: 核心概念互動圖 ---
with tab1:
    concept = st.radio("選擇單元：", ["BOS / CHoCH", "真假 OB", "50% 折價區"], horizontal=True)
    if concept == "BOS / CHoCH":
        ca, cb, cc = st.columns(3)
        show_hl, show_bos, show_choch = ca.checkbox("HH/HL", True), cb.checkbox("BOS", True), cc.checkbox("CHoCH", True)
        ms_c = [(1,100.0,102.0,99.5,101.6),(2,101.6,104.2,101.2,103.8),(3,103.8,104.0,101.8,102.1),(4,102.1,102.6,101.0,101.4),(5,101.4,104.8,101.3,104.5),(6,104.5,107.2,104.2,106.8),(7,106.8,107.0,104.9,105.2),(8,105.2,105.5,103.8,104.3),(9,104.3,107.9,104.1,107.5),(10,107.5,110.2,107.2,109.6),(11,109.6,109.8,107.0,107.4),(12,107.4,107.8,105.6,106.1),(13,106.1,108.5,106.0,108.1),(14,108.1,108.3,104.8,105.0),(15,105.0,105.4,103.0,103.4),(16,103.4,106.2,103.3,105.8),(17,105.8,106.0,102.2,102.5),(18,102.5,102.8,100.2,100.6)]
        fig = make_candle_fig(ms_c, "市場結構：BOS 順勢 → CHoCH 轉勢", unlock_zoom=unlock_zoom)
        if show_hl:
            for px, py, txt, col in [(4,100.4,"HL",BULL),(6,107.8,"HH",BULL),(8,103.2,"HL",BULL),(10,110.8,"HH",BULL),(12,104.8,"關鍵HL","#F59E0B"),(15,102.2,"LL",BEAR),(16,106.9,"LH",BEAR)]:
                fig.add_annotation(x=px, y=py, text=f"<b>{txt}</b>", showarrow=False, font=dict(color=col, size=10))
        if show_bos:
            fig.add_shape(type="line", x0=2, y0=104.2, x1=5.4, y1=104.2, line=dict(color=BULL, width=1.4, dash="dash"))
            fig.add_shape(type="line", x0=6, y0=107.2, x1=9.4, y1=107.2, line=dict(color=BULL, width=1.4, dash="dash"))
            fig.add_shape(type="line", x0=15, y0=103.0, x1=17.4, y1=103.0, line=dict(color=BEAR, width=1.4, dash="dash"))
        if show_choch:
            fig.add_shape(type="line", x0=12, y0=105.6, x1=14.6, y1=105.6, line=dict(color=BEAR, width=2, dash="dot"))
            fig.add_annotation(x=14, y=105.6, text="<b>CHoCH!</b>", showarrow=True, arrowhead=2, arrowcolor=BEAR, ax=28, ay=-24, bgcolor=BEAR, font=dict(color="#FFF", size=10))
        render_chart(fig, unlock_zoom, zoom_key="tab1_ms")
        st.markdown('<div class="tv-card"><span class="tv-badge-bull">BOS</span> 順勢實體突破前高/前低，趨勢延續。<br><span class="tv-badge-bear">CHoCH</span> 逆勢實體跌穿最後有效 <b>HL</b>，反轉第一訊號。<br><span class="tv-badge-warn">鐵律</span> 必須睇 <b>實體收線</b>；影線拮穿即縮係掃流動性。</div>', unsafe_allow_html=True)
    elif concept == "真假 OB":
        ob_mode = st.radio("切換對比：", ["✅ 有效高勝率 OB", "❌ 假 OB（陷阱）"], horizontal=True)
        if ob_mode.startswith("✅"):
            entry_style = st.radio("入場派別：", ["穩陣派 (OB頂)", "狙擊派 (50% MT)"], horizontal=True)
            ob_c = [(1,104.0,104.4,102.5,102.8),(2,102.8,103.2,101.6,101.9),(3,101.9,103.4,101.8,103.0),(4,103.0,103.2,101.65,102.0),(5,102.0,102.1,100.4,100.8),(6,100.8,103.8,100.7,103.6),(7,103.6,106.5,103.4,106.2),(8,106.2,107.2,105.2,105.6),(9,105.6,105.8,103.6,103.9),(10,103.9,104.1,101.9,102.2),(11,102.2,102.4,101.1,102.3),(12,102.3,105.4,102.2,105.1),(13,105.1,108.4,104.9,108.0)]
            fig = make_candle_fig(ob_c, "有效 OB：掃 SSL + FVG + BOS + 首次回踩", unlock_zoom=unlock_zoom)
            fig.add_shape(type="line", x0=1.5, y0=101.6, x1=5.4, y1=101.6, line=dict(color=BEAR, width=1.3, dash="dot"))
            fig.add_shape(type="rect", x0=4.6, y0=100.4, x1=12.6, y1=102.1, fillcolor=BLUE_FILL, line=dict(color="#2962FF", width=1.4))
            fig.add_shape(type="rect", x0=5.5, y0=102.1, x1=10.5, y1=103.4, fillcolor=YELLOW_FILL, line=dict(color="#F59E0B", width=1, dash="dot"))
            entry_p = 102.0 if "穩陣" in entry_style else 101.25
            fig.add_shape(type="line", x0=9.5, y0=entry_p, x1=13.4, y1=entry_p, line=dict(color="#FFF", width=1.5, dash="dash"))
            fig.add_shape(type="line", x0=4.6, y0=100.15, x1=13.4, y1=100.15, line=dict(color=BEAR, width=1.5))
            fig.add_annotation(x=12.0, y=entry_p + 0.35, text=f"<b>Entry {entry_p}</b>", showarrow=False, font=dict(color="#FFF", size=10))
            fig.add_annotation(x=11.6, y=99.7, text="SL 100.15", showarrow=False, font=dict(color=BEAR, size=10))
            render_chart(fig, unlock_zoom, zoom_key="tab1_ob_valid")
        else:
            fake_c = [(1,106.0,106.4,104.8,105.0),(2,105.0,105.2,103.5,103.8),(3,103.8,104.5,103.6,104.3),(4,104.3,104.8,104.0,104.5),(5,104.5,104.6,103.7,104.0),(6,104.0,104.3,103.6,104.1),(7,104.1,104.2,101.8,102.0),(8,102.0,102.3,100.5,100.8)]
            fig = make_candle_fig(fake_c, "假 OB：冇 FVG + 冇 BOS + 踩幾次 = 打穿", unlock_zoom=unlock_zoom)
            fig.add_shape(type="rect", x0=1.6, y0=103.5, x1=7.5, y1=105.0, fillcolor=RED_FILL, line=dict(color=BEAR, width=1.3, dash="dot"))
            render_chart(fig, unlock_zoom, zoom_key="tab1_ob_fake")
    else:
        sim_price = st.slider("拖動模擬現價（波段 $100 → $110）", 100.0, 110.0, 103.2, 0.1)
        fig = go.Figure()
        fig.add_shape(type="rect", x0=0, y0=105, x1=10, y1=110, fillcolor=RED_FILL, line=dict(width=0))
        fig.add_shape(type="rect", x0=0, y0=100, x1=10, y1=105, fillcolor=GREEN_FILL, line=dict(width=0))
        fig.add_shape(type="rect", x0=0, y0=102.1, x1=10, y1=103.82, fillcolor=YELLOW_FILL, line=dict(color="#F59E0B", width=1, dash="dot"))
        fig.add_shape(type="line", x0=0, y0=105, x1=10, y1=105, line=dict(color="#FFF", width=1.6, dash="dash"))
        fig.add_trace(go.Scatter(x=[1, 5, 8], y=[100, 110, sim_price], mode="lines+markers", line=dict(color="#E2E8F0", width=2.5), marker=dict(size=[7, 7, 13], color=[BULL, BULL, "#2962FF"])))
        fig.add_annotation(x=2.4, y=108.4, text="Premium 溢價區 (>50%) 唔追高", showarrow=False, font=dict(color="#FCA5A5", size=10))
        fig.add_annotation(x=2.4, y=102.95, text="✨ OTE 黃金區 (61.8%–79%)", showarrow=False, font=dict(color="#FCD34D", size=10))
        fig.add_annotation(x=8, y=sim_price + 0.6, text=f"<b>${sim_price:.1f}</b>", showarrow=False, bgcolor="#2962FF", font=dict(color="#FFF", size=10))
        fig.update_layout(paper_bgcolor=BG, plot_bgcolor=BG, height=420, margin=dict(l=4, r=44, t=16, b=16), xaxis=dict(visible=False, range=[0, 10], fixedrange=True), yaxis=dict(side="right", range=[99.2, 111.0], gridcolor=GRID, tickfont=dict(color="#94A3B8"), fixedrange=True), showlegend=False)
        render_chart(fig, False, zoom_key="tab1_pd")

# --- TAB 2: MTF 慢速步進教學 ---
with tab2:
    if "mtf_step" not in st.session_state:
        st.session_state.mtf_step = 1
    cp, cl, cn = st.columns([1, 1.3, 1])
    if cp.button("⬅️ 上一步", use_container_width=True):
        st.session_state.mtf_step = max(1, st.session_state.mtf_step - 1)
    if cn.button("下一步 ➡️", use_container_width=True, type="primary"):
        st.session_state.mtf_step = min(6, st.session_state.mtf_step + 1)
    step = st.session_state.mtf_step
    cl.markdown(f"<div style='text-align:center; padding-top:10px; font-weight:800;'>Step {step} / 6</div>", unsafe_allow_html=True)
    st.progress(step / 6)

    if step in (1, 2):
        htf_c = [(1,98.0,99.5,97.6,99.2),(2,99.2,102.0,99.0,101.6),(3,101.6,101.9,100.0,100.3),(4,100.3,104.2,100.2,103.9),(5,103.9,106.8,103.7,106.4),(6,106.4,108.0,106.0,107.6),(7,107.6,107.8,105.6,106.0),(8,106.0,106.3,104.0,104.3)] + ([(9,104.3,104.5,101.4,101.8)] if step == 2 else [])
        fig = make_candle_fig(htf_c, f"Step {step}｜1H 定大方向 & 畫 OB 藍框", unlock_zoom=unlock_zoom)
        fig.add_shape(type="line", x0=2, y0=102.0, x1=5, y1=102.0, line=dict(color=BULL, width=1.4, dash="dash"))
        if step == 2:
            fig.add_shape(type="rect", x0=2.6, y0=100.0, x1=9.5, y1=101.9, fillcolor=BLUE_FILL, line=dict(color="#2962FF", width=1.5))
        render_chart(fig, unlock_zoom, zoom_key=f"tab2_s{step}")
        st.info("1H 確認向上 BOS 定大方向，再喺 50% 折價區畫出 1H OB 藍框等回調。")
    elif step in (3, 4):
        mtf_c = [(1,103.0,103.2,101.8,102.0),(2,102.0,102.2,100.9,101.2),(3,101.2,102.1,101.1,101.9),(4,101.9,102.0,100.92,101.3),(5,101.3,101.8,101.1,101.6)] + ([(6,101.6,101.7,100.25,101.45),(7,101.45,102.4,101.35,102.3)] if step == 4 else [])
        fig = make_candle_fig(mtf_c, f"Step {step}｜15M 等掃流動性 (Sweep)", unlock_zoom=unlock_zoom)
        fig.add_shape(type="rect", x0=0.5, y0=100.0, x1=7.5, y1=101.9, fillcolor=BLUE_FILL, line=dict(color="#2962FF", width=1.2))
        fig.add_shape(type="line", x0=1.5, y0=100.9, x1=6.5, y1=100.9, line=dict(color=BEAR, width=1.5, dash="dash"))
        if step == 4:
            fig.add_annotation(x=6, y=100.25, text="<b>Sweep!</b>", showarrow=True, arrowhead=2, arrowcolor="#F59E0B", ax=-15, ay=25, bgcolor="#F59E0B", font=dict(color="#000", size=10))
        render_chart(fig, unlock_zoom, zoom_key=f"tab2_s{step}")
        st.info("喺 15M 藍框內等 K 線急插穿雙底 SSL 掃完散戶止損再縮腳收回。")
    else:
        ltf_c = [(1,101.6,101.7,100.9,101.1),(2,101.1,101.2,100.25,100.6),(3,100.6,101.5,100.55,101.4),(4,101.4,102.7,101.35,102.5),(5,102.5,103.2,102.2,102.9)] + ([(6,102.9,103.0,101.9,102.1),(7,102.1,102.2,101.45,102.0),(8,102.0,103.8,101.9,103.6),(9,103.6,105.0,103.4,104.8),(10,104.8,107.6,104.6,107.3)] if step == 6 else [])
        fig = make_candle_fig(ltf_c, f"Step {step}｜1M/5M CHoCH + FVG 掛單", unlock_zoom=unlock_zoom)
        fig.add_shape(type="line", x0=1, y0=101.7, x1=4.5, y1=101.7, line=dict(color=BULL, width=1.5, dash="dash"))
        fig.add_shape(type="rect", x0=3.5, y0=101.5, x1=8.0, y1=102.2, fillcolor=YELLOW_FILL, line=dict(color="#F59E0B", width=1.3))
        if step == 6:
            fig.add_shape(type="rect", x0=7.0, y0=100.15, x1=10.4, y1=101.8, fillcolor=RED_FILL, line=dict(color=BEAR, width=1.2))
            fig.add_shape(type="rect", x0=7.0, y0=101.8, x1=10.4, y1=107.6, fillcolor=GREEN_FILL, line=dict(color=BULL, width=1.2))
        render_chart(fig, unlock_zoom, zoom_key=f"tab2_s{step}")
        st.success("等 1M/5M 實體 CHoCH + 留 FVG，回踩掛 Limit 單，SL 放 Sweep 低點下，1:2 平一半加保本！")

# --- TAB 3: TSLA 實盤復盤 ---
with tab3:
    tv = st.radio("TSLA 視角：", ["1H", "15M", "1M 入場", "劇本 A/B"], horizontal=True)
    if tv == "1H":
        t_1h = [("Nov 24",374,393.5,372,391),("Nov 25",391,392,376,383),("Nov 26",383,384,358,363),("Nov 27",363,383,362,381),("Nov 28",381,401,380,399),("Nov 30a",399,416.5,398,406),("Nov 30b",406,414.5,404.5,413),("Dec 1a",413,421,411.2,419.5),("Dec 1b",419.5,425.5,418.8,424.8)]
        fig = make_candle_fig(t_1h, "TSLA 1H：雙 BOS + $404–$412 藍框 OB", unlock_zoom=unlock_zoom)
        fig.add_shape(type="rect", x0="Nov 30a", y0=404, x1="Dec 1b", y1=412, fillcolor=BLUE_FILL, line=dict(color="#2962FF", width=1.4))
        render_chart(fig, unlock_zoom, zoom_key="tab3_1h")
    elif tv == "15M":
        t_15m = [("30尾",412.5,414.5,412.0,413.5),("掃低",413.5,414.0,411.2,413.8),("急升",413.8,418.8,413.6,418.2),("回踩",418.2,420.5,417.5,419.8),("衝頂",419.8,425.4,419.5,424.6),("午1",424.6,424.9,421.6,422.4),("午2",422.4,423.8,421.5,422.2),("尾市",422.2,425.38,422.0,424.8),("夜盤",424.8,424.8,419.0,419.16)]
        fig = make_candle_fig(t_15m, "TSLA 15M：EQH $425.4 / 黃框 $416–$419.5", unlock_zoom=unlock_zoom)
        fig.add_shape(type="rect", x0="急升", y0=416.0, x1="夜盤", y1=419.5, fillcolor=YELLOW_FILL, line=dict(color="#F59E0B", width=1.4))
        fig.add_shape(type="line", x0="30尾", y0=419.16, x1="夜盤", y1=419.16, line=dict(color="#A855F7", width=1.5, dash="dash"))
        render_chart(fig, unlock_zoom, zoom_key="tab3_15m")
    elif tv == "1M 入場":
        t_1m = [("20:00",413.2,414.0,412.6,413.4),("09:30",413.4,413.6,411.2,412.8),("09:38",412.8,417.5,412.6,417.2),("09:45",417.2,420.8,416.8,420.2),("10:05",420.2,420.5,418.7,419.0),("10:20",419.0,422.4,418.8,422.0),("10:45",422.0,425.4,421.6,424.9)]
        fig = make_candle_fig(t_1m, "TSLA 1M：Entry $419｜SL $416.5｜TP $425.4", unlock_zoom=unlock_zoom)
        fig.add_shape(type="rect", x0="10:05", y0=416.5, x1="10:45", y1=419.0, fillcolor=RED_FILL, line=dict(color=BEAR, width=1.2))
        fig.add_shape(type="rect", x0="10:05", y0=419.0, x1="10:45", y1=425.4, fillcolor=GREEN_FILL, line=dict(color=BULL, width=1.2))
        render_chart(fig, unlock_zoom, zoom_key="tab3_1m")
    else:
        st.markdown('<div class="tv-card"><span class="tv-badge-bull">劇本 A（淺回調）</span> 守穩 $416–$419.5 黃框 + LTF CHoCH + FVG → 做多睇 $425.4。<br><br><span class="tv-badge-warn">劇本 B（深回調）</span> 實體跌穿 $416 唔撈底，等入 $405–$412 藍框再等 5M CHoCH 做多。</div>', unsafe_allow_html=True)

# --- TAB 4: 港美股雙幣風控計算機 + Killzones ---
with tab4:
    st.markdown("#### 🧮 港美股 SMC 風控計算機")
    calc_mkt = st.radio("計算市場：", ["🇭🇰 港股 (HKD · 自動計手數)", "🇺🇸 美股 (USD · 按股數)"], index=0 if st.session_state.get("calc_market", market) == "HK" else 1, horizontal=True)
    is_hk_calc = "港股" in calc_mkt
    c_sym = "HK$" if is_hk_calc else "$"

    c1, c2 = st.columns(2)
    cap = c1.number_input(f"總本金 ({c_sym})", 1000.0, value=100000.0 if is_hk_calc else 10000.0, step=5000.0 if is_hk_calc else 500.0)
    risk_pct = c2.number_input("單筆風險 (%)", 0.1, 5.0, 1.0, 0.25)

    lot_size = 1
    if is_hk_calc:
        lot_opts = [50, 100, 200, 400, 500, 1000, 2000]
        def_lot = st.session_state.get("calc_lot", 100)
        lot_size = st.selectbox("每手股數 (Lot Size)", lot_opts, index=lot_opts.index(def_lot) if def_lot in lot_opts else 1)

    c3, c4, c5 = st.columns(3)
    entry = c3.number_input("入場價", 0.01, value=float(st.session_state.get("calc_entry", 400.0 if is_hk_calc else 419.0)), step=0.5, format="%.2f")
    sl = c4.number_input("止損價 SL", 0.01, value=float(st.session_state.get("calc_sl", 394.0 if is_hk_calc else 416.5)), step=0.5, format="%.2f")
    tp = c5.number_input("止盈價 TP", 0.01, value=float(st.session_state.get("calc_tp", 415.0 if is_hk_calc else 425.4)), step=0.5, format="%.2f")

    risk_ps, reward_ps, max_loss = abs(entry - sl), abs(tp - entry), cap * (risk_pct / 100.0)
    if risk_ps == 0:
        st.error("入場價同止損價唔可以相同！")
    else:
        direction = "做多 Long" if entry > sl else "做空 Short"
        valid_tp = (tp > entry) if entry > sl else (tp < entry)
        raw_shares = int(max_loss // risk_ps)
        lots = (raw_shares // lot_size) if is_hk_calc else 0
        shares = (lots * lot_size) if is_hk_calc else raw_shares
        size_txt = f"{lots} 手 ({shares} 股)" if is_hk_calc else f"{shares} 股"
        rr = (reward_ps / risk_ps) if valid_tp else 0.0

        m1, m2, m3 = st.columns(3)
        m1.metric("建議倉位", size_txt, direction)
        m2.metric("盈虧比 R:R", f"1 : {rr:.2f}", "✅ 達標" if rr >= 2.0 else "⚠️ <1:2")
        m3.metric("打中 TP 賺", f"+{c_sym}{shares * reward_ps if valid_tp else 0:,.0f}", f"實蝕 -{c_sym}{shares * risk_ps:,.0f}")
        if is_hk_calc and shares == 0:
            st.warning(f"⚠️ 買 1 手 ({lot_size} 股) 止損已蝕 {c_sym}{lot_size * risk_ps:,.0f}，超出預算 {c_sym}{max_loss:,.0f}！")

    st.divider()
    st.markdown("#### ✅ 落單前 5 秒 Check-list")
    score = sum([
        st.checkbox("1. 順大勢：同 1H 結構一致"),
        st.checkbox("2. 到關鍵位：已進入 50% 折價區 OB / FVG"),
        st.checkbox("3. 掃咗流動性：已掃穿前低 / ORL / PML"),
        st.checkbox("4. 有確認：1M/5M 出現帶 FVG 嘅實體 CHoCH"),
        st.checkbox("5. 盈虧比夠靚：至少 1:2 或以上"),
    ])
    st.success("🚀 5/5 全齊！可以嚴格按計劃掛 Limit 單 + 擺好 SL！") if score == 5 else st.warning(f"🛑 目前 {score}/5 項：未齊晒唔好手痕落單。")

    st.divider()
    st.markdown("#### 🕒 港美股黃金時段（香港時間 HKT）")
    st.markdown("| 市場 | 黃金時段 (HKT) | SMC 操作重點 |\n| :--- | :--- | :--- |\n| **🇭🇰 港股早盤** | **09:30 – 10:30** | 頭 15–30 分鐘常掃昨日 PDH/PDL，等 10:00 前後確認方向 |\n| **🇭🇰 港股午市** | **13:00 – 14:00** | 午盤二次定價，專掃早盤高低點（AMH/AML） |\n| **🇺🇸 美股冬令** | **22:45 – 00:30** | 22:30–22:45 只睇唔做，等掃盤前高低點後入場 |\n| **🇺🇸 美股夏令** | **21:45 – 23:30** | 21:30–21:45 只睇唔做，避開開市假突破 |")

# --- TAB 5: 實戰測驗 ---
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
