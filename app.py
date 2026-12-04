import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf

# ==========================================
# 1. 頁面設定與手機優先暗黑樣式 (TradingView 風格)
# ==========================================
st.set_page_config(
    page_title="SMC 美股實戰學院 & 盤前 Screener",
    page_icon="📈",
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
        max-width: 860px;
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
        font-size: 1.35rem;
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

DEFAULT_WATCHLIST = (
    "SPY, QQQ, NVDA, TSLA, AAPL, MSFT, META, AMZN, "
    "AMD, PLTR, COIN, NFLX, GOOGL, AVGO, MSTR, MU"
)


# ==========================================
# 2. 共用繪圖函數
# ==========================================
def make_candle_fig(candles, title="", height=370, unlock_zoom=False):
    """建立手機友善嘅 TradingView 風格 K 線圖"""
    x = [c[0] for c in candles]
    o = [c[1] for c in candles]
    h = [c[2] for c in candles]
    l = [c[3] for c in candles]
    cl = [c[4] for c in candles]

    fig = go.Figure(
        data=[
            go.Candlestick(
                x=x,
                open=o,
                high=h,
                low=l,
                close=cl,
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
        xaxis=dict(
            rangeslider=dict(visible=False),
            gridcolor=GRID,
            tickfont=dict(color="#94A3B8", size=10),
            fixedrange=not unlock_zoom,
            showline=False,
        ),
        yaxis=dict(
            side="right",
            gridcolor=GRID,
            tickfont=dict(color="#94A3B8", size=10),
            fixedrange=not unlock_zoom,
            showline=False,
        ),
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
# 3. Yahoo Finance 盤前美股 Screener 數據引擎
# ==========================================
def _extract_ticker_df(raw_df, ticker):
    """安全抽出單一股票 OHLCV DataFrame，兼容單股與多股 MultiIndex"""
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
    """統一轉換做美東時間 (America/New_York)"""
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


@st.cache_data(ttl=120, show_spinner=False)
def run_premarket_screener(tickers_tuple):
    """用 Yahoo Finance 批量抓取日線 + 盤前 5 分鐘線，計算 SMC 關鍵數據"""
    tickers = list(tickers_tuple)
    if not tickers:
        return pd.DataFrame()

    daily_raw = yf.download(
        tickers=tickers,
        period="1mo",
        interval="1d",
        group_by="ticker",
        auto_adjust=False,
        progress=False,
        threads=True,
    )
    intraday_raw = yf.download(
        tickers=tickers,
        period="5d",
        interval="5m",
        prepost=True,
        group_by="ticker",
        auto_adjust=False,
        progress=False,
        threads=True,
    )

    rows = []
    for t in tickers:
        d_df = _extract_ticker_df(daily_raw, t)
        i_df = _to_et_index(_extract_ticker_df(intraday_raw, t))
        if d_df.empty or len(d_df) < 5 or i_df.empty:
            continue

        # 1) 計算 14 日 ATR 與 ATR%
        high_s = d_df["High"]
        low_s = d_df["Low"]
        prev_c_s = d_df["Close"].shift(1)
        tr = pd.concat(
            [(high_s - low_s), (high_s - prev_c_s).abs(), (low_s - prev_c_s).abs()],
            axis=1,
        ).max(axis=1)
        atr_14 = float(tr.tail(14).mean())
        avg_vol_20 = float(d_df["Volume"].tail(20).mean())

        # 2) 分辨最新交易日、盤前 (04:00-09:29 ET) 及前一個正股交易日 (RTH)
        dates = sorted(set(i_df.index.date))
        latest_date = dates[-1]
        today_bars = i_df[i_df.index.date == latest_date]

        pm_bars = today_bars.between_time("04:00", "09:29")
        today_rth = today_bars.between_time("09:30", "15:59")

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
        last_time_str = i_df.index[-1].strftime("%m-%d %H:%M ET")
        gap_pct = (curr_price - prev_close) / prev_close * 100.0
        atr_pct = (atr_14 / prev_close) * 100.0

        if not pm_bars.empty:
            pmh = float(pm_bars["High"].max())
            pml = float(pm_bars["Low"].min())
            pm_vol = int(pm_bars["Volume"].sum())
        else:
            pmh = np.nan
            pml = np.nan
            pm_vol = 0

        # 3) 結構偏向與 50% 折價/溢價區判斷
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

        bias = "🟢 偏多" if curr_price >= ema5 else "🔴 偏空"

        # 4) SMC 適合度評分 (滿分 5 分)
        score = 0
        if avg_vol_20 >= 10_000_000:
            score += 2
        elif avg_vol_20 >= 5_000_000:
            score += 1
        if atr_pct >= 2.0:
            score += 1
        if abs(gap_pct) >= 0.8:
            score += 1
        if pm_vol >= 200_000 or not today_rth.empty:
            score += 1

        rows.append(
            {
                "代碼": t,
                "現價": round(curr_price, 2),
                "盤前/漲跌%": round(gap_pct, 2),
                "SMC 評分": score,
                "趨勢偏向": bias,
                "SMC 位置": smc_zone,
                "日均量(M)": round(avg_vol_20 / 1e6, 1),
                "盤前量(K)": round(pm_vol / 1e3, 1),
                "ATR%": round(atr_pct, 2),
                "PDH": round(pdh, 2),
                "PDL": round(pdl, 2),
                "PMH": round(pmh, 2) if not np.isnan(pmh) else np.nan,
                "PML": round(pml, 2) if not np.isnan(pml) else np.nan,
                "最後更新": last_time_str,
            }
        )

    res = pd.DataFrame(rows)
    if not res.empty:
        res = res.sort_values(
            by=["SMC 評分", "盤前/漲跌%"],
            ascending=[False, False],
            key=lambda s: s.abs() if s.name == "盤前/漲跌%" else s,
        )
    return res.reset_index(drop=True)


@st.cache_data(ttl=120, show_spinner=False)
def fetch_live_smc_chart(ticker, interval="15m"):
    """抓取單隻美股實時 K 線 (含盤前盤後)"""
    period = "5d" if interval in ("5m", "15m") else "1mo"
    raw = yf.download(
        tickers=ticker,
        period=period,
        interval=interval,
        prepost=True,
        auto_adjust=False,
        progress=False,
    )
    return _to_et_index(_extract_ticker_df(raw, ticker))


def build_live_smc_fig(df, ticker, interval, show_fvg=True, unlock_zoom=False):
    """繪製實時 SMC K 線圖，自動標記 PDH/PDL、PMH/PML、50% EQ 與最新 FVG"""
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
                open=plot_df["Open"],
                high=plot_df["High"],
                low=plot_df["Low"],
                close=plot_df["Close"],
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
            fig.add_shape(
                type="rect",
                x0=x_labels[idx_i],
                y0=y0,
                x1=x_end,
                y1=y1,
                fillcolor=fill_c,
                line=dict(color=line_c, width=1, dash="dot"),
            )
            fig.add_annotation(
                x=x_labels[idx_i],
                y=(y0 + y1) / 2.0,
                text=lbl,
                showarrow=False,
                xanchor="left",
                font=dict(color=line_c, size=9),
            )

    fig.update_layout(
        title=dict(text=f"{ticker} ({interval} · 含盤前盤後) 自動 SMC 關鍵位", font=dict(size=14, color="#E2E8F0"), x=0.02, y=0.96),
        paper_bgcolor=BG,
        plot_bgcolor=BG,
        height=410,
        margin=dict(l=8, r=46, t=40, b=34),
        xaxis=dict(
            type="category",
            nticks=6,
            rangeslider=dict(visible=False),
            gridcolor=GRID,
            tickfont=dict(color="#94A3B8", size=9),
            fixedrange=not unlock_zoom,
        ),
        yaxis=dict(
            side="right",
            gridcolor=GRID,
            tickfont=dict(color="#94A3B8", size=10),
            fixedrange=not unlock_zoom,
        ),
        showlegend=False,
        dragmode="pan" if unlock_zoom else False,
        hovermode="x unified",
    )
    return fig


# ==========================================
# 4. 頁首與分頁導航
# ==========================================
st.markdown("### 📈 SMC 美股實戰學院 & 盤前 Screener")
st.caption("Yahoo Finance 實時盤前掃描 · 互動 K 線教學 · TSLA 復盤 · 風控計算")

unlock_zoom = st.toggle("🔓 解鎖圖表雙指縮放（默認鎖定方便手機上下碌）", value=False)

tab0, tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🔍 盤前 Screener",
    "📘 核心概念",
    "🎬 MTF 步進",
    "⚡ TSLA 實盤",
    "🧮 風控計算",
    "🎯 實戰測驗",
])

# ==========================================
# TAB 0: Yahoo Finance 盤前美股 Screener
# ==========================================
with tab0:
    st.markdown("#### 🔍 美股開市前 SMC Screener（Yahoo Finance）")
    st.caption("自動篩選高流動性（日均量 ≥ 10M）、足夠波幅（ATR% ≥ 2%），並即時標記 PDH / PDL / PMH / PML 同 FVG。")

    tickers_input = st.text_input(
        "觀察清單（用逗號分隔，可自由增減美股代碼）：",
        value=DEFAULT_WATCHLIST,
    )
    tickers_list = tuple(
        dict.fromkeys(
            [t.strip().upper() for t in tickers_input.replace("，", ",").split(",") if t.strip()]
        )
    )

    f1, f2, f3 = st.columns(3)
    min_vol_m = f1.number_input("最低日均量 (M)", min_value=0.0, max_value=100.0, value=10.0, step=2.0)
    min_atr_pct = f2.number_input("最低 ATR %", min_value=0.0, max_value=15.0, value=2.0, step=0.5)
    min_gap_pct = f3.number_input("最低 |漲跌 %|", min_value=0.0, max_value=20.0, value=0.0, step=0.5)

    b1, b2 = st.columns([2, 1])
    only_pass = b1.checkbox("只顯示符合上述篩選條件嘅股票", value=False)
    refresh_clicked = b2.button("🔄 即時重新掃描", use_container_width=True, type="primary")

    if refresh_clicked:
        run_premarket_screener.clear()
        fetch_live_smc_chart.clear()

    with st.spinner("正在連接 Yahoo Finance 抓取盤前及日線數據..."):
        try:
            df_scan = run_premarket_screener(tickers_list)
        except Exception as e:
            st.error(f"讀取 Yahoo Finance 時出錯：{e}")
            df_scan = pd.DataFrame()

    if df_scan.empty:
        st.warning("暫時搵唔到數據，請檢查股票代碼是否正確，或者稍後再按「即時重新掃描」。")
    else:
        filtered = df_scan.copy()
        if only_pass:
            filtered = filtered[
                (filtered["日均量(M)"] >= min_vol_m)
                & (filtered["ATR%"] >= min_atr_pct)
                & (filtered["盤前/漲跌%"].abs() >= min_gap_pct)
            ]

        m1, m2, m3 = st.columns(3)
        pass_cnt = int(
            (
                (df_scan["日均量(M)"] >= min_vol_m)
                & (df_scan["ATR%"] >= min_atr_pct)
                & (df_scan["盤前/漲跌%"].abs() >= min_gap_pct)
            ).sum()
        )
        top_mover = df_scan.iloc[df_scan["盤前/漲跌%"].abs().argmax()]
        m1.metric("掃描總數", f"{len(df_scan)} 隻")
        m2.metric("達標 SMC 股", f"{pass_cnt} 隻")
        m3.metric("今日波幅王", f"{top_mover['代碼']}", f"{top_mover['盤前/漲跌%']:+.2f}%")

        st.dataframe(
            filtered,
            use_container_width=True,
            hide_index=True,
            column_config={
                "SMC 評分": st.column_config.NumberColumn("SMC 評分", format="%d ⭐"),
                "盤前/漲跌%": st.column_config.NumberColumn("盤前/漲跌%", format="%+.2f%%"),
                "ATR%": st.column_config.NumberColumn("ATR%", format="%.2f%%"),
            },
        )
        st.caption(
            f"數據來源：Yahoo Finance（延遲約數分鐘，最後 K 線時間：{df_scan['最後更新'].iloc[0]}；如正值周末則顯示最後交易日數據）。"
        )

        st.divider()
        st.markdown("#### 📊 一鍵睇盤：自動畫出 PDH / PDL / PMH / PML + FVG")
        sc1, sc2, sc3 = st.columns([2, 1.3, 1.3])
        pick_options = filtered["代碼"].tolist() if not filtered.empty else df_scan["代碼"].tolist()
        selected_ticker = sc1.selectbox("揀一隻股即刻畫 SMC 圖：", pick_options, index=0)
        selected_tf = sc2.selectbox("時間週期：", ["15m", "5m", "1h"], index=0)
        show_auto_fvg = sc3.checkbox("自動畫 FVG", value=True)

        with st.spinner(f"正在繪製 {selected_ticker} ({selected_tf}) 實時圖表..."):
            live_df = fetch_live_smc_chart(selected_ticker, selected_tf)

        if not live_df.empty:
            live_fig = build_live_smc_fig(live_df, selected_ticker, selected_tf, show_auto_fvg, unlock_zoom)
            render_chart(live_fig, unlock_zoom)

            row_info = df_scan[df_scan["代碼"] == selected_ticker].iloc[0]
            pmh_txt = f"${row_info['PMH']}" if pd.notna(row_info["PMH"]) else "暫無盤前數據"
            pml_txt = f"${row_info['PML']}" if pd.notna(row_info["PML"]) else "暫無盤前數據"
            st.markdown(f"""
            <div class="tv-card">
                <b>{selected_ticker} 開市前 SMC 重點位：</b><br>
                • <b>前一日流動性</b>：PDH <code>${row_info['PDH']}</code> ｜ PDL <code>${row_info['PDL']}</code><br>
                • <b>今日盤前流動性</b>：PMH <code>{pmh_txt}</code> ｜ PML <code>{pml_txt}</code><br>
                • <b>狀態判斷</b>：{row_info['趨勢偏向']} ｜ {row_info['SMC 位置']} ｜ ATR% = <b>{row_info['ATR%']}%</b>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.warning(f"暫時無法載入 {selected_ticker} 嘅 K 線數據。")

# ==========================================
# TAB 1: 核心概念互動圖
# ==========================================
with tab1:
    concept = st.radio(
        "選擇學習單元：",
        ["市場結構 (BOS/CHoCH)", "真假 Order Block", "50% 折價 / 溢價區"],
        horizontal=True,
    )

    if concept == "市場結構 (BOS/CHoCH)":
        col_a, col_b, col_c = st.columns(3)
        show_hl = col_a.checkbox("顯示 HH/HL", value=True)
        show_bos = col_b.checkbox("顯示 BOS", value=True)
        show_choch = col_c.checkbox("顯示 CHoCH", value=True)

        ms_candles = [
            (1, 100.0, 102.0, 99.5, 101.6),
            (2, 101.6, 104.2, 101.2, 103.8),
            (3, 103.8, 104.0, 101.8, 102.1),
            (4, 102.1, 102.6, 101.0, 101.4),
            (5, 101.4, 104.8, 101.3, 104.5),
            (6, 104.5, 107.2, 104.2, 106.8),
            (7, 106.8, 107.0, 104.9, 105.2),
            (8, 105.2, 105.5, 103.8, 104.3),
            (9, 104.3, 107.9, 104.1, 107.5),
            (10, 107.5, 110.2, 107.2, 109.6),
            (11, 109.6, 109.8, 107.0, 107.4),
            (12, 107.4, 107.8, 105.6, 106.1),
            (13, 106.1, 108.5, 106.0, 108.1),
            (14, 108.1, 108.3, 104.8, 105.0),
            (15, 105.0, 105.4, 103.0, 103.4),
            (16, 103.4, 106.2, 103.3, 105.8),
            (17, 105.8, 106.0, 102.2, 102.5),
            (18, 102.5, 102.8, 100.2, 100.6),
        ]
        fig = make_candle_fig(ms_candles, "市場結構：由多轉空 (BOS → CHoCH)", unlock_zoom=unlock_zoom)

        if show_hl:
            pts = [
                (2, 104.7, "H", "#94A3B8"),
                (4, 100.4, "HL", BULL),
                (6, 107.8, "HH", BULL),
                (8, 103.2, "HL", BULL),
                (10, 110.8, "HH", BULL),
                (12, 104.9, "關鍵 HL", "#F59E0B"),
                (15, 102.2, "LL", BEAR),
                (16, 106.9, "LH", BEAR),
                (18, 99.5, "LL", BEAR),
            ]
            for px, py, txt, col in pts:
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
            fig.add_annotation(
                x=14, y=105.6, text="<b>CHoCH 轉勢!</b>", showarrow=True,
                arrowhead=2, arrowcolor=BEAR, ax=32, ay=-26,
                font=dict(color="#FFFFFF", size=11), bgcolor=BEAR, borderpad=3,
            )

        render_chart(fig, unlock_zoom)
        st.markdown("""
        <div class="tv-card">
            <span class="tv-badge-bull">BOS 結構突破</span> 順勢突破前高（上升）或前低（下跌），確認趨勢延續。<br><br>
            <span class="tv-badge-bear">CHoCH 特徵改變</span> 逆勢實體跌穿最後一個有效 <b>HL</b>，係趨勢由多轉空嘅第一個訊號。<br><br>
            <span class="tv-badge-warn">鐵律</span> 必須以 <b>K 線實體收線（Body Close）</b>為準；淨係影線拮穿即刻收回多數係假突破（掃流動性）。
        </div>
        """, unsafe_allow_html=True)

    elif concept == "真假 Order Block":
        ob_mode = st.radio("切換圖表對比：", ["✅ 有效高勝率 OB", "❌ 無效假 OB（陷阱）"], horizontal=True)

        if ob_mode.startswith("✅"):
            entry_style = st.radio(
                "選擇入場派別：",
                ["穩陣派：OB 頂部 (Open)", "狙擊派：OB 50% 中間位 (MT)"],
                horizontal=True,
            )
            ob_candles = [
                (1, 104.0, 104.4, 102.5, 102.8),
                (2, 102.8, 103.2, 101.6, 101.9),
                (3, 101.9, 103.4, 101.8, 103.0),
                (4, 103.0, 103.2, 101.65, 102.0),
                (5, 102.0, 102.1, 100.4, 100.8),
                (6, 100.8, 103.8, 100.7, 103.6),
                (7, 103.6, 106.5, 103.4, 106.2),
                (8, 106.2, 107.2, 105.2, 105.6),
                (9, 105.6, 105.8, 103.6, 103.9),
                (10, 103.9, 104.1, 101.9, 102.2),
                (11, 102.2, 102.4, 101.1, 102.3),
                (12, 102.3, 105.4, 102.2, 105.1),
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
            fig.add_shape(type="line", x0=9.5, y0=entry_p, x1=13.4, y1=entry_p, line=dict(color="#FFFFFF", width=1.6, dash="dash"))
            fig.add_annotation(x=12.1, y=entry_p + 0.35, text=f"<b>{entry_lbl}</b>", showarrow=False, font=dict(color="#FFFFFF", size=10))
            fig.add_shape(type="line", x0=4.6, y0=100.15, x1=13.4, y1=100.15, line=dict(color=BEAR, width=1.6))
            fig.add_annotation(x=11.8, y=99.7, text="SL: OB 最低點下方 (100.15)", showarrow=False, font=dict(color=BEAR, size=10))

            render_chart(fig, unlock_zoom)
            if "穩陣派" in entry_style:
                st.info("🛡️ **穩陣派 (OB Open)**：唔容易踏空（強勢股經常掂頂即飛），但止損距離稍闊（$1.85），適合想穩陣上車嘅新手。")
            else:
                st.success("🎯 **狙擊派 (50% Mean Threshold)**：止損壓到極細（$1.10），盈虧比輕鬆上到 1:4 以上；缺點係強勢市有機會差少少接唔到單。")
        else:
            fake_candles = [
                (1, 106.0, 106.4, 104.8, 105.0),
                (2, 105.0, 105.2, 103.5, 103.8),
                (3, 103.8, 104.5, 103.6, 104.3),
                (4, 104.3, 104.8, 104.0, 104.5),
                (5, 104.5, 104.6, 103.7, 104.0),
                (6, 104.0, 104.3, 103.6, 104.1),
                (7, 104.1, 104.2, 101.8, 102.0),
                (8, 102.0, 102.3, 100.5, 100.8),
            ]
            fig = make_candle_fig(fake_candles, "無效假 OB：冇掃流動性 + 冇 FVG + 冇 BOS = 一掂即穿", unlock_zoom=unlock_zoom)
            fig.add_shape(type="rect", x0=1.6, y0=103.5, x1=7.5, y1=105.0, fillcolor=RED_FILL, line=dict(color=BEAR, width=1.4, dash="dot"))
            fig.add_annotation(x=4.5, y=105.35, text="❌ 假 OB（冇 FVG / 冇 BOS / 重複回踩）", showarrow=False, font=dict(color=BEAR, size=11))
            fig.add_annotation(x=7.0, y=102.0, text="<b>直接打穿止損!</b>", showarrow=True, arrowhead=2, arrowcolor=BEAR, ax=-35, ay=28, bgcolor=BEAR, font=dict(color="#FFF", size=10))
            render_chart(fig, unlock_zoom)
            st.error("🚫 **避伏 Checklist**：如果紅燭之後冇爆出大陽燭 + FVG，又冇實體突破前高（BOS），千祈唔好當佢係 OB 掛單接飛刀！")

    else:
        st.markdown("用手指拖動下面條 **模擬回調價位滑桿**，睇下價格喺唔同回撤比例應該點做：")
        sim_price = st.slider("模擬現價（波段低點 $100 → 高點 $110）", min_value=100.0, max_value=110.0, value=103.2, step=0.1)
        retrace_pct = (110.0 - sim_price) / 10.0 * 100

        fig = go.Figure()
        fig.add_shape(type="rect", x0=0, y0=105, x1=10, y1=110, fillcolor=RED_FILL, line=dict(width=0))
        fig.add_shape(type="rect", x0=0, y0=100, x1=10, y1=105, fillcolor=GREEN_FILL, line=dict(width=0))
        fig.add_shape(type="rect", x0=0, y0=102.1, x1=10, y1=103.82, fillcolor=YELLOW_FILL, line=dict(color="#F59E0B", width=1, dash="dot"))
        fig.add_shape(type="line", x0=0, y0=105, x1=10, y1=105, line=dict(color="#FFFFFF", width=1.8, dash="dash"))
        fig.add_trace(go.Scatter(x=[1, 5, 8], y=[100, 110, sim_price], mode="lines+markers", line=dict(color="#E2E8F0", width=2.5), marker=dict(size=[7, 7, 13], color=[BULL, BULL, "#2962FF"])))
        fig.add_annotation(x=2.2, y=108.5, text="Premium 溢價區 (>50%)<br>做多太貴，唔好追高", showarrow=False, font=dict(color="#FCA5A5", size=11))
        fig.add_annotation(x=2.2, y=105.45, text="50% 均衡點 ($105.0)", showarrow=False, font=dict(color="#FFFFFF", size=10))
        fig.add_annotation(x=2.2, y=102.95, text="✨ OTE 黃金區 (61.8% - 79%)", showarrow=False, font=dict(color="#FCD34D", size=11))
        fig.add_annotation(x=2.2, y=100.9, text="Discount 折價區 (<50%)：搵 OB / FVG 做多", showarrow=False, font=dict(color="#6EE7B7", size=11))
        fig.add_annotation(x=8, y=sim_price + 0.65, text=f"<b>現價 ${sim_price:.1f}</b>", showarrow=False, font=dict(color="#FFFFFF", size=11), bgcolor="#2962FF", borderpad=3)

        fig.update_layout(
            paper_bgcolor=BG, plot_bgcolor=BG, height=340,
            margin=dict(l=8, r=42, t=20, b=20),
            xaxis=dict(visible=False, range=[0, 10], fixedrange=True),
            yaxis=dict(side="right", range=[99.2, 111.0], gridcolor=GRID, tickfont=dict(color="#94A3B8"), fixedrange=True),
            showlegend=False,
        )
        render_chart(fig, False)

        if sim_price > 105.0:
            st.warning(f"⚠️ 現價 **${sim_price:.1f}**（回調僅 {retrace_pct:.0f}%）處於 **Premium 溢價區**：喺呢度做多止損好遠、極易接火棒，忍手等回調穿 $105 先！")
        elif 102.1 <= sim_price <= 103.82:
            st.success(f"🔥 現價 **${sim_price:.1f}**（回調 {retrace_pct:.0f}%）正正踩入 **OTE 黃金折價區 (61.8%–79%)**：機構最鍾意喺呢個區間掃貨，如果同時重疊 OB/FVG，盈虧比極靚！")
        else:
            st.info(f"✅ 現價 **${sim_price:.1f}**（回調 {retrace_pct:.0f}%）處於 **Discount 折價區**：符合做多條件，可以切落小時間框架等 Sweep + CHoCH 確認。")

# ==========================================
# TAB 2: MTF 慢速步進教學
# ==========================================
with tab2:
    if "mtf_step" not in st.session_state:
        st.session_state.mtf_step = 1

    st.caption("自己控制節奏，逐個步驟由大時間框架 (1H) 睇到落單 (1M)：")
    c_prev, c_lbl, c_next = st.columns([1, 2, 1])
    if c_prev.button("⬅️ 上一步", use_container_width=True):
        st.session_state.mtf_step = max(1, st.session_state.mtf_step - 1)
    if c_next.button("下一步 ➡️", use_container_width=True, type="primary"):
        st.session_state.mtf_step = min(6, st.session_state.mtf_step + 1)
    c_lbl.markdown(f"<div style='text-align:center; padding-top:6px; font-weight:700;'>Step {st.session_state.mtf_step} / 6</div>", unsafe_allow_html=True)

    step = st.session_state.mtf_step
    st.progress(step / 6)

    if step in (1, 2):
        htf_c = [
            (1, 98.0, 99.5, 97.6, 99.2),
            (2, 99.2, 102.0, 99.0, 101.6),
            (3, 101.6, 101.9, 100.0, 100.3),
            (4, 100.3, 104.2, 100.2, 103.9),
            (5, 103.9, 106.8, 103.7, 106.4),
            (6, 106.4, 108.0, 106.0, 107.6),
            (7, 107.6, 107.8, 105.6, 106.0),
            (8, 106.0, 106.3, 104.0, 104.3),
        ]
        if step == 2:
            htf_c.append((9, 104.3, 104.5, 101.4, 101.8))

        fig = make_candle_fig(htf_c, f"Step {step}｜HTF (1H 圖)：定方向與畫埋伏區", unlock_zoom=unlock_zoom)
        fig.add_shape(type="line", x0=2, y0=102.0, x1=5, y1=102.0, line=dict(color=BULL, width=1.4, dash="dash"))
        fig.add_annotation(x=3.8, y=102.45, text="1H BOS", showarrow=False, font=dict(color=BULL, size=10))
        fig.add_shape(type="line", x0=5.5, y0=108.0, x1=9.5, y1=108.0, line=dict(color=BEAR, width=1.4, dash="dot"))
        fig.add_annotation(x=7.8, y=108.45, text="PDH / BSL 目標 ($108)", showarrow=False, font=dict(color=BEAR, size=10))

        if step == 2:
            fig.add_shape(type="line", x0=1, y0=104.0, x1=9.5, y1=104.0, line=dict(color="#94A3B8", width=1.2, dash="dot"))
            fig.add_annotation(x=2.2, y=104.35, text="50% 均衡點", showarrow=False, font=dict(color="#CBD5E1", size=10))
            fig.add_shape(type="rect", x0=2.6, y0=100.0, x1=9.5, y1=101.9, fillcolor=BLUE_FILL, line=dict(color="#2962FF", width=1.6))
            fig.add_annotation(x=5.8, y=100.9, text="<b>1H Bullish OB 藍框 (折價區)</b>", showarrow=False, font=dict(color="#93C5FD", size=11))

        render_chart(fig, unlock_zoom)
        if step == 1:
            st.markdown("""
            <div class="tv-card"><b>Step 1｜HTF (1H) 確認大方向：</b><br>
            見到 1H 強勢向上突破前高（BOS），確認今日大方向（Daily Bias）<b>只做多、唔做空</b>，並先畫好上方前一日高點 PDH ($108) 做最終目標。</div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class="tv-card"><b>Step 2｜HTF (1H) 畫出埋伏區 & 等回調：</b><br>
            喺 50% 折價區以下框出未回踩過嘅 <b>1H Bullish OB 藍框 ($100–$101.9)</b> 並設 Price Alert。價位未入藍框前唔落單；而家第 9 支 K 線終於回踩入藍框，準備切落 15M！</div>
            """, unsafe_allow_html=True)

    elif step in (3, 4):
        mtf_c = [
            (1, 103.0, 103.2, 101.8, 102.0),
            (2, 102.0, 102.2, 100.9, 101.2),
            (3, 101.2, 102.1, 101.1, 101.9),
            (4, 101.9, 102.0, 100.92, 101.3),
            (5, 101.3, 101.8, 101.1, 101.6),
        ]
        if step == 4:
            mtf_c.extend([
                (6, 101.6, 101.7, 100.25, 101.45),
                (7, 101.45, 102.4, 101.35, 102.3),
            ])
        fig = make_candle_fig(mtf_c, f"Step {step}｜MTF (15M 圖)：藍框內等掃流動性", unlock_zoom=unlock_zoom)
        fig.add_shape(type="rect", x0=0.5, y0=100.0, x1=7.5, y1=101.9, fillcolor=BLUE_FILL, line=dict(color="#2962FF", width=1.2))
        fig.add_annotation(x=1.8, y=100.3, text="1H OB 藍框區間", showarrow=False, font=dict(color="#93C5FD", size=10))
        fig.add_shape(type="line", x0=1.5, y0=100.9, x1=6.5, y1=100.9, line=dict(color=BEAR, width=1.6, dash="dash"))
        fig.add_annotation(x=3.2, y=100.65, text="SSL 雙底止損池 ($100.9)", showarrow=False, font=dict(color=BEAR, size=10))

        if step == 4:
            fig.add_annotation(
                x=6, y=100.25, text="<b>Liquidity Sweep! 掃完即縮</b>", showarrow=True,
                arrowhead=2, arrowcolor="#F59E0B", ax=-15, ay=30,
                bgcolor="#F59E0B", font=dict(color="#000", size=10), borderpad=3,
            )
        render_chart(fig, unlock_zoom)
        if step == 3:
            st.markdown("""
            <div class="tv-card"><b>Step 3｜MTF (15M) 搵出散戶止損池：</b><br>
            價格入咗 1H 藍框後喺 $100.9 形成明顯嘅<b>雙底（Equal Lows / SSL）</b>。散戶會喺呢度衝入去撈底並把止損擺喺 $100.9 下方——我哋唔急，等大戶先掃佢哋一鑊！</div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class="tv-card"><b>Step 4｜MTF (15M) 確認掃流動性（Sweep）：</b><br>
            第 6 支 K 線急速插穿 $100.9 去到 $100.25，食晒散戶止損單後<b>迅速收回並留低長下影線</b>！大戶已經吸夠籌碼，即刻切落 1M/5M 等入場確認。</div>
            """, unsafe_allow_html=True)

    else:
        ltf_c = [
            (1, 101.6, 101.7, 100.9, 101.1),
            (2, 101.1, 101.2, 100.25, 100.6),
            (3, 100.6, 101.5, 100.55, 101.4),
            (4, 101.4, 102.7, 101.35, 102.5),
            (5, 102.5, 103.2, 102.2, 102.9),
        ]
        if step == 6:
            ltf_c.extend([
                (6, 102.9, 103.0, 101.9, 102.1),
                (7, 102.1, 102.2, 101.45, 102.0),
                (8, 102.0, 103.8, 101.9, 103.6),
                (9, 103.6, 105.0, 103.4, 104.8),
                (10, 104.8, 107.6, 104.6, 107.3),
            ])
        fig = make_candle_fig(ltf_c, f"Step {step}｜LTF (1M/5M 圖)：CHoCH 確認、掛單與止損止盈", unlock_zoom=unlock_zoom)
        fig.add_shape(type="line", x0=1, y0=101.7, x1=4.5, y1=101.7, line=dict(color=BULL, width=1.6, dash="dash"))
        fig.add_annotation(x=2.6, y=102.05, text="<b>CHoCH 實體突破</b>", showarrow=False, font=dict(color=BULL, size=10))
        fig.add_shape(type="rect", x0=3.5, y0=101.5, x1=8.0, y1=102.2, fillcolor=YELLOW_FILL, line=dict(color="#F59E0B", width=1.3))
        fig.add_annotation(x=5.6, y=101.85, text="Entry FVG", showarrow=False, font=dict(color="#FCD34D", size=10))

        if step == 6:
            fig.add_shape(type="rect", x0=7.0, y0=100.15, x1=10.4, y1=101.8, fillcolor=RED_FILL, line=dict(color=BEAR, width=1.2))
            fig.add_shape(type="rect", x0=7.0, y0=101.8, x1=10.4, y1=107.6, fillcolor=GREEN_FILL, line=dict(color=BULL, width=1.2))
            fig.add_shape(type="line", x0=7.0, y0=105.1, x1=10.4, y1=105.1, line=dict(color="#6EE7B7", width=1.2, dash="dot"))
            fig.add_annotation(x=8.7, y=101.8, text="Entry $101.80", showarrow=False, font=dict(color="#FFF", size=10), bgcolor="#2962FF")
            fig.add_annotation(x=8.7, y=100.55, text="SL $100.15 (低點下方)", showarrow=False, font=dict(color="#FCA5A5", size=10))
            fig.add_annotation(x=8.7, y=105.45, text="TP1 (1:2 平一半+保本)", showarrow=False, font=dict(color="#6EE7B7", size=10))
            fig.add_annotation(x=8.7, y=107.2, text="TP2 (1:3.5 目標)", showarrow=False, font=dict(color="#FFF", size=10), bgcolor=BULL)

        render_chart(fig, unlock_zoom)
        if step == 5:
            st.markdown("""
            <div class="tv-card"><b>Step 5｜LTF (1M/5M) 等 CHoCH + 留低 FVG：</b><br>
            掃完最低點（$100.25）之後，第 4 支大陽燭以<b>實體收穿前高 $101.7（CHoCH）</b>，同時中間留低一個靚 <b>Entry FVG</b>。唔好高追，喺 FVG 掛限價單（Limit Order）等佢返嚟接你！</div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class="tv-card"><b>Step 6｜精準上車、嚴守 SL 同分批止盈：</b><br>
            • <b>Entry</b>：回踩 FVG ($101.80) 自動成交。<br>
            • <b>SL</b>：放 Sweep 最低點下方 ($100.15)。<br>
            • <b>TP1 (1:2)</b>：到 $105.10 平倉 50% 袋錢，並將剩餘倉位 SL 移去 $101.80 保本。<br>
            • <b>TP2 (1:3.5)</b>：餘下 50% 順勢衝向大目標 PDH！</div>
            """, unsafe_allow_html=True)

# ==========================================
# TAB 3: TSLA 實盤復盤
# ==========================================
with tab3:
    tsla_view = st.radio(
        "選擇 TSLA 視角：",
        ["1H 大方向", "15M 關鍵位 & 夜盤", "1M 琴日入場復盤", "開市劇本 A / B"],
        horizontal=True,
    )

    if tsla_view == "1H 大方向":
        t_1h = [
            ("Nov 24", 374, 393.5, 372, 391),
            ("Nov 25", 391, 392, 376, 383),
            ("Nov 26", 383, 384, 358, 363),
            ("Nov 27", 363, 383, 362, 381),
            ("Nov 28", 381, 401, 380, 399),
            ("Nov 30a", 399, 416.5, 398, 406),
            ("Nov 30b", 406, 414.5, 404.5, 413),
            ("Dec 1a", 413, 421, 411.2, 419.5),
            ("Dec 1b", 419.5, 425.5, 418.8, 424.8),
        ]
        fig = make_candle_fig(t_1h, "TSLA 1H：強勢雙 BOS（只做多，唔摸頂）", unlock_zoom=unlock_zoom)
        fig.add_shape(type="line", x0="Nov 24", y0=393.5, x1="Nov 28", y1=393.5, line=dict(color=BULL, width=1.5, dash="dash"))
        fig.add_annotation(x="Nov 26", y=396, text="BOS ($393)", showarrow=False, font=dict(color=BULL, size=10))
        fig.add_shape(type="line", x0="Nov 30a", y0=416.5, x1="Dec 1a", y1=416.5, line=dict(color=BULL, width=1.5, dash="dash"))
        fig.add_annotation(x="Nov 30b", y=419, text="BOS ($416.5)", showarrow=False, font=dict(color=BULL, size=10))
        fig.add_shape(type="rect", x0="Nov 30a", y0=404, x1="Dec 1b", y1=412, fillcolor=BLUE_FILL, line=dict(color="#2962FF", width=1.4))
        fig.add_annotation(x="Dec 1a", y=408, text="<b>1H Bullish OB ($404–$412)</b>", showarrow=False, font=dict(color="#93C5FD", size=10))
        fig.add_shape(type="line", x0="Nov 30b", y0=425.5, x1="Dec 1b", y1=425.5, line=dict(color=BEAR, width=1.4, dash="dot"))
        fig.add_annotation(x="Dec 1a", y=428, text="PDH / BSL ($425.50)", showarrow=False, font=dict(color=BEAR, size=10))
        render_chart(fig, unlock_zoom)
        st.info("📌 **1H 結論**：連續兩個向上 BOS，結構極強。$404–$412 係大級別最強嘅 50% 折價需求區（藍框）。")

    elif tsla_view == "15M 關鍵位 & 夜盤":
        t_15m = [
            ("30日尾", 412.5, 414.5, 412.0, 413.5),
            ("開市掃", 413.5, 414.0, 411.2, 413.8),
            ("急升1", 413.8, 418.8, 413.6, 418.2),
            ("回踩", 418.2, 420.5, 417.5, 419.8),
            ("急升2", 419.8, 425.4, 419.5, 424.6),
            ("午盤1", 424.6, 424.9, 421.6, 422.4),
            ("午盤2", 422.4, 423.8, 421.5, 422.2),
            ("尾市", 422.2, 425.38, 422.0, 424.8),
            ("夜盤", 424.8, 424.8, 419.0, 419.16),
        ]
        fig = make_candle_fig(t_15m, "TSLA 15M：EQH ($425.4) / SSL ($421.5) / 黃框 ($416–$419.5)", unlock_zoom=unlock_zoom)
        fig.add_shape(type="line", x0="急升2", y0=425.4, x1="夜盤", y1=425.4, line=dict(color=BEAR, width=1.5, dash="dash"))
        fig.add_annotation(x="午盤2", y=426.3, text="BSL / 雙頂 EQH ($425.40)", showarrow=False, font=dict(color=BEAR, size=10))
        fig.add_shape(type="line", x0="午盤1", y0=421.5, x1="夜盤", y1=421.5, line=dict(color="#F59E0B", width=1.4, dash="dot"))
        fig.add_annotation(x="午盤2", y=420.7, text="SSL ($421.50 已於夜盤跌穿)", showarrow=False, font=dict(color="#FCD34D", size=10))
        fig.add_shape(type="rect", x0="急升1", y0=416.0, x1="夜盤", y1=419.5, fillcolor=YELLOW_FILL, line=dict(color="#F59E0B", width=1.4))
        fig.add_annotation(x="午盤1", y=417.6, text="<b>15M FVG / OB ($416–$419.5)</b>", showarrow=False, font=dict(color="#FCD34D", size=10))
        fig.add_shape(type="line", x0="30日尾", y0=419.16, x1="夜盤", y1=419.16, line=dict(color="#A855F7", width=1.6, dash="dash"))
        fig.add_annotation(x="開市掃", y=419.8, text="Overnight $419.16", showarrow=False, font=dict(color="#D8B4FE", size=10))
        render_chart(fig, unlock_zoom)
        st.warning("🟣 **留意夜盤價 $419.16**：夜盤已經提前跌穿 $421.50（掃走午盤雙底止損），啱啱落入 $416–$419.50 嘅 15M 接貨黃框！")

    elif tsla_view == "1M 琴日入場復盤":
        t_1m = [
            ("20:00", 413.2, 414.0, 412.6, 413.4),
            ("09:30", 413.4, 413.6, 411.2, 412.8),
            ("09:38", 412.8, 417.5, 412.6, 417.2),
            ("09:45", 417.2, 420.8, 416.8, 420.2),
            ("10:05", 420.2, 420.5, 418.7, 419.0),
            ("10:20", 419.0, 422.4, 418.8, 422.0),
            ("10:45", 422.0, 425.4, 421.6, 424.9),
        ]
        fig = make_candle_fig(t_1m, "TSLA 1M 復盤：Entry $419.00｜SL $416.50｜TP $425.40 (1:2.56)", unlock_zoom=unlock_zoom)
        fig.add_annotation(x="09:30", y=411.2, text="<b>1. SSL Sweep ($411.2)</b>", showarrow=True, arrowhead=2, arrowcolor=BEAR, ax=15, ay=24, bgcolor=BEAR, font=dict(color="#FFF", size=10))
        fig.add_shape(type="line", x0="20:00", y0=416.8, x1="09:45", y1=416.8, line=dict(color=BULL, width=1.4, dash="dash"))
        fig.add_annotation(x="09:38", y=417.7, text="2. BOS/CHoCH", showarrow=False, font=dict(color=BULL, size=10))
        fig.add_shape(type="rect", x0="10:05", y0=416.5, x1="10:45", y1=419.0, fillcolor=RED_FILL, line=dict(color=BEAR, width=1.2))
        fig.add_shape(type="rect", x0="10:05", y0=419.0, x1="10:45", y1=425.4, fillcolor=GREEN_FILL, line=dict(color=BULL, width=1.2))
        fig.add_annotation(x="10:20", y=419.0, text="Entry $419.00", showarrow=False, bgcolor="#2962FF", font=dict(color="#FFF", size=10))
        fig.add_annotation(x="10:20", y=417.1, text="SL $416.50 (-$2.50)", showarrow=False, font=dict(color="#FCA5A5", size=10))
        fig.add_annotation(x="10:20", y=424.6, text="TP $425.40 (+$6.40 · 1:2.56)", showarrow=False, bgcolor=BULL, font=dict(color="#FFF", size=10))
        render_chart(fig, unlock_zoom)
        st.success("💰 **實戰計數**：$10,000 本金冒 1% 風險 ($100)，止損距離 $2.50 → 買 **40 股**。打中 TP ($425.40) 淨賺 **+$256 USD (+2.56%)**。")

    else:
        plan = st.radio("切換開市後劇本預演：", ["🟢 劇本 A：守穩 $416–$419.50 淺回調即升", "🔵 劇本 B：跌穿 $416 深回調入 $405–$412 藍框"], horizontal=False)
        if "劇本 A" in plan:
            st.markdown("""
            <div class="tv-card">
                <span class="tv-badge-bull">劇本 A｜淺回調做多</span><br><br>
                1️⃣ <b>開市頭 15 分鐘（HKT 22:30–22:45）</b>：只睇唔做，觀察價格喺 <b>$416–$419.50 黃框</b>內有冇出現掃低點（下影線收回）。<br>
                2️⃣ <b>確認訊號</b>：切落 1M/5M，必須見到強勢大陽燭<b>實體突破小高點（CHoCH）+ 留 FVG</b>。<br>
                3️⃣ <b>執行</b>：回踩 FVG 掛多單；<b>SL</b> 放開市最低點下方；<b>TP1</b> 睇 <b>$425.40（PDH/EQH）</b>，<b>TP2</b> 搏突破延伸。
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class="tv-card">
                <span class="tv-badge-warn">劇本 B｜唔接飛刀，等深回調折價區</span><br><br>
                1️⃣ 如果開市後大陰燭<b>直接實體跌穿 $416</b>，即代表 15M 黃框失效——<b>千祈唔好溝貨或撈底！</b><br>
                2️⃣ 耐心等價格跌落大級別 <b>1H OB 藍框 ($405–$412)</b>。<br>
                3️⃣ 等藍框內掃完前低、喺 <b>5M 出現實體 CHoCH + FVG</b> 先入場做多，呢種深回調單盈虧比往往有 <b>1:3 以上</b>。
            </div>
            """, unsafe_allow_html=True)

# ==========================================
# TAB 4: 風控計算機 + 5秒檢查表 + Killzones
# ==========================================
with tab4:
    st.markdown("#### 🧮 SMC 倉位與盈虧比計算機")
    p1, p2 = st.columns(2)
    if p1.button("⚡ 套用 TSLA 案例 ($419)", use_container_width=True):
        st.session_state.calc_cap = 10000.0
        st.session_state.calc_risk = 1.0
        st.session_state.calc_entry = 419.0
        st.session_state.calc_sl = 416.5
        st.session_state.calc_tp = 425.4
    if p2.button("📘 套用 $100 示範案例", use_container_width=True):
        st.session_state.calc_cap = 10000.0
        st.session_state.calc_risk = 1.0
        st.session_state.calc_entry = 100.5
        st.session_state.calc_sl = 100.0
        st.session_state.calc_tp = 102.25

    c1, c2 = st.columns(2)
    cap = c1.number_input("總本金 (USD)", min_value=100.0, value=st.session_state.get("calc_cap", 10000.0), step=500.0)
    risk_pct = c2.number_input("單筆最大風險 (%)", min_value=0.1, max_value=5.0, value=st.session_state.get("calc_risk", 1.0), step=0.25)

    c3, c4, c5 = st.columns(3)
    entry = c3.number_input("入場價 Entry", min_value=0.01, value=st.session_state.get("calc_entry", 419.0), step=0.5, format="%.2f")
    sl = c4.number_input("止損價 SL", min_value=0.01, value=st.session_state.get("calc_sl", 416.5), step=0.5, format="%.2f")
    tp = c5.number_input("止盈價 TP", min_value=0.01, value=st.session_state.get("calc_tp", 425.4), step=0.5, format="%.2f")

    risk_per_share = abs(entry - sl)
    reward_per_share = abs(tp - entry)
    max_loss_usd = cap * (risk_pct / 100.0)

    if risk_per_share == 0:
        st.error("入場價同止損價唔可以一樣！")
    else:
        direction = "做多 (Long)" if entry > sl else "做空 (Short)"
        valid_tp = (tp > entry) if entry > sl else (tp < entry)
        shares = int(max_loss_usd // risk_per_share)
        rr = reward_per_share / risk_per_share if valid_tp else 0.0
        est_profit = shares * reward_per_share if valid_tp else 0.0
        position_val = shares * entry

        m1, m2, m3 = st.columns(3)
        m1.metric("建議買入股數", f"{shares} 股", f"{direction}")
        m2.metric("盈虧比 (R:R)", f"1 : {rr:.2f}", "✅ 達標" if rr >= 2.0 else "⚠️ 偏低 (<1:2)")
        m3.metric("打中 TP 淨賺", f"+${est_profit:,.1f}", f"最大蝕 -${max_loss_usd:,.0f}")
        st.caption(f"總倉位價值：${position_val:,.1f} USD｜每股止損距離：${risk_per_share:.2f}")

    st.divider()
    st.markdown("#### ✅ 落單前 5 秒 Check-list")
    ck1 = st.checkbox("1. 順大勢：做嘅方向同 1H 結構一致")
    ck2 = st.checkbox("2. 到關鍵位：價格已進入 50% 折價區 (做多) 嘅 OB / FVG")
    ck3 = st.checkbox("3. 掃咗流動性：入場前有明顯掃穿雙底 / 盤前低點")
    ck4 = st.checkbox("4. 有確認訊號：1M / 5M 已出現帶 FVG 嘅實體 CHoCH")
    ck5 = st.checkbox("5. 盈虧比夠靚：計完 SL 到 TP 至少有 1:2 或以上")

    score = sum([ck1, ck2, ck3, ck4, ck5])
    if score == 5:
        st.success("🚀 **5/5 條件全齊！可以嚴格按計劃掛 Limit 單並即刻擺好 SL！**")
    else:
        st.warning(f"🛑 **目前只符合 {score}/5 項條件**：未齊晒唔好衝動落單，忍手就係贏錢第一步。")

    st.divider()
    st.markdown("#### 🕒 香港時間（HKT）黃金時段 Killzones")
    season = st.radio("選擇美股時令：", ["❄️ 冬令時間（11月–3月）", "☀️ 夏令時間（3月–11月）"], horizontal=True)
    if "冬令" in season:
        st.markdown("""
        | 時段 | 香港時間 (HKT) | 實戰策略 |
        | :--- | :--- | :--- |
        | **開市掃盤期** | **22:30 – 22:45** | 假突破最多，**只睇唔做**，等掃盤前高低點 |
        | **紐約黃金時段** | **22:45 – 00:30** | **流動性最強**，最易出標準 SMC Setup |
        | **倫敦盤 (外匯/黃金)** | **16:00 – 19:00** | 專掃亞洲盤高低點，捉第一波反轉 |
        """)
    else:
        st.markdown("""
        | 時段 | 香港時間 (HKT) | 實戰策略 |
        | :--- | :--- | :--- |
        | **開市掃盤期** | **21:30 – 21:45** | 假突破最多，**只睇唔做**，等掃盤前高低點 |
        | **紐約黃金時段** | **21:45 – 23:30** | **流動性最強**，最易出標準 SMC Setup |
        | **倫敦盤 (外匯/黃金)** | **15:00 – 18:00** | 專掃亞洲盤高低點，捉第一波反轉 |
        """)

# ==========================================
# TAB 5: 實戰互動測驗
# ==========================================
with tab5:
    st.markdown("#### 🎯 SMC 實戰小測驗（共 4 題）")

    q1 = st.radio(
        "Q1. 上升趨勢中，價格只係用「下影線」拮穿前一個 HL，收線時實體收返喺 HL 上方，呢一下屬於？",
        ["A. 真 CHoCH，即刻反手做空", "B. 流動性獵殺（Liquidity Sweep），唔算真轉勢", "C. Bearish BOS"],
        index=None,
    )
    if q1:
        if q1.startswith("B"):
            st.success("✅ 啱晒！BOS / CHoCH 必須睇「實體收線」；影線拮穿即縮多數係機構掃止損。")
        else:
            st.error("❌ 錯咗喇～淨係影線拮穿即縮係「掃流動性」，唔算真 CHoCH，亂做空好易變對手盤！")

    q2 = st.radio(
        "Q2. 以下邊一項「唔係」高勝率有效 Bullish OB 嘅必備條件？",
        ["A. 爆升後留低明顯 FVG 缺口", "B. 成功以實體突破前高（BOS / CHoCH）", "C. 價格已經喺呢個 OB 來回踩過 3 次以上"],
        index=None,
    )
    if q2:
        if q2.startswith("C"):
            st.success("✅ 啱晒！有效 OB 應該係「未曾回踩過（Unmitigated）」，踩過幾次代表大戶單已經消化晒，極易跌穿。")
        else:
            st.error("❌ 唔啱呀～FVG 同 BOS 係高勝率 OB 嘅核心條件；反而「已經踩過 3 次」代表佢已經失效！")

    q3 = st.radio(
        "Q3. 喺 1H 上升趨勢入面，起漲波段由 $100 升到 $110，按照 SMC 原則，你應該喺邊個區間搵做多 OB？",
        ["A. $105 以下（Discount 折價區）", "B. $105 – $109（Premium 溢價區）", "C. $110 以上追突破"],
        index=None,
    )
    if q3:
        if q3.startswith("A"):
            st.success("✅ 啱晒！做多永遠只喺 50% 以下嘅 Discount 折價區（越近 61.8%–79% OTE 越靚）搵機會。")
        else:
            st.error("❌ 錯咗～喺 50% 以上做多買得太貴，止損距離大又易俾人洗盤。")

    q4 = st.radio(
        "Q4. 你戶口有 $10,000 USD，嚴守單筆最大風險 1%（$100）。打算喺 $200 入場、$198 設止損，應該買幾多股？",
        ["A. 20 股", "B. 50 股", "C. 100 股"],
        index=None,
    )
    if q4:
        if q4.startswith("B"):
            st.success("✅ 完全正確！止損距離 = $200 - $198 = $2；股數 = $100 ÷ $2 = 50 股。")
        else:
            st.error("❌ 計錯咗少少～記住公式：最大虧損 ($100) ÷ 每股止損距離 ($2) = 50 股。")
