import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

st.set_page_config(
    page_title="Pre-Market Top Gainer Radar v2", page_icon="📈", layout="wide"
)

DEFAULT_WATCHLIST = [
    "FLUOROCHEM.NS",
    "CHENNPETRO.NS",
    "WOCKPHARMA.NS",
    "POONAWALLA.NS",
    "ABCAPITAL.NS",
    "SUNTV.NS",
    "TRENT.NS",
    "ACC.NS",
    "AMBUJACEM.NS",
    "RELIANCE.NS",
    "TCS.NS",
    "HDFCBANK.NS",
    "INFY.NS",
    "ICICIBANK.NS",
    "TATAMOTORS.NS",
    "BAJFINANCE.NS",
    "SUNPHARMA.NS",
    "LT.NS",
    "ADANIENT.NS",
    "ZOMATO.NS",
]

SECTOR_MAP = {
    "HDFCBANK.NS": ("Nifty Bank", "^NSEBANK"),
    "ICICIBANK.NS": ("Nifty Bank", "^NSEBANK"),
    "SBIN.NS": ("Nifty Bank", "^NSEBANK"),
    "KOTAKBANK.NS": ("Nifty Bank", "^NSEBANK"),
    "AXISBANK.NS": ("Nifty Bank", "^NSEBANK"),
    "BAJFINANCE.NS": ("Fin Services", "^NSEBANK"),
    "POONAWALLA.NS": ("Fin Services", "^NSEBANK"),
    "ABCAPITAL.NS": ("Fin Services", "^NSEBANK"),
    "TCS.NS": ("Nifty IT", "^CNXIT"),
    "INFY.NS": ("Nifty IT", "^CNXIT"),
    "WIPRO.NS": ("Nifty IT", "^CNXIT"),
    "HCLTECH.NS": ("Nifty IT", "^CNXIT"),
    "TECHM.NS": ("Nifty IT", "^CNXIT"),
    "SUNPHARMA.NS": ("Nifty Pharma", "^CNXPHARMA"),
    "WOCKPHARMA.NS": ("Nifty Pharma", "^CNXPHARMA"),
    "CIPLA.NS": ("Nifty Pharma", "^CNXPHARMA"),
    "DRREDDY.NS": ("Nifty Pharma", "^CNXPHARMA"),
    "TATAMOTORS.NS": ("Nifty Auto", "^CNXAUTO"),
    "MARUTI.NS": ("Nifty Auto", "^CNXAUTO"),
    "M&M.NS": ("Nifty Auto", "^CNXAUTO"),
    "RELIANCE.NS": ("Nifty Energy", "^CNXENERGY"),
    "CHENNPETRO.NS": ("Nifty Energy", "^CNXENERGY"),
    "ONGC.NS": ("Nifty Energy", "^CNXENERGY"),
    "NTPC.NS": ("Nifty Energy", "^CNXENERGY"),
    "TATASTEEL.NS": ("Nifty Metal", "^CNXMETAL"),
    "HINDALCO.NS": ("Nifty Metal", "^CNXMETAL"),
    "JSWSTEEL.NS": ("Nifty Metal", "^CNXMETAL"),
    "ITC.NS": ("Nifty FMCG", "^CNXFMCG"),
    "HINDUNILVR.NS": ("Nifty FMCG", "^CNXFMCG"),
}

ALL_SECTOR_INDICES = ["^NSEI", "^NSEBANK", "^CNXIT", "^CNXPHARMA", "^CNXAUTO", "^CNXENERGY", "^CNXMETAL", "^CNXFMCG"]
US_INDICES = ["^GSPC", "^IXIC"]

CATALYST_KEYWORDS = [
    "acqui",
    "merger",
    "order",
    "approv",
    "profit",
    "launch",
    "stake",
    "refinanc",
    "contract",
    "dividend",
    "invest",
    "capex",
    "wins",
    "deal",
]


@st.cache_data(ttl=900)
def fetch_news_catalysts(company_query: str):
    """Fetches recent India business news headlines via Google News RSS."""
    headlines = []
    catalyst_hits = 0
    try:
        query = urllib.parse.quote(f"{company_query} NSE stock")
        url = f"https://news.google.com/rss/search?q={query}&hl=en-IN&gl=IN&ceid=IN:en"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            xml_data = resp.read()
        root = ET.fromstring(xml_data)
        for item in root.findall(".//item")[:5]:
            title = item.find("title").text or ""
            pub_date = item.find("pubDate").text or ""
            headlines.append((title, pub_date[:16]))
            if any(kw in title.lower() for kw in CATALYST_KEYWORDS):
                catalyst_hits += 1
    except Exception:
        pass
    return headlines, catalyst_hits


@st.cache_data(ttl=600)
def fetch_market_data(tickers: list):
    """Downloads 1-year daily OHLCV data for indices, US cues, and selected tickers."""
    all_symbols = list(set(ALL_SECTOR_INDICES + US_INDICES + tickers))
    data = yf.download(
        all_symbols, period="1y", group_by="ticker", progress=False, threads=True
    )
    return data


def compute_rsi(series: pd.Series, period: int = 14) -> float:
    delta = series.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return float(rsi.iloc[-1]) if not pd.isna(rsi.iloc[-1]) else 50.0


def get_index_stats(raw_data, symbol: str):
    try:
        df = raw_data[symbol].dropna()
        if len(df) < 20:
            return False, 0.0
        c_last = float(df["Close"].iloc[-1])
        c_prev = float(df["Close"].iloc[-2])
        dma20 = float(df["Close"].rolling(20).mean().iloc[-1])
        chg = ((c_last - c_prev) / c_prev) * 100
        return (c_last >= dma20 or chg > 0.15), round(chg, 2)
    except Exception:
        return False, 0.0


def suggest_trade_timing(has_news: bool, close_pos: float, is_oversold: bool, vol_ratio: float):
    """Determines probable intraday buy/sell windows (IST) based on setup archetype."""
    if has_news and close_pos >= 0.70:
        return (
            "9:15–9:30 AM (After 5-min ORB)",
            "10:30–11:30 AM (Morning peak)",
        )
    elif close_pos >= 0.80 and vol_ratio >= 1.2:
        return (
            "9:20–9:45 AM (Pullback to VWAP)",
            "2:15–3:10 PM (Trend continuation)",
        )
    elif is_oversold:
        return (
            "9:45–10:30 AM (After dip stabilizes)",
            "2:30–3:15 PM (Short-covering wave)",
        )
    else:
        return (
            "10:00–10:45 AM (Post-open confirmation)",
            "2:45–3:15 PM (Pre-close exit)",
        )


# --- SIDEBAR CONTROLS ---
st.sidebar.header("⚙️ Scanner Configuration")
custom_input = st.sidebar.text_area(
    "NSE Tickers (comma-separated, append .NS)",
    value=", ".join(DEFAULT_WATCHLIST),
    height=120,
    help="Enter NSE stock symbols ending with .NS separated by commas.",
)
tickers = [t.strip().upper() for t in custom_input.split(",") if t.strip()]

st.sidebar.subheader("Parameter Weights (with Help)")
w_rebound = st.sidebar.slider(
    "1. Technical Rebound",
    0, 50, 20,
    help="Checks if a stock dropped recently into oversold territory (low RSI) and is due for a bounce back up.",
)
w_close_str = st.sidebar.slider(
    "2. Closing Strength (Near High)",
    0, 50, 15,
    help="Checks if the stock closed near the top of today's price range, showing buyers stayed in control until 3:30 PM.",
)
w_sector = st.sidebar.slider(
    "3. Sector Index Tailwind",
    0, 50, 15,
    help="Checks if the stock's specific industry index (like Nifty Bank, IT, or Pharma) is trending upward.",
)
w_news = st.sidebar.slider(
    "4. News / Deal Catalyst",
    0, 50, 20,
    help="Scans recent headlines for major company events like mergers, acquisitions, or big order wins.",
)
w_index = st.sidebar.slider(
    "5. Nifty 50 Index Tailwind",
    0, 50, 10,
    help="Checks if the overall Indian market (Nifty 50) is trending upward to help lift stocks.",
)
w_us = st.sidebar.slider(
    "6. Overnight US / Global Cues",
    0, 50, 10,
    help="Checks if US markets (S&P 500 & Nasdaq) closed green overnight, which often sparks morning gap-ups in India.",
)
w_vol = st.sidebar.slider(
    "7. Volume Spike",
    0, 50, 5,
    help="Checks if a stock traded much more heavily than its 20-day average, signaling strong buyer interest.",
)
w_val = st.sidebar.slider(
    "8. Value / 52W Support",
    0, 50, 5,
    help="Checks if the stock is resting near a major price floor (like its 52-week low) where bargain buyers step in.",
)

scan_news = st.sidebar.checkbox(
    "Fetch Live News Catalysts (RSS)", value=True
)
run_btn = st.sidebar.button("🚀 Run Pre-Market Scan", type="primary")

# --- MAIN HEADER ---
st.title("📈 Pre-Market Top Gainer Radar (v2)")
st.caption(
    "Ranks tomorrow's probable NSE movers across 8 technical, sector, global, and news parameters—with probable IST buy/sell windows."
)

if run_btn or "scan_results_v2" not in st.session_state:
    with st.spinner("Analyzing price action, closing strength, sector trends, US cues & news..."):
        raw_data = fetch_market_data(tickers)

        # Evaluate Nifty 50 & US Market Cues
        nifty_bullish, nifty_change = get_index_stats(raw_data, "^NSEI")
        sp500_bullish, sp500_change = get_index_stats(raw_data, "^GSPC")
        nasdaq_bullish, nasdaq_change = get_index_stats(raw_data, "^IXIC")
        us_bullish = sp500_bullish or nasdaq_bullish
        us_avg_chg = round((sp500_change + nasdaq_change) / 2, 2)

        # Precompute sector states
        sector_cache = {}
        for _, sec_sym in set(SECTOR_MAP.values()):
            sector_cache[sec_sym] = get_index_stats(raw_data, sec_sym)
        sector_cache["^NSEI"] = (nifty_bullish, nifty_change)

        rows = []
        news_cache = {}

        for sym in tickers:
            try:
                df = raw_data[sym].dropna()
                if len(df) < 25:
                    continue

                close = df["Close"]
                high = df["High"]
                low = df["Low"]
                vol = df["Volume"]

                last_close = float(close.iloc[-1])
                prev_close = float(close.iloc[-2])
                day_high = float(high.iloc[-1])
                day_low = float(low.iloc[-1])
                pct_change = ((last_close - prev_close) / prev_close) * 100

                # Closing Strength: 0.0 (closed at low) to 1.0 (closed at high)
                day_range = day_high - day_low
                close_pos = ((last_close - day_low) / day_range) if day_range > 0 else 0.5

                rsi_14 = compute_rsi(close, 14)
                dma_20 = float(close.rolling(20).mean().iloc[-1])
                low_52w = float(close.min())

                avg_vol_20 = float(vol.rolling(20).mean().iloc[-1])
                last_vol = float(vol.iloc[-1])
                vol_ratio = (last_vol / avg_vol_20) if avg_vol_20 > 0 else 1.0

                dist_52w_low = ((last_close - low_52w) / low_52w) * 100
                dist_dma20 = ((last_close - dma_20) / dma_20) * 100

                # 1. Technical Rebound Score
                rebound_raw = 0.0
                if -6.5 <= pct_change <= -0.8:
                    rebound_raw += 0.6
                if rsi_14 < 42:
                    rebound_raw += 0.4
                elif rsi_14 < 50:
                    rebound_raw += 0.2
                s_rebound = rebound_raw * w_rebound

                # 2. Closing Strength Score (Close Near High)
                close_str_raw = max((close_pos - 0.5) * 2.0, 0.0)
                s_close_str = close_str_raw * w_close_str

                # 3. Sector Index Tailwind Score
                sec_name, sec_sym = SECTOR_MAP.get(sym, ("Nifty 50", "^NSEI"))
                sec_bullish, sec_chg = sector_cache.get(sec_sym, (nifty_bullish, nifty_change))
                s_sector = (1.0 if sec_bullish else 0.35) * w_sector

                # 4. News / Deal Catalyst Score
                clean_name = sym.replace(".NS", "")
                if scan_news:
                    headlines, hits = fetch_news_catalysts(clean_name)
                    news_cache[sym] = headlines
                    news_raw = min(hits / 2.0, 1.0)
                else:
                    news_cache[sym] = []
                    news_raw = 0.0
                s_news = news_raw * w_news

                # 5. Nifty 50 Index Tailwind Score
                s_index = (1.0 if nifty_bullish else 0.4) * w_index

                # 6. Overnight US Cues Score (extra sensitivity for IT/Pharma/Metals)
                global_sensitive = sec_sym in ["^CNXIT", "^CNXPHARMA", "^CNXMETAL"]
                if us_bullish:
                    us_raw = 1.0 if global_sensitive else 0.85
                else:
                    us_raw = 0.25 if global_sensitive else 0.45
                s_us = us_raw * w_us

                # 7. Volume Spike Score
                vol_raw = min(max((vol_ratio - 0.8) / 1.2, 0.0), 1.0)
                s_vol = vol_raw * w_vol

                # 8. Value / Support Proximity Score
                val_raw = 0.0
                if dist_52w_low <= 15.0:
                    val_raw += 0.5
                if -3.0 <= dist_dma20 <= 2.0:
                    val_raw += 0.5
                s_val = val_raw * w_val

                total_weight = max(
                    w_rebound + w_close_str + w_sector + w_news + w_index + w_us + w_vol + w_val,
                    1,
                )
                final_score = round(
                    (
                        (s_rebound + s_close_str + s_sector + s_news + s_index + s_us + s_vol + s_val)
                        / total_weight
                    )
                    * 100,
                    1,
                )

                # Primary Signal Tags
                has_news_signal = s_news >= w_news * 0.5 and w_news > 0
                is_oversold_signal = s_rebound >= w_rebound * 0.6 and w_rebound > 0

                triggers = []
                if has_news_signal:
                    triggers.append("📰 Deal/News")
                if close_pos >= 0.80:
                    triggers.append(f"🔥 Closed {int(close_pos*100)}% High")
                if is_oversold_signal:
                    triggers.append("🔄 Oversold Bounce")
                if sec_bullish and sec_sym != "^NSEI":
                    triggers.append(f"📈 {sec_name} Up")
                if vol_ratio >= 1.3:
                    triggers.append(f"📊 {vol_ratio:.1f}x Vol")

                buy_win, sell_win = suggest_trade_timing(
                    has_news_signal, close_pos, is_oversold_signal, vol_ratio
                )

                rows.append(
                    {
                        "Symbol": clean_name,
                        "Ticker": sym,
                        "Sector": sec_name,
                        "Readiness Score": final_score,
                        "Probable Buy Time (IST)": buy_win,
                        "Probable Sell Time (IST)": sell_win,
                        "Last Close (₹)": round(last_close, 2),
                        "Today %": round(pct_change, 2),
                        "Close Strength %": int(round(close_pos * 100)),
                        "14D RSI": round(rsi_14, 1),
                        "Vol Ratio": round(vol_ratio, 2),
                        "Key Triggers": " | ".join(triggers) if triggers else "Index Beta",
                    }
                )
            except Exception:
                continue

        results_df = pd.DataFrame(rows).sort_values(
            by="Readiness Score", ascending=False
        ).reset_index(drop=True)
        results_df.insert(0, "Rank", range(1, len(results_df) + 1))

        st.session_state["scan_results_v2"] = results_df
        st.session_state["news_cache_v2"] = news_cache
        st.session_state["market_cues_v2"] = (nifty_change, us_avg_chg)

results_df = st.session_state["scan_results_v2"]
news_cache = st.session_state["news_cache_v2"]
nifty_change, us_avg_chg = st.session_state["market_cues_v2"]

# --- TOP KPI METRICS ---
if not results_df.empty:
    top_pick = results_df.iloc[0]

    c1, c2, c3 = st.columns(3)
    c1.metric(
        "Nifty 50 Trend",
        f"{nifty_change:+.2f}%",
        "Bullish Tailwind" if nifty_change >= 0 else "Cautious Open",
    )
    c2.metric(
        "Overnight US Cues (S&P/Nasdaq)",
        f"{us_avg_chg:+.2f}%",
        "Positive Gap Cue" if us_avg_chg >= 0 else "Soft Global Cue",
    )
    c3.metric(
        "#1 Ranked Setup",
        f"{top_pick['Symbol']} ({top_pick['Readiness Score']}/100)",
        f"Buy: {top_pick['Probable Buy Time (IST)'].split(' (')[0]}",
    )

    st.divider()

    # --- RANKED TABLE ---
    st.subheader("🏆 Ranked Watchlist & Probable Intraday Timing")
    st.caption(
        "Note: Probable Buy/Sell windows reflect typical NSE intraday liquidity patterns for each setup type and are for educational planning, not guaranteed trade signals."
    )
    display_cols = [
        "Rank",
        "Symbol",
        "Readiness Score",
        "Probable Buy Time (IST)",
        "Probable Sell Time (IST)",
        "Last Close (₹)",
        "Today %",
        "Close Strength %",
        "14D RSI",
        "Vol Ratio",
        "Key Triggers",
    ]
    st.dataframe(
        results_df[display_cols],
        use_container_width=True,
        hide_index=True,
    )

    # --- DRILL-DOWN INSPECTOR ---
    st.divider()
    st.subheader("🔍 Stock Catalyst, Timing & Price Chart Inspector")
    selected_sym = st.selectbox(
        "Select a ranked stock to inspect details:",
        options=results_df["Ticker"].tolist(),
        format_func=lambda x: f"#{int(results_df.loc[results_df['Ticker']==x, 'Rank'].values[0])} — {x.replace('.NS', '')}",
    )

    sel_row = results_df[results_df["Ticker"] == selected_sym].iloc[0]
    st.info(
        f"**Setup Plan for {sel_row['Symbol']} (Rank #{sel_row['Rank']} | Score: {sel_row['Readiness Score']}/100):** "
        f"Most Probable Entry: **{sel_row['Probable Buy Time (IST)']}**  |  "
        f"Most Probable Exit: **{sel_row['Probable Sell Time (IST)']}**"
    )

    col_chart, col_news = st.columns([3, 2])
    with col_chart:
        chart_df = yf.download(selected_sym, period="3mo", progress=False)
        if isinstance(chart_df.columns, pd.MultiIndex):
            chart_data = chart_df["Close"][selected_sym]
        else:
            chart_data = chart_df["Close"]
        st.line_chart(chart_data, height=280)

    with col_news:
        st.markdown(f"**Latest Headlines for {sel_row['Symbol']}**")
        headlines = news_cache.get(selected_sym, [])
        if headlines:
            for title, date_str in headlines:
                st.markdown(f"- **{title}** *({date_str})*")
        else:
            st.info("No recent RSS headlines found or news scanning is disabled.")
else:
    st.warning("No valid stock data retrieved. Check your internet connection or ticker symbols.")
