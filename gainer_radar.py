import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

st.set_page_config(
    page_title="Pre-Market Top Gainer Radar", page_icon="📈", layout="wide"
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
    """Downloads 1-year daily OHLCV data for Nifty 50 and selected tickers."""
    all_symbols = list(set(["^NSEI"] + tickers))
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


# --- SIDEBAR CONTROLS ---
st.sidebar.header("⚙️ Scanner Configuration")
custom_input = st.sidebar.text_area(
    "NSE Tickers (comma-separated, append .NS)",
    value=", ".join(DEFAULT_WATCHLIST),
    height=130,
)
tickers = [t.strip().upper() for t in custom_input.split(",") if t.strip()]

st.sidebar.subheader("Parameter Weights")
w_rebound = st.sidebar.slider("1. Technical Rebound Weight", 0, 50, 30)
w_index = st.sidebar.slider("2. Index Tailwind Weight", 0, 50, 20)
w_news = st.sidebar.slider("3. News / Deal Catalyst Weight", 0, 50, 25)
w_vol = st.sidebar.slider("4. Volume Spike Weight", 0, 50, 15)
w_val = st.sidebar.slider("5. Value / 52W Support Weight", 0, 50, 10)

scan_news = st.sidebar.checkbox(
    "Fetch Live News Catalysts (RSS)", value=True
)
run_btn = st.sidebar.button("🚀 Run Pre-Market Scan", type="primary")

# --- MAIN HEADER ---
st.title("📈 Pre-Market Top Gainer Radar (NSE)")
st.caption(
    "Ranks tomorrow's potential movers using Technical Rebounds, FII/Index Trend, Deal News, Volume Spikes & Value Proximity."
)

if run_btn or "scan_results" not in st.session_state:
    with st.spinner("Analyzing price action, RSI, volume, and news catalysts..."):
        raw_data = fetch_market_data(tickers)

        # Evaluate Nifty 50 Index Tailwind
        nifty_bullish = False
        nifty_change = 0.0
        try:
            nifty_df = raw_data["^NSEI"].dropna()
            nifty_close = float(nifty_df["Close"].iloc[-1])
            nifty_prev = float(nifty_df["Close"].iloc[-2])
            nifty_dma20 = float(nifty_df["Close"].rolling(20).mean().iloc[-1])
            nifty_change = ((nifty_close - nifty_prev) / nifty_prev) * 100
            nifty_bullish = nifty_close >= nifty_dma20 or nifty_change > 0
        except Exception:
            pass

        rows = []
        news_cache = {}

        for sym in tickers:
            try:
                df = raw_data[sym].dropna()
                if len(df) < 25:
                    continue

                close = df["Close"]
                vol = df["Volume"]

                last_close = float(close.iloc[-1])
                prev_close = float(close.iloc[-2])
                pct_change = ((last_close - prev_close) / prev_close) * 100

                rsi_14 = compute_rsi(close, 14)
                dma_20 = float(close.rolling(20).mean().iloc[-1])
                low_52w = float(close.min())

                avg_vol_20 = float(vol.rolling(20).mean().iloc[-1])
                last_vol = float(vol.iloc[-1])
                vol_ratio = (last_vol / avg_vol_20) if avg_vol_20 > 0 else 1.0

                dist_52w_low = ((last_close - low_52w) / low_52w) * 100
                dist_dma20 = ((last_close - dma_20) / dma_20) * 100

                # 1. Technical Rebound Score (oversold + recent pullback)
                rebound_raw = 0.0
                if -6.5 <= pct_change <= -0.8:
                    rebound_raw += 0.6
                if rsi_14 < 42:
                    rebound_raw += 0.4
                elif rsi_14 < 50:
                    rebound_raw += 0.2
                s_rebound = rebound_raw * w_rebound

                # 2. Index Tailwind Score
                s_index = (1.0 if nifty_bullish else 0.4) * w_index

                # 3. News / Deal Catalyst Score
                clean_name = sym.replace(".NS", "")
                if scan_news:
                    headlines, hits = fetch_news_catalysts(clean_name)
                    news_cache[sym] = headlines
                    news_raw = min(hits / 2.0, 1.0)
                else:
                    news_cache[sym] = []
                    news_raw = 0.0
                s_news = news_raw * w_news

                # 4. Volume Spike Score
                vol_raw = min(max((vol_ratio - 0.8) / 1.2, 0.0), 1.0)
                s_vol = vol_raw * w_vol

                # 5. Value / Support Proximity Score
                val_raw = 0.0
                if dist_52w_low <= 15.0:
                    val_raw += 0.5
                if -3.0 <= dist_dma20 <= 2.0:
                    val_raw += 0.5
                s_val = val_raw * w_val

                total_weight = max(w_rebound + w_index + w_news + w_vol + w_val, 1)
                final_score = round(
                    ((s_rebound + s_index + s_news + s_vol + s_val) / total_weight)
                    * 100,
                    1,
                )

                # Primary Signal Tag
                triggers = []
                if s_news >= w_news * 0.5 and w_news > 0:
                    triggers.append("📰 Deal/News Catalyst")
                if s_rebound >= w_rebound * 0.6:
                    triggers.append("🔄 Oversold Bounce")
                if vol_ratio >= 1.3:
                    triggers.append(f"📊 {vol_ratio:.1f}x Vol")
                if dist_52w_low <= 12.0:
                    triggers.append("💎 Near 52W Low")

                rows.append(
                    {
                        "Symbol": clean_name,
                        "Ticker": sym,
                        "Readiness Score": final_score,
                        "Last Close (₹)": round(last_close, 2),
                        "Today %": round(pct_change, 2),
                        "14D RSI": round(rsi_14, 1),
                        "Vol Ratio": round(vol_ratio, 2),
                        "vs 52W Low (%)": round(dist_52w_low, 1),
                        "Key Triggers": " | ".join(triggers) if triggers else "Index Beta",
                    }
                )
            except Exception:
                continue

        results_df = pd.DataFrame(rows).sort_values(
            by="Readiness Score", ascending=False
        )
        st.session_state["scan_results"] = results_df
        st.session_state["news_cache"] = news_cache
        st.session_state["nifty_change"] = nifty_change

results_df = st.session_state["scan_results"]
news_cache = st.session_state["news_cache"]
nifty_change = st.session_state["nifty_change"]

# --- TOP KPI METRICS ---
if not results_df.empty:
    top_pick = results_df.iloc[0]
    most_oversold = results_df.sort_values("14D RSI").iloc[0]

    c1, c2, c3 = st.columns(3)
    c1.metric(
        "Nifty 50 Trend",
        f"{nifty_change:+.2f}%",
        "Bullish Tailwind" if nifty_change >= 0 else "Cautious Open",
    )
    c2.metric(
        "Top Ranked Setup",
        f"{top_pick['Symbol']} ({top_pick['Readiness Score']}/100)",
        top_pick["Key Triggers"],
    )
    c3.metric(
        "Lowest RSI (Rebound Watch)",
        f"{most_oversold['Symbol']} (RSI {most_oversold['14D RSI']})",
        f"Today: {most_oversold['Today %']:+.2f}%",
    )

    st.divider()

    # --- RANKED TABLE ---
    st.subheader("🏆 Ranked Watchlist for Tomorrow's Open")
    display_cols = [
        "Symbol",
        "Readiness Score",
        "Last Close (₹)",
        "Today %",
        "14D RSI",
        "Vol Ratio",
        "vs 52W Low (%)",
        "Key Triggers",
    ]
    st.dataframe(
        results_df[display_cols],
        use_container_width=True,
        hide_index=True,
    )

    # --- DRILL-DOWN INSPECTOR ---
    st.divider()
    st.subheader("🔍 Stock Catalyst & Price Chart Inspector")
    selected_sym = st.selectbox(
        "Select a stock to inspect news headlines and 3-month trend:",
        options=results_df["Ticker"].tolist(),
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
        st.markdown(f"**Latest Headlines for {selected_sym.replace('.NS', '')}**")
        headlines = news_cache.get(selected_sym, [])
        if headlines:
            for title, date_str in headlines:
                st.markdown(f"- **{title}** *({date_str})*")
        else:
            st.info("No recent RSS headlines found or news scanning is disabled.")
else:
    st.warning("No valid stock data retrieved. Check your internet connection or ticker symbols.")
