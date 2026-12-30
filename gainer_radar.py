from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

st.set_page_config(
    page_title="Pre-Market & BTST Gainer Radar v5", page_icon="📈", layout="wide"
)

IST = timezone(timedelta(hours=5, minutes=30))

CUSTOM_WATCHLIST = [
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

NIFTY_50 = [
    "ADANIENT.NS", "ADANIPORTS.NS", "APOLLOHOSP.NS", "ASIANPAINT.NS", "AXISBANK.NS",
    "BAJAJ-AUTO.NS", "BAJFINANCE.NS", "BAJAJFINSV.NS", "BEL.NS", "BPCL.NS",
    "BHARTIARTL.NS", "BRITANNIA.NS", "CIPLA.NS", "COALINDIA.NS", "DRREDDY.NS",
    "EICHERMOT.NS", "GRASIM.NS", "HCLTECH.NS", "HDFCBANK.NS", "HDFCLIFE.NS",
    "HEROMOTOCO.NS", "HINDALCO.NS", "HINDUNILVR.NS", "ICICIBANK.NS", "ITC.NS",
    "INDUSINDBK.NS", "INFY.NS", "JSWSTEEL.NS", "KOTAKBANK.NS", "LT.NS",
    "M&M.NS", "MARUTI.NS", "NTPC.NS", "NESTLEIND.NS", "ONGC.NS",
    "POWERGRID.NS", "RELIANCE.NS", "SBILIFE.NS", "SHRIRAMFIN.NS", "SBIN.NS",
    "SUNPHARMA.NS", "TCS.NS", "TATACONSUM.NS", "TATAMOTORS.NS", "TATASTEEL.NS",
    "TECHM.NS", "TITAN.NS", "TRENT.NS", "ULTRACEMCO.NS", "WIPRO.NS",
]

NIFTY_NEXT_50 = [
    "ABB.NS", "ACC.NS", "ADANIENSOL.NS", "ADANIGREEN.NS", "ADANIPOWER.NS",
    "AMBUJACEM.NS", "ATGL.NS", "AUROPHARMA.NS", "BAJAJHLDNG.NS", "BANKBARODA.NS",
    "BERGEPAINT.NS", "BHEL.NS", "BOSCHLTD.NS", "CANBK.NS", "CGPOWER.NS",
    "CHOLAFIN.NS", "COLPAL.NS", "CONCOR.NS", "DLF.NS", "DABUR.NS",
    "DIVISLAB.NS", "DMART.NS", "GAIL.NS", "GODREJCP.NS", "HAL.NS",
    "HAVELLS.NS", "ICICIGI.NS", "ICICIPRULI.NS", "INDHOTEL.NS", "INDIGO.NS",
    "IOC.NS", "IRCTC.NS", "JINDALSTEL.NS", "JIOFIN.NS", "LICI.NS",
    "LODHA.NS", "LTIM.NS", "LUPIN.NS", "MARICO.NS", "MOTHERSON.NS",
    "NAUKRI.NS", "NHPC.NS", "PFC.NS", "PIDILITIND.NS", "PNB.NS",
    "RECLTD.NS", "SHREECEM.NS", "SIEMENS.NS", "TORNTPHARM.NS", "VBL.NS",
    "VEDL.NS", "ZYDUSLIFE.NS", "FLUOROCHEM.NS", "WOCKPHARMA.NS", "POONAWALLA.NS",
    "ABCAPITAL.NS", "SUNTV.NS", "CHENNPETRO.NS",
]

SECTOR_MAP = {
    "HDFCBANK.NS": ("Nifty Bank", "^NSEBANK"),
    "ICICIBANK.NS": ("Nifty Bank", "^NSEBANK"),
    "SBIN.NS": ("Nifty Bank", "^NSEBANK"),
    "KOTAKBANK.NS": ("Nifty Bank", "^NSEBANK"),
    "AXISBANK.NS": ("Nifty Bank", "^NSEBANK"),
    "INDUSINDBK.NS": ("Nifty Bank", "^NSEBANK"),
    "BANKBARODA.NS": ("Nifty Bank", "^NSEBANK"),
    "PNB.NS": ("Nifty Bank", "^NSEBANK"),
    "CANBK.NS": ("Nifty Bank", "^NSEBANK"),
    "BAJFINANCE.NS": ("Fin Services", "^NSEBANK"),
    "BAJAJFINSV.NS": ("Fin Services", "^NSEBANK"),
    "POONAWALLA.NS": ("Fin Services", "^NSEBANK"),
    "ABCAPITAL.NS": ("Fin Services", "^NSEBANK"),
    "CHOLAFIN.NS": ("Fin Services", "^NSEBANK"),
    "SHRIRAMFIN.NS": ("Fin Services", "^NSEBANK"),
    "TCS.NS": ("Nifty IT", "^CNXIT"),
    "INFY.NS": ("Nifty IT", "^CNXIT"),
    "WIPRO.NS": ("Nifty IT", "^CNXIT"),
    "HCLTECH.NS": ("Nifty IT", "^CNXIT"),
    "TECHM.NS": ("Nifty IT", "^CNXIT"),
    "LTIM.NS": ("Nifty IT", "^CNXIT"),
    "SUNPHARMA.NS": ("Nifty Pharma", "^CNXPHARMA"),
    "WOCKPHARMA.NS": ("Nifty Pharma", "^CNXPHARMA"),
    "CIPLA.NS": ("Nifty Pharma", "^CNXPHARMA"),
    "DRREDDY.NS": ("Nifty Pharma", "^CNXPHARMA"),
    "DIVISLAB.NS": ("Nifty Pharma", "^CNXPHARMA"),
    "LUPIN.NS": ("Nifty Pharma", "^CNXPHARMA"),
    "AUROPHARMA.NS": ("Nifty Pharma", "^CNXPHARMA"),
    "TORNTPHARM.NS": ("Nifty Pharma", "^CNXPHARMA"),
    "ZYDUSLIFE.NS": ("Nifty Pharma", "^CNXPHARMA"),
    "TATAMOTORS.NS": ("Nifty Auto", "^CNXAUTO"),
    "MARUTI.NS": ("Nifty Auto", "^CNXAUTO"),
    "M&M.NS": ("Nifty Auto", "^CNXAUTO"),
    "BAJAJ-AUTO.NS": ("Nifty Auto", "^CNXAUTO"),
    "EICHERMOT.NS": ("Nifty Auto", "^CNXAUTO"),
    "HEROMOTOCO.NS": ("Nifty Auto", "^CNXAUTO"),
    "RELIANCE.NS": ("Nifty Energy", "^CNXENERGY"),
    "CHENNPETRO.NS": ("Nifty Energy", "^CNXENERGY"),
    "ONGC.NS": ("Nifty Energy", "^CNXENERGY"),
    "NTPC.NS": ("Nifty Energy", "^CNXENERGY"),
    "BPCL.NS": ("Nifty Energy", "^CNXENERGY"),
    "IOC.NS": ("Nifty Energy", "^CNXENERGY"),
    "POWERGRID.NS": ("Nifty Energy", "^CNXENERGY"),
    "TATASTEEL.NS": ("Nifty Metal", "^CNXMETAL"),
    "HINDALCO.NS": ("Nifty Metal", "^CNXMETAL"),
    "JSWSTEEL.NS": ("Nifty Metal", "^CNXMETAL"),
    "JINDALSTEL.NS": ("Nifty Metal", "^CNXMETAL"),
    "VEDL.NS": ("Nifty Metal", "^CNXMETAL"),
    "ITC.NS": ("Nifty FMCG", "^CNXFMCG"),
    "HINDUNILVR.NS": ("Nifty FMCG", "^CNXFMCG"),
    "BRITANNIA.NS": ("Nifty FMCG", "^CNXFMCG"),
    "NESTLEIND.NS": ("Nifty FMCG", "^CNXFMCG"),
    "TATACONSUM.NS": ("Nifty FMCG", "^CNXFMCG"),
    "DABUR.NS": ("Nifty FMCG", "^CNXFMCG"),
    "MARICO.NS": ("Nifty FMCG", "^CNXFMCG"),
    "VBL.NS": ("Nifty FMCG", "^CNXFMCG"),
}

ALL_SECTOR_INDICES = [
    "^NSEI",
    "^NSEBANK",
    "^CNXIT",
    "^CNXPHARMA",
    "^CNXAUTO",
    "^CNXENERGY",
    "^CNXMETAL",
    "^CNXFMCG",
]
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
    "tax",
    "relief",
]


def get_next_trading_day(dt: datetime) -> datetime:
    nxt = dt + timedelta(days=1)
    while nxt.weekday() >= 5:
        nxt += timedelta(days=1)
    return nxt


def get_active_trading_dates(now_ist: datetime):
    """
    Keeps 'Today' active right up until 3:25 PM IST so afternoon scans
    show Today's evening BTST buy window (3:00-3:25 PM) -> Tomorrow's sell window.
    After 3:25 PM IST (or on weekends), rolls forward to the next trading day.
    """
    is_weekend = now_ist.weekday() >= 5
    current_minutes = now_ist.hour * 60 + now_ist.minute
    if not is_weekend and current_minutes < (15 * 60 + 25):
        trade_date = now_ist
    else:
        trade_date = get_next_trading_day(now_ist)
    next_trade_date = get_next_trading_day(trade_date)
    return trade_date, next_trade_date


def is_market_hours(now_ist: datetime) -> bool:
    if now_ist.weekday() >= 5:
        return False
    mins = now_ist.hour * 60 + now_ist.minute
    return (9 * 60 + 15) <= mins <= (15 * 60 + 35)


def is_btst_evening_window(now_ist: datetime) -> bool:
    """True between 2:00 PM and 3:30 PM IST on trading days when live closing strength matters for BTST."""
    if now_ist.weekday() >= 5:
        return False
    mins = now_ist.hour * 60 + now_ist.minute
    return (14 * 60) <= mins <= (15 * 60 + 30)


def fetch_single_news(sym: str):
    clean_name = sym.replace(".NS", "")
    headlines = []
    catalyst_hits = 0
    try:
        query = urllib.parse.quote(f"{clean_name} NSE stock")
        url = f"https://news.google.com/rss/search?q={query}&hl=en-IN&gl=IN&ceid=IN:en"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=4) as resp:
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
    return sym, headlines, catalyst_hits


@st.cache_data(ttl=900, show_spinner=False)
def fetch_parallel_news(top_symbols: tuple):
    news_map = {}
    hits_map = {}
    with ThreadPoolExecutor(max_workers=8) as executor:
        for sym, headlines, hits in executor.map(fetch_single_news, top_symbols):
            news_map[sym] = headlines
            hits_map[sym] = hits
    return news_map, hits_map


@st.cache_data(ttl=300, show_spinner=False)
def fetch_market_data(tickers: tuple):
    all_symbols = sorted(list(set(ALL_SECTOR_INDICES + US_INDICES + list(tickers))))
    chunk_size = 45
    frames_dict = {}
    for i in range(0, len(all_symbols), chunk_size):
        chunk = all_symbols[i : i + chunk_size]
        try:
            data = yf.download(
                chunk, period="1y", group_by="ticker", progress=False, threads=True
            )
            if data is not None and not data.empty:
                if isinstance(data.columns, pd.MultiIndex):
                    lvl0 = set(data.columns.get_level_values(0))
                    for sym in chunk:
                        if sym in lvl0:
                            frames_dict[sym] = data[sym].copy()
                elif len(chunk) == 1:
                    frames_dict[chunk[0]] = data.copy()
        except Exception:
            pass
        if i + chunk_size < len(all_symbols):
            time.sleep(0.4)
    return frames_dict


def prepare_df(df: pd.DataFrame, now_ist: datetime, use_live_afternoon: bool) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()
    df = df.dropna(subset=["Close"]).copy()
    if df.empty:
        return df

    if is_market_hours(now_ist):
        try:
            last_bar_date = pd.to_datetime(df.index[-1]).date()
            if last_bar_date == now_ist.date() and len(df) > 25:
                if not use_live_afternoon:
                    return df.iloc[:-1]
                else:
                    elapsed_mins = max((now_ist.hour * 60 + now_ist.minute) - (9 * 60 + 15), 30)
                    scale_factor = min(375.0 / elapsed_mins, 4.0)
                    df.iloc[-1, df.columns.get_loc("Volume")] = df["Volume"].iloc[-1] * scale_factor
        except Exception:
            pass
    return df


def compute_rsi(series: pd.Series, period: int = 14) -> float:
    delta = series.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    val = rsi.iloc[-1]
    return float(val) if not pd.isna(val) else 50.0


def compute_atr(df: pd.DataFrame, period: int = 14) -> float:
    high = df["High"]
    low = df["Low"]
    prev_close = df["Close"].shift(1)
    tr = pd.concat(
        [high - low, (high - prev_close).abs(), (low - prev_close).abs()], axis=1
    ).max(axis=1)
    atr = tr.rolling(period).mean().iloc[-1]
    return float(atr) if not pd.isna(atr) else float(df["Close"].iloc[-1]) * 0.02


def get_index_stats(frames_dict: dict, symbol: str, now_ist: datetime, use_live_afternoon: bool):
    try:
        df = prepare_df(frames_dict.get(symbol), now_ist, use_live_afternoon)
        if len(df) < 20:
            return False, 0.0
        c_last = float(df["Close"].iloc[-1])
        c_prev = float(df["Close"].iloc[-2])
        dma20 = float(df["Close"].rolling(20).mean().iloc[-1])
        chg = ((c_last - c_prev) / c_prev) * 100
        return (c_last >= dma20 or chg > 0.15), round(chg, 2)
    except Exception:
        return False, 0.0


def suggest_trade_schedules(
    has_news: bool,
    close_pos: float,
    is_oversold: bool,
    vol_ratio: float,
    trade_dt: datetime,
    next_trade_dt: datetime,
    now_ist: datetime,
):
    d1 = trade_dt.strftime("%a, %d %b")
    d2 = next_trade_dt.strftime("%a, %d %b")

    # 1-Day Swing (BTST: Buy Today Evening -> Sell Tomorrow)
    if close_pos >= 0.75 or has_news:
        sw_buy = f"{d1} | 3:05–3:25 PM"
        sw_sell = f"{d2} | 9:15–10:00 AM"
    elif is_oversold:
        sw_buy = f"{d1} | 3:00–3:25 PM"
        sw_sell = f"{d2} | 9:30–10:30 AM"
    else:
        sw_buy = f"{d1} | 3:00–3:25 PM"
        sw_sell = f"{d2} | 10:00–11:15 AM"

    # Intraday (Same-Day Buy & Sell)
    mins_now = now_ist.hour * 60 + now_ist.minute
    if trade_dt.date() == now_ist.date() and mins_now >= (14 * 60 + 30):
        id_buy = f"{d1} | Session Ending (Use BTST)"
        id_sell = f"{d1} | 3:15 PM MIS Cutoff"
    elif is_oversold or has_news:
        id_buy = f"{d1} | 9:15–9:35 AM"
        id_sell = f"{d1} | 10:15–11:15 AM"
    elif close_pos >= 0.78 and vol_ratio >= 1.2:
        id_buy = f"{d1} | 9:30–10:15 AM"
        id_sell = f"{d1} | 2:15–3:05 PM"
    else:
        id_buy = f"{d1} | 9:45–10:30 AM"
        id_sell = f"{d1} | 2:15–3:00 PM"

    return id_buy, id_sell, sw_buy, sw_sell


# --- SIDEBAR CONTROLS ---
st.sidebar.header("⚙️ Scanner Configuration")

universe_choice = st.sidebar.selectbox(
    "Stock Universe",
    options=[
        "Nifty 100 Combined (100+ Stocks)",
        "Nifty 50 Only (50 Stocks)",
        "Nifty Next 50 Only (50+ Stocks)",
        "My Custom Watchlist (20 Stocks)",
    ],
    index=0,
    help="Choose how many NSE stocks to scan.",
)

if universe_choice == "Nifty 50 Only (50 Stocks)":
    base_list = NIFTY_50
elif universe_choice == "Nifty Next 50 Only (50+ Stocks)":
    base_list = NIFTY_NEXT_50
elif universe_choice == "Nifty 100 Combined (100+ Stocks)":
    base_list = sorted(list(set(NIFTY_50 + NIFTY_NEXT_50 + CUSTOM_WATCHLIST)))
else:
    base_list = CUSTOM_WATCHLIST

custom_extra = st.sidebar.text_input(
    "Add Extra Tickers (optional, comma-separated)",
    value="",
    placeholder="e.g. SUZLON.NS, HAL.NS",
)
extra_list = [t.strip().upper() for t in custom_extra.split(",") if t.strip()]
tickers = sorted(list(set(base_list + extra_list)))

now_ist = datetime.now(IST)
default_live_btst = is_btst_evening_window(now_ist)
use_live_afternoon = st.sidebar.checkbox(
    "Use Live Today Bar for Evening BTST Scan",
    value=default_live_btst,
    help="Automatically turns ON between 2:00 PM and 3:30 PM IST so you see today's real-time closing strength for your 3:00–3:25 PM BTST buy.",
)

st.sidebar.subheader("Parameter Weights (Tap ? for Info)")
w_rebound = st.sidebar.slider(
    "1. Technical Rebound", 0, 50, 25,
    help="Checks if a stock dropped recently into oversold territory (low RSI) and is due for a bounce back up.",
)
w_close_str = st.sidebar.slider(
    "2. Closing Strength (Near High)", 0, 50, 20,
    help="Checks if the stock is closing near the top of its daily range—crucial for BTST (Buy Today Evening, Sell Tomorrow).",
)
w_sector = st.sidebar.slider(
    "3. Sector Index Tailwind", 0, 50, 15,
    help="Checks if the stock's specific industry index (like Nifty Bank, IT, or Pharma) is trending upward.",
)
w_news = st.sidebar.slider(
    "4. News / Deal Catalyst", 0, 50, 20,
    help="Scans recent headlines for major company events like mergers, acquisitions, or big order wins.",
)
w_index = st.sidebar.slider(
    "5. Nifty 50 Index Tailwind", 0, 50, 5,
    help="Checks if the overall Indian market (Nifty 50) is trending upward to help lift stocks.",
)
w_us = st.sidebar.slider(
    "6. Overnight US / Global Cues", 0, 50, 5,
    help="Checks if US markets (S&P 500 & Nasdaq) closed green overnight, which often sparks morning gap-ups in India.",
)
w_vol = st.sidebar.slider(
    "7. Volume Spike", 0, 50, 5,
    help="Checks if a stock traded much more heavily than its 20-day average, signaling strong buyer interest.",
)
w_val = st.sidebar.slider(
    "8. Value / 52W Support", 0, 50, 5,
    help="Checks if the stock is resting near a major price floor (like its 52-week low) where bargain buyers step in.",
)

top_n_news = st.sidebar.slider(
    "News Deep-Scan Top Candidates", 10, 35, 25,
    help="Fetches live Google News RSS headlines concurrently for the top technical setups.",
)
run_btn = st.sidebar.button("🚀 Run Full Universe Scan", type="primary")

# --- MAIN HEADER ---
trade_dt, next_trade_dt = get_active_trading_dates(now_ist)

st.title("📈 Top Gainer & BTST Radar (v5)")
if is_market_hours(now_ist) and use_live_afternoon:
    mode_banner = "⚡ Evening BTST Live Mode: Using today's live intraday price & projected volume for your 3:00–3:25 PM buy."
elif is_market_hours(now_ist):
    mode_banner = "🔒 Morning Lock Mode: Using last completed session close (enable 'Use Live Today Bar' after 2:00 PM for evening BTST)."
else:
    mode_banner = "✅ Completed Daily Session Data Active."

st.caption(
    f"Scan Time: {now_ist.strftime('%a, %d %b %Y • %I:%M %p IST')}  |  "
    f"Universe: {len(tickers)} NSE Stocks  |  "
    f"1-Day Swing (BTST): Buy {trade_dt.strftime('%a, %d %b')} (3:00–3:25 PM) → Sell {next_trade_dt.strftime('%a, %d %b')} Morning\n\n"
    f"{mode_banner}"
)

cache_key = f"v5_{universe_choice}_{len(tickers)}_{use_live_afternoon}_{w_rebound}_{w_close_str}_{w_sector}_{w_news}_{w_index}_{w_us}_{w_vol}_{w_val}"

if run_btn or st.session_state.get("last_key_v5") != cache_key:
    with st.spinner(f"Scanning {len(tickers)} NSE stocks & fetching news catalysts..."):
        frames_dict = fetch_market_data(tuple(tickers))

        nifty_bullish, nifty_change = get_index_stats(frames_dict, "^NSEI", now_ist, use_live_afternoon)
        sp500_bullish, sp500_change = get_index_stats(frames_dict, "^GSPC", now_ist, use_live_afternoon)
        nasdaq_bullish, nasdaq_change = get_index_stats(frames_dict, "^IXIC", now_ist, use_live_afternoon)
        us_bullish = sp500_bullish or nasdaq_bullish
        us_avg_chg = round((sp500_change + nasdaq_change) / 2, 2)

        sector_cache = {}
        for _, sec_sym in set(SECTOR_MAP.values()):
            sector_cache[sec_sym] = get_index_stats(frames_dict, sec_sym, now_ist, use_live_afternoon)
        sector_cache["^NSEI"] = (nifty_bullish, nifty_change)

        prelim_items = []
        for sym in tickers:
            try:
                df = prepare_df(frames_dict.get(sym), now_ist, use_live_afternoon)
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

                day_range = day_high - day_low
                close_pos = ((last_close - day_low) / day_range) if day_range > 0 else 0.5

                rsi_14 = compute_rsi(close, 14)
                atr_14 = compute_atr(df, 14)
                dma_20 = float(close.rolling(20).mean().iloc[-1])
                low_52w = float(close.min())

                avg_vol_20 = float(vol.rolling(20).mean().iloc[-1])
                last_vol = float(vol.iloc[-1])
                vol_ratio = (last_vol / avg_vol_20) if avg_vol_20 > 0 else 1.0

                dist_52w_low = ((last_close - low_52w) / low_52w) * 100
                dist_dma20 = ((last_close - dma_20) / dma_20) * 100

                rebound_raw = 0.0
                if -7.0 <= pct_change <= -0.8:
                    rebound_raw += 0.6
                if rsi_14 < 42:
                    rebound_raw += 0.4
                elif rsi_14 < 50:
                    rebound_raw += 0.2
                s_rebound = rebound_raw * w_rebound

                close_str_raw = max((close_pos - 0.5) * 2.0, 0.0)
                s_close_str = close_str_raw * w_close_str

                sec_name, sec_sym = SECTOR_MAP.get(sym, ("Nifty 50", "^NSEI"))
                sec_bullish, _ = sector_cache.get(sec_sym, (nifty_bullish, nifty_change))
                s_sector = (1.0 if sec_bullish else 0.35) * w_sector

                s_index = (1.0 if nifty_bullish else 0.4) * w_index

                global_sensitive = sec_sym in ["^CNXIT", "^CNXPHARMA", "^CNXMETAL"]
                if us_bullish:
                    us_raw = 1.0 if global_sensitive else 0.85
                else:
                    us_raw = 0.25 if global_sensitive else 0.45
                s_us = us_raw * w_us

                vol_raw = min(max((vol_ratio - 0.8) / 1.2, 0.0), 1.0)
                s_vol = vol_raw * w_vol

                val_raw = 0.0
                if dist_52w_low <= 15.0:
                    val_raw += 0.5
                if -3.0 <= dist_dma20 <= 2.0:
                    val_raw += 0.5
                s_val = val_raw * w_val

                tech_points = s_rebound + s_close_str + s_sector + s_index + s_us + s_vol + s_val

                prelim_items.append(
                    {
                        "sym": sym,
                        "clean_name": sym.replace(".NS", ""),
                        "sec_name": sec_name,
                        "sec_sym": sec_sym,
                        "sec_bullish": sec_bullish,
                        "last_close": last_close,
                        "pct_change": pct_change,
                        "close_pos": close_pos,
                        "rsi_14": rsi_14,
                        "atr_14": atr_14,
                        "vol_ratio": vol_ratio,
                        "s_rebound": s_rebound,
                        "tech_points": tech_points,
                    }
                )
            except Exception:
                continue

        prelim_items.sort(key=lambda x: x["tech_points"], reverse=True)
        top_syms_tuple = tuple(item["sym"] for item in prelim_items[:top_n_news])

        if w_news > 0 and top_syms_tuple:
            news_cache, hits_map = fetch_parallel_news(top_syms_tuple)
        else:
            news_cache, hits_map = {}, {}

        total_weight = max(
            w_rebound + w_close_str + w_sector + w_news + w_index + w_us + w_vol + w_val,
            1,
        )

        rows = []
        for item in prelim_items:
            sym = item["sym"]
            hits = hits_map.get(sym, 0)
            news_raw = min(hits / 2.0, 1.0)
            s_news = news_raw * w_news

            final_score = round(((item["tech_points"] + s_news) / total_weight) * 100, 1)

            has_news_signal = s_news >= w_news * 0.5 and w_news > 0
            is_oversold_signal = item["s_rebound"] >= w_rebound * 0.6 and w_rebound > 0

            triggers = []
            if has_news_signal:
                triggers.append("📰 Deal/News")
            if item["close_pos"] >= 0.80:
                triggers.append(f"🔥 Closed {int(item['close_pos']*100)}% High")
            if is_oversold_signal:
                triggers.append("🔄 Oversold Bounce")
            if item["sec_bullish"] and item["sec_sym"] != "^NSEI":
                triggers.append(f"📈 {item['sec_name']} Up")
            if item["vol_ratio"] >= 1.3:
                triggers.append(f"📊 {item['vol_ratio']:.1f}x Vol")

            id_buy, id_sell, sw_buy, sw_sell = suggest_trade_schedules(
                has_news_signal,
                item["close_pos"],
                is_oversold_signal,
                item["vol_ratio"],
                trade_dt,
                next_trade_dt,
                now_ist,
            )

            ref_price = item["last_close"]
            atr = item["atr_14"]
            target_px = round(ref_price + (1.2 * atr), 2)
            sl_px = round(ref_price - (0.7 * atr), 2)

            rows.append(
                {
                    "Symbol": item["clean_name"],
                    "Ticker": sym,
                    "Sector": item["sec_name"],
                    "Readiness Score": final_score,
                    "1-Day Swing Buy (Evening)": sw_buy,
                    "1-Day Swing Sell (Tomorrow)": sw_sell,
                    "Intraday Buy (IST)": id_buy,
                    "Intraday Sell (IST)": id_sell,
                    "Target (₹)": target_px,
                    "Stop-Loss (₹)": sl_px,
                    "Ref Price (₹)": round(ref_price, 2),
                    "Session %": round(item["pct_change"], 2),
                    "Close Str %": int(round(item["close_pos"] * 100)),
                    "14D RSI": round(item["rsi_14"], 1),
                    "Vol Ratio": round(item["vol_ratio"], 2),
                    "Key Triggers": " | ".join(triggers) if triggers else "Index Beta",
                }
            )

        if rows:
            results_df = (
                pd.DataFrame(rows)
                .sort_values(by="Readiness Score", ascending=False)
                .reset_index(drop=True)
            )
            results_df.insert(0, "Rank", range(1, len(results_df) + 1))
        else:
            results_df = pd.DataFrame()

        st.session_state["scan_results_v5"] = results_df
        st.session_state["frames_dict_v5"] = frames_dict
        st.session_state["news_cache_v5"] = news_cache
        st.session_state["market_cues_v5"] = (nifty_change, us_avg_chg)
        st.session_state["last_key_v5"] = cache_key

results_df = st.session_state.get("scan_results_v5", pd.DataFrame())
frames_dict = st.session_state.get("frames_dict_v5", {})
news_cache = st.session_state.get("news_cache_v5", {})
nifty_change, us_avg_chg = st.session_state.get("market_cues_v5", (0.0, 0.0))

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
        "#1 Ranked BTST Setup",
        f"{top_pick['Symbol']} ({top_pick['Readiness Score']}/100)",
        f"Buy: {top_pick['1-Day Swing Buy (Evening)'].split(' | ')[1]}",
    )

    st.divider()

    # --- VIEW CONTROLS ---
    f1, f2 = st.columns([2, 1])
    with f1:
        trade_mode = st.radio(
            "Select Schedule View:",
            options=[
                "1-Day Swing (BTST: Buy Evening -> Sell Tomorrow)",
                "Both (1-Day Swing + Intraday)",
                "Intraday Only",
            ],
            horizontal=True,
        )
    with f2:
        max_len = len(results_df)
        opts = sorted(list(set([min(15, max_len), min(25, max_len), min(50, max_len), max_len])))
        show_top_k = st.selectbox(
            "Show Top Ranked Stocks:",
            options=opts,
            index=min(1, len(opts) - 1),
        )

    base_cols = ["Rank", "Symbol", "Readiness Score"]
    price_cols = ["Ref Price (₹)", "Target (₹)", "Stop-Loss (₹)"]
    metric_cols = ["Session %", "Close Str %", "14D RSI", "Vol Ratio", "Key Triggers"]

    if trade_mode == "1-Day Swing (BTST: Buy Evening -> Sell Tomorrow)":
        display_cols = (
            base_cols
            + ["1-Day Swing Buy (Evening)", "1-Day Swing Sell (Tomorrow)"]
            + price_cols
            + metric_cols
        )
    elif trade_mode == "Intraday Only":
        display_cols = base_cols + ["Intraday Buy (IST)", "Intraday Sell (IST)"] + price_cols + metric_cols
    else:
        display_cols = (
            base_cols
            + [
                "1-Day Swing Buy (Evening)",
                "1-Day Swing Sell (Tomorrow)",
                "Intraday Buy (IST)",
                "Intraday Sell (IST)",
            ]
            + price_cols
            + metric_cols
        )

    st.subheader(f"🏆 Top {min(show_top_k, len(results_df))} Ranked NSE Setups")
    st.caption(
        "1-Day Swing (BTST) enters in the evening closing window (3:00–3:25 PM IST) and exits into the next morning's opening liquidity wave."
    )
    st.dataframe(
        results_df[display_cols].head(show_top_k),
        use_container_width=True,
        hide_index=True,
    )

    # --- DRILL-DOWN INSPECTOR ---
    st.divider()
    st.subheader("🔍 Stock Trade Plan, Levels & Catalyst Inspector")
    selected_sym = st.selectbox(
        "Select a ranked stock to inspect full schedule, target/SL & news:",
        options=results_df["Ticker"].tolist(),
        format_func=lambda x: f"#{int(results_df.loc[results_df['Ticker']==x, 'Rank'].values[0])} — {x.replace('.NS', '')}",
    )

    sel_row = results_df[results_df["Ticker"] == selected_sym].iloc[0]

    t1, t2 = st.columns(2)
    with t1:
        st.info(
            f"**🌙 1-Day Swing / BTST ({sel_row['Symbol']})**\n\n"
            f"• **Buy (Evening):** {sel_row['1-Day Swing Buy (Evening)']} IST\n\n"
            f"• **Sell (Tomorrow):** {sel_row['1-Day Swing Sell (Tomorrow)']} IST\n\n"
            f"• **ATR Target:** ₹{sel_row['Target (₹)']}  |  **Stop-Loss:** ₹{sel_row['Stop-Loss (₹)']}"
        )
    with t2:
        st.success(
            f"**⚡ Intraday Window ({sel_row['Symbol']})**\n\n"
            f"• **Buy:** {sel_row['Intraday Buy (IST)']} IST\n\n"
            f"• **Sell:** {sel_row['Intraday Sell (IST)']} IST\n\n"
            f"• **ATR Target:** ₹{sel_row['Target (₹)']}  |  **Stop-Loss:** ₹{sel_row['Stop-Loss (₹)']}"
        )

    col_chart, col_news = st.columns([3, 2])
    with col_chart:
        cached_df = frames_dict.get(selected_sym)
        if cached_df is not None and not cached_df.empty and "Close" in cached_df.columns:
            st.line_chart(cached_df["Close"].dropna().tail(65), height=280)
        else:
            st.info("3-month chart unavailable for this symbol.")

    with col_news:
        st.markdown(f"**Latest Headlines for {sel_row['Symbol']}**")
        headlines = news_cache.get(selected_sym, [])
        if headlines:
            for title, date_str in headlines:
                st.markdown(f"- **{title}** *({date_str})*")
        else:
            st.info("Headlines fetched for top candidates or no recent RSS items found.")
else:
    st.error(
        "⚠️ Yahoo Finance temporarily rate-limited the cloud server IP while downloading 100+ stocks at once. "
        "Wait 30 seconds and click **Run Full Universe Scan** in the sidebar, or switch Stock Universe to **My Custom Watchlist (20 Stocks)**."
    )
