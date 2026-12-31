from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import math
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

st.set_page_config(
    page_title="Top Gainer & BTST Radar v7", page_icon="📈", layout="wide"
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
    "TMCV.NS",
    "TMPV.NS",
    "BAJFINANCE.NS",
    "SUNPHARMA.NS",
    "LT.NS",
    "ETERNAL.NS",
    "BSE.NS",
    "HINDALCO.NS",
]

NIFTY_50 = [
    "ADANIENT.NS", "ADANIPORTS.NS", "APOLLOHOSP.NS", "ASIANPAINT.NS", "AXISBANK.NS",
    "BAJAJ-AUTO.NS", "BAJFINANCE.NS", "BAJAJFINSV.NS", "BEL.NS", "BPCL.NS",
    "BHARTIARTL.NS", "BRITANNIA.NS", "CIPLA.NS", "COALINDIA.NS", "DRREDDY.NS",
    "EICHERMOT.NS", "ETERNAL.NS", "GRASIM.NS", "HCLTECH.NS", "HDFCBANK.NS",
    "HDFCLIFE.NS", "HEROMOTOCO.NS", "HINDALCO.NS", "HINDUNILVR.NS", "ICICIBANK.NS",
    "ITC.NS", "INDUSINDBK.NS", "INFY.NS", "JSWSTEEL.NS", "KOTAKBANK.NS",
    "LT.NS", "M&M.NS", "MARUTI.NS", "NTPC.NS", "NESTLEIND.NS",
    "ONGC.NS", "POWERGRID.NS", "RELIANCE.NS", "SBILIFE.NS", "SHRIRAMFIN.NS",
    "SBIN.NS", "SUNPHARMA.NS", "TCS.NS", "TATACONSUM.NS", "TMCV.NS",
    "TMPV.NS", "TATASTEEL.NS", "TECHM.NS", "TITAN.NS", "TRENT.NS",
    "ULTRACEMCO.NS", "WIPRO.NS",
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
    "VEDL.NS", "ZYDUSLIFE.NS",
]

HIGH_BETA_MIDCAPS = [
    "BSE.NS", "CDSL.NS", "MCX.NS", "ANGELONE.NS", "DIXON.NS",
    "POLYCAB.NS", "PERSISTENT.NS", "KPITTECH.NS", "COFORGE.NS", "MAZDOCK.NS",
    "RVNL.NS", "IRFC.NS", "SUZLON.NS", "PAYTM.NS", "POLICYBZR.NS",
    "SWIGGY.NS", "KAYNES.NS", "FLUOROCHEM.NS", "WOCKPHARMA.NS", "POONAWALLA.NS",
    "ABCAPITAL.NS", "SUNTV.NS", "CHENNPETRO.NS", "FEDERALBNK.NS", "IDFCFIRSTB.NS",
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
    "FEDERALBNK.NS": ("Nifty Bank", "^NSEBANK"),
    "IDFCFIRSTB.NS": ("Nifty Bank", "^NSEBANK"),
    "BAJFINANCE.NS": ("Fin Services", "^NSEBANK"),
    "BAJAJFINSV.NS": ("Fin Services", "^NSEBANK"),
    "POONAWALLA.NS": ("Fin Services", "^NSEBANK"),
    "ABCAPITAL.NS": ("Fin Services", "^NSEBANK"),
    "CHOLAFIN.NS": ("Fin Services", "^NSEBANK"),
    "SHRIRAMFIN.NS": ("Fin Services", "^NSEBANK"),
    "BSE.NS": ("Capital Mkts", "^NSEBANK"),
    "CDSL.NS": ("Capital Mkts", "^NSEBANK"),
    "MCX.NS": ("Capital Mkts", "^NSEBANK"),
    "ANGELONE.NS": ("Capital Mkts", "^NSEBANK"),
    "TCS.NS": ("Nifty IT", "^CNXIT"),
    "INFY.NS": ("Nifty IT", "^CNXIT"),
    "WIPRO.NS": ("Nifty IT", "^CNXIT"),
    "HCLTECH.NS": ("Nifty IT", "^CNXIT"),
    "TECHM.NS": ("Nifty IT", "^CNXIT"),
    "LTIM.NS": ("Nifty IT", "^CNXIT"),
    "PERSISTENT.NS": ("Nifty IT", "^CNXIT"),
    "KPITTECH.NS": ("Nifty IT", "^CNXIT"),
    "COFORGE.NS": ("Nifty IT", "^CNXIT"),
    "SUNPHARMA.NS": ("Nifty Pharma", "^CNXPHARMA"),
    "WOCKPHARMA.NS": ("Nifty Pharma", "^CNXPHARMA"),
    "CIPLA.NS": ("Nifty Pharma", "^CNXPHARMA"),
    "DRREDDY.NS": ("Nifty Pharma", "^CNXPHARMA"),
    "DIVISLAB.NS": ("Nifty Pharma", "^CNXPHARMA"),
    "LUPIN.NS": ("Nifty Pharma", "^CNXPHARMA"),
    "AUROPHARMA.NS": ("Nifty Pharma", "^CNXPHARMA"),
    "TORNTPHARM.NS": ("Nifty Pharma", "^CNXPHARMA"),
    "ZYDUSLIFE.NS": ("Nifty Pharma", "^CNXPHARMA"),
    "TMCV.NS": ("Nifty Auto", "^CNXAUTO"),
    "TMPV.NS": ("Nifty Auto", "^CNXAUTO"),
    "MARUTI.NS": ("Nifty Auto", "^CNXAUTO"),
    "M&M.NS": ("Nifty Auto", "^CNXAUTO"),
    "BAJAJ-AUTO.NS": ("Nifty Auto", "^CNXAUTO"),
    "EICHERMOT.NS": ("Nifty Auto", "^CNXAUTO"),
    "HEROMOTOCO.NS": ("Nifty Auto", "^CNXAUTO"),
    "MOTHERSON.NS": ("Nifty Auto", "^CNXAUTO"),
    "RELIANCE.NS": ("Nifty Energy", "^CNXENERGY"),
    "CHENNPETRO.NS": ("Nifty Energy", "^CNXENERGY"),
    "ONGC.NS": ("Nifty Energy", "^CNXENERGY"),
    "NTPC.NS": ("Nifty Energy", "^CNXENERGY"),
    "BPCL.NS": ("Nifty Energy", "^CNXENERGY"),
    "IOC.NS": ("Nifty Energy", "^CNXENERGY"),
    "POWERGRID.NS": ("Nifty Energy", "^CNXENERGY"),
    "SUZLON.NS": ("Nifty Energy", "^CNXENERGY"),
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
    "GODREJCP.NS": ("Nifty FMCG", "^CNXFMCG"),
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
    "order win",
    "wins order",
    "bagged order",
    "approv",
    "stake",
    "refinanc",
    "contract",
    "capex",
    "deal",
    "block deal",
    "buyback",
    "bonus",
    "joint venture",
    "launch",
    "surge",
    "rally",
    "jump",
    "upgrade",
]


def get_next_trading_day(dt: datetime) -> datetime:
    nxt = dt + timedelta(days=1)
    while nxt.weekday() >= 5:
        nxt += timedelta(days=1)
    return nxt


def get_active_trading_dates(now_ist: datetime):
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
    if now_ist.weekday() >= 5:
        return False
    mins = now_ist.hour * 60 + now_ist.minute
    return (14 * 60) <= mins <= (15 * 60 + 30)


def format_age(hours_ago: float) -> str:
    if hours_ago < 1.0:
        return f"{max(int(hours_ago * 60), 1)}m ago"
    if hours_ago < 24.0:
        return f"{int(hours_ago)}h ago"
    return f"{int(hours_ago // 24)}d ago"


def fetch_single_news(args):
    sym, max_age_hours = args
    clean_name = sym.replace(".NS", "")
    fresh_headlines = []
    catalyst_hits = 0
    now_utc = datetime.now(timezone.utc)

    try:
        query = urllib.parse.quote(f"{clean_name} NSE share")
        url = f"https://news.google.com/rss/search?q={query}&hl=en-IN&gl=IN&ceid=IN:en"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=4) as resp:
            xml_data = resp.read()
        root = ET.fromstring(xml_data)

        for item in root.findall(".//item")[:8]:
            title = item.find("title").text or ""
            pub_raw = item.find("pubDate").text or ""
            try:
                pub_dt = parsedate_to_datetime(pub_raw)
                if pub_dt.tzinfo is None:
                    pub_dt = pub_dt.replace(tzinfo=timezone.utc)
                age_hours = (now_utc - pub_dt.astimezone(timezone.utc)).total_seconds() / 3600.0
            except Exception:
                age_hours = 999.0

            if 0 <= age_hours <= max_age_hours:
                age_label = format_age(age_hours)
                fresh_headlines.append((title, age_label))
                if any(kw in title.lower() for kw in CATALYST_KEYWORDS):
                    catalyst_hits += 1
    except Exception:
        pass

    return sym, fresh_headlines[:5], catalyst_hits


@st.cache_data(ttl=600, show_spinner=False)
def fetch_parallel_news(top_symbols: tuple, max_age_hours: int):
    news_map = {}
    hits_map = {}
    tasks = [(sym, max_age_hours) for sym in top_symbols]
    with ThreadPoolExecutor(max_workers=8) as executor:
        for sym, headlines, hits in executor.map(fetch_single_news, tasks):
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


def calculate_zerodha_costs(turnover: float, is_delivery: bool) -> float:
    if turnover <= 0:
        return 0.0
    buy_val = turnover / 2.0
    sell_val = turnover / 2.0
    if is_delivery:
        brokerage = 0.0
        stt = round(0.001 * turnover)
        txn_charges = 0.0000297 * turnover
        sebi_charges = 0.000001 * turnover
        stamp_duty = round(0.00015 * buy_val)
        dp_charge = 15.34
        gst = 0.18 * (brokerage + txn_charges + sebi_charges)
        return round(brokerage + stt + txn_charges + sebi_charges + stamp_duty + dp_charge + gst, 2)
    else:
        brokerage = min(20.0, 0.0003 * buy_val) + min(20.0, 0.0003 * sell_val)
        stt = round(0.00025 * sell_val)
        txn_charges = 0.0000297 * turnover
        sebi_charges = 0.000001 * turnover
        stamp_duty = round(0.00003 * buy_val)
        gst = 0.18 * (brokerage + txn_charges + sebi_charges)
        return round(brokerage + stt + txn_charges + sebi_charges + stamp_duty + gst, 2)


def build_independent_schedules(
    pct_1d: float,
    close_pos: float,
    rsi_14: float,
    has_news: bool,
    trade_dt: datetime,
    next_trade_dt: datetime,
    now_ist: datetime,
):
    d1 = trade_dt.strftime("%a, %d %b")
    d2 = next_trade_dt.strftime("%a, %d %b")
    mins_now = now_ist.hour * 60 + now_ist.minute

    if trade_dt.date() == now_ist.date() and mins_now >= (14 * 60 + 30):
        id_buy = f"{d1} | Session Ending (Use BTST)"
        id_sell = f"{d1} | 3:15 PM MIS Cutoff"
    elif pct_1d <= -1.0 or rsi_14 < 42 or has_news:
        id_buy = f"{d1} | 9:15–9:35 AM (Open Bounce)"
        id_sell = f"{d1} | 10:15–11:15 AM (Same Day)"
    else:
        id_buy = f"{d1} | 9:30–10:15 AM (ORB)"
        id_sell = f"{d1} | 2:15–3:05 PM (Before 3:25 Cutoff)"

    if close_pos >= 0.80 or has_news:
        btst_buy = f"{d1} | 3:05–3:25 PM (Evening)"
        btst_sell = f"{d2} | 9:15–10:00 AM (Tomorrow Open)"
    else:
        btst_buy = f"{d1} | 3:00–3:25 PM (Evening)"
        btst_sell = f"{d2} | 9:30–10:30 AM (Tomorrow)"

    return id_buy, id_sell, btst_buy, btst_sell


st.sidebar.header("⚙️ Scanner & Reality Settings")

universe_choice = st.sidebar.selectbox(
    "Stock Universe",
    options=[
        "Nifty 100 + High-Beta Midcaps (125+ Stocks)",
        "Nifty 50 Only (52 Stocks)",
        "High-Beta Midcaps & F&O Leaders (25 Stocks)",
        "My Custom Watchlist (22 Stocks)",
    ],
    index=0,
    help="Includes updated NSE symbols (ETERNAL, TMCV, TMPV) plus high-beta midcap leaders.",
)

if universe_choice == "Nifty 50 Only (52 Stocks)":
    base_list = NIFTY_50
elif universe_choice == "High-Beta Midcaps & F&O Leaders (25 Stocks)":
    base_list = HIGH_BETA_MIDCAPS
elif universe_choice == "Nifty 100 + High-Beta Midcaps (125+ Stocks)":
    base_list = sorted(list(set(NIFTY_50 + NIFTY_NEXT_50 + HIGH_BETA_MIDCAPS + CUSTOM_WATCHLIST)))
else:
    base_list = CUSTOM_WATCHLIST

custom_extra = st.sidebar.text_input(
    "Add Extra Tickers (optional, comma-separated)",
    value="",
    placeholder="e.g. HAL.NS, KAYNES.NS",
)
extra_list = [t.strip().upper() for t in custom_extra.split(",") if t.strip()]
tickers = sorted(list(set(base_list + extra_list)))

st.sidebar.subheader("💰 Capital & Volatility Reality Filters")
capital_per_trade = st.sidebar.number_input(
    "Capital per Trade (₹)",
    min_value=5000,
    max_value=5000000,
    value=50000,
    step=5000,
    help="Calculates exact integer shares you can buy on NSE and deducts real Zerodha brokerage, STT & DP charges.",
)
min_atr_pct = st.sidebar.slider(
    "Min Daily Volatility (ATR %)",
    0.0,
    4.0,
    1.5,
    0.1,
    help="Filters out slow-moving stocks whose daily swing barely covers Indian STT & DP taxes.",
)

now_ist = datetime.now(IST)
default_live_btst = is_btst_evening_window(now_ist)
use_live_afternoon = st.sidebar.checkbox(
    "Use Live Today Bar (Evening BTST Mode)",
    value=default_live_btst,
    help="Automatically turns ON between 2:00 PM and 3:30 PM IST so you see today's live closing strength for 3:05–3:25 PM BTST buys.",
)

st.sidebar.subheader("📰 Fresh News & Guardrails")
news_max_hours = st.sidebar.slider(
    "Max News Age (Hours)", 12, 72, 36, step=6,
    help="Strictly ignores Google News headlines older than this window.",
)
news_bonus_pts = st.sidebar.slider(
    "Fresh Catalyst Bonus Points", 0, 30, 20,
    help="Extra points awarded when a verified corporate catalyst headline was published within the Max News Age window.",
)
top_n_news = st.sidebar.slider(
    "News Deep-Scan Top Candidates", 15, 45, 30,
    help="Fetches live Google News RSS headlines concurrently for top technical setups.",
)

run_btn = st.sidebar.button("🚀 Run Dual-Algorithm Scan", type="primary")

trade_dt, next_trade_dt = get_active_trading_dates(now_ist)

st.title("📈 Top Gainer & BTST Radar (v7) — Reality-Calibrated")
if is_market_hours(now_ist) and use_live_afternoon:
    mode_banner = "⚡ Evening BTST Live Mode: Evaluating today's live intraday strength for 3:05–3:25 PM BTST buys."
elif is_market_hours(now_ist):
    mode_banner = "🔒 Completed Close Lock: Evaluating last finalized close (best for 9:15 AM Intraday Rebounds)."
else:
    mode_banner = "✅ Completed Daily Session Data Active."

st.caption(
    f"Scan Time: {now_ist.strftime('%a, %d %b %Y • %I:%M %p IST')}  |  "
    f"Universe: {len(tickers)} NSE Stocks  |  "
    f"Capital/Trade: ₹{capital_per_trade:,}  |  "
    f"Min ATR: {min_atr_pct:.1f}%\n\n"
    f"{mode_banner}"
)

cache_key = (
    f"v7_{universe_choice}_{len(tickers)}_{use_live_afternoon}_"
    f"{capital_per_trade}_{min_atr_pct}_{news_max_hours}_{news_bonus_pts}_{top_n_news}"
)

if run_btn or st.session_state.get("last_key_v7") != cache_key:
    with st.spinner(f"Running independent Intraday & BTST algorithms across {len(tickers)} NSE stocks..."):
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
                if last_close <= 0 or last_close > capital_per_trade:
                    continue

                prev_close = float(close.iloc[-2])
                prev2_close = float(close.iloc[-3])
                day_high = float(high.iloc[-1])
                day_low = float(low.iloc[-1])

                pct_1d = ((last_close - prev_close) / prev_close) * 100
                pct_2d = ((last_close - prev2_close) / prev2_close) * 100

                day_range = day_high - day_low
                close_pos = ((last_close - day_low) / day_range) if day_range > 0 else 0.5

                rsi_14 = compute_rsi(close, 14)
                atr_14 = compute_atr(df, 14)
                atr_pct = (atr_14 / last_close) * 100
                if atr_pct < min_atr_pct:
                    continue

                dma_20 = float(close.rolling(20).mean().iloc[-1])
                low_52w = float(close.min())

                avg_vol_20 = float(vol.rolling(20).mean().iloc[-1])
                last_vol = float(vol.iloc[-1])
                vol_ratio = (last_vol / avg_vol_20) if avg_vol_20 > 0 else 1.0

                dist_52w_low = ((last_close - low_52w) / low_52w) * 100
                dist_dma20 = ((last_close - dma_20) / dma_20) * 100

                sec_name, sec_sym = SECTOR_MAP.get(sym, ("Nifty 50", "^NSEI"))
                sec_bullish, sec_chg = sector_cache.get(sec_sym, (nifty_bullish, nifty_change))

                # ALGORITHM 1: INTRADAY SCORE (Max 80 tech pts)
                # Focuses on oversold mean-reversion dips, high ATR% swing potential, and volume activity
                id_dip = 0.0
                if -8.5 <= pct_1d <= -1.2:
                    id_dip += 22.0
                elif -1.2 < pct_1d <= -0.3:
                    id_dip += 10.0
                if pct_2d <= -2.5:
                    id_dip += 8.0

                id_rsi = 22.0 if rsi_14 < 36 else (15.0 if rsi_14 < 44 else (6.0 if rsi_14 < 52 else 0.0))
                id_atr = min(max((atr_pct - 1.2) / 2.3, 0.0), 1.0) * 16.0
                id_sec = 12.0 if sec_chg <= -1.0 else (7.0 if sec_bullish else 4.0)
                id_tech = id_dip + id_rsi + id_atr + id_sec

                # ALGORITHM 2: 1-DAY SWING / BTST SCORE (Max 80 tech pts)
                # Focuses on green trend continuation, closing near day's high, above 20-DMA, and volume accumulation
                btst_close = max((close_pos - 0.55) / 0.45, 0.0) * 30.0 if pct_1d > 0 else 0.0
                if 0.5 <= pct_1d <= 7.5:
                    btst_mom = 16.0
                elif 0.0 < pct_1d < 0.5:
                    btst_mom = 8.0
                else:
                    btst_mom = 0.0

                btst_trend = 10.0 if last_close >= dma_20 else 2.0
                btst_vol = min(max((vol_ratio - 0.9) / 1.1, 0.0), 1.0) * 14.0
                btst_macro = (6.0 if sec_bullish else 2.0) + (4.0 if (nifty_bullish or us_bullish) else 1.0)

                # Exhaustion & Circuit Guardrail: penalize over-extended runs (>7.5% jump or RSI > 78)
                exhaustion_penalty = 0.0
                if pct_1d > 7.5:
                    exhaustion_penalty += 18.0
                if rsi_14 > 78.0:
                    exhaustion_penalty += 12.0

                btst_tech = max(btst_close + btst_mom + btst_trend + btst_vol + btst_macro - exhaustion_penalty, 0.0)

                prelim_items.append(
                    {
                        "sym": sym,
                        "clean_name": sym.replace(".NS", ""),
                        "sec_name": sec_name,
                        "sec_sym": sec_sym,
                        "sec_chg": sec_chg,
                        "last_close": last_close,
                        "pct_1d": pct_1d,
                        "close_pos": close_pos,
                        "rsi_14": rsi_14,
                        "atr_14": atr_14,
                        "atr_pct": atr_pct,
                        "vol_ratio": vol_ratio,
                        "id_tech": id_tech,
                        "btst_tech": btst_tech,
                        "exhausted": exhaustion_penalty > 0,
                        "best_tech": max(id_tech, btst_tech),
                    }
                )
            except Exception:
                continue

        prelim_items.sort(key=lambda x: x["best_tech"], reverse=True)
        top_syms_tuple = tuple(item["sym"] for item in prelim_items[:top_n_news])

        if news_bonus_pts > 0 and top_syms_tuple:
            news_cache, hits_map = fetch_parallel_news(top_syms_tuple, news_max_hours)
        else:
            news_cache, hits_map = {}, {}

        max_possible = 80.0 + float(news_bonus_pts)
        rows = []
        for item in prelim_items:
            sym = item["sym"]
            hits = hits_map.get(sym, 0)
            news_pts = min(hits / 2.0, 1.0) * float(news_bonus_pts)

            id_score = round(((item["id_tech"] + news_pts) / max_possible) * 100, 1)
            btst_score = round(((item["btst_tech"] + news_pts) / max_possible) * 100, 1)

            ref_price = item["last_close"]
            atr = item["atr_14"]
            qty = max(int(math.floor(capital_per_trade / ref_price)), 1)
            deployed = round(qty * ref_price, 2)

            # Intraday Levels (1.0x ATR target / 0.6x ATR SL) & MIS Net Profit
            id_target = round(ref_price + (1.0 * atr), 2)
            id_sl = round(ref_price - (0.6 * atr), 2)
            id_turnover = qty * (ref_price + id_target)
            id_costs = calculate_zerodha_costs(id_turnover, is_delivery=False)
            id_net_profit = round((qty * (id_target - ref_price)) - id_costs, 2)

            # 1-Day Swing BTST Levels (1.6x ATR target / 0.9x ATR SL) & CNC Delivery Net Profit
            btst_target = round(ref_price + (1.6 * atr), 2)
            btst_sl = round(ref_price - (0.9 * atr), 2)
            btst_turnover = qty * (ref_price + btst_target)
            btst_costs = calculate_zerodha_costs(btst_turnover, is_delivery=True)
            btst_net_profit = round((qty * (btst_target - ref_price)) - btst_costs, 2)

            id_buy, id_sell, btst_buy, btst_sell = build_independent_schedules(
                item["pct_1d"],
                item["close_pos"],
                item["rsi_14"],
                hits > 0,
                trade_dt,
                next_trade_dt,
                now_ist,
            )

            triggers = []
            if hits > 0:
                triggers.append(f"📰 Fresh News ({hits})")
            if item["exhausted"]:
                triggers.append("⚠️ Over-Extended Penalized")
            if item["close_pos"] >= 0.80 and item["pct_1d"] > 0:
                triggers.append(f"🔥 Closed {int(item['close_pos']*100)}% High")
            if item["pct_1d"] <= -1.2:
                triggers.append(f"📉 {item['pct_1d']:+.1f}% Dip")
            if item["rsi_14"] < 40:
                triggers.append(f"🎯 RSI {item['rsi_14']:.0f}")
            if item["vol_ratio"] >= 1.3:
                triggers.append(f"📊 {item['vol_ratio']:.1f}x Vol")

            rows.append(
                {
                    "Symbol": item["clean_name"],
                    "Ticker": sym,
                    "Sector": item["sec_name"],
                    "BTST Score": btst_score,
                    "Intraday Score": id_score,
                    "Qty (Shares)": qty,
                    "Capital Used (₹)": deployed,
                    "Ref Price (₹)": round(ref_price, 2),
                    "BTST Buy (Evening)": btst_buy,
                    "BTST Sell (Tomorrow)": btst_sell,
                    "BTST Target (₹)": btst_target,
                    "BTST SL (₹)": btst_sl,
                    "BTST Net Profit (₹)": btst_net_profit,
                    "Intraday Buy": id_buy,
                    "Intraday Sell": id_sell,
                    "Intraday Target (₹)": id_target,
                    "Intraday SL (₹)": id_sl,
                    "Intraday Net Profit (₹)": id_net_profit,
                    "1D %": round(item["pct_1d"], 2),
                    "ATR %": round(item["atr_pct"], 2),
                    "Close Str %": int(round(item["close_pos"] * 100)),
                    "14D RSI": round(item["rsi_14"], 1),
                    "Vol Ratio": round(item["vol_ratio"], 2),
                    "Key Triggers": " | ".join(triggers) if triggers else "Sector / Index Beta",
                }
            )

        results_df = pd.DataFrame(rows) if rows else pd.DataFrame()
        st.session_state["scan_results_v7"] = results_df
        st.session_state["frames_dict_v7"] = frames_dict
        st.session_state["news_cache_v7"] = news_cache
        st.session_state["market_cues_v7"] = (nifty_change, us_avg_chg)
        st.session_state["last_key_v7"] = cache_key

results_df = st.session_state.get("scan_results_v7", pd.DataFrame())
frames_dict = st.session_state.get("frames_dict_v7", {})
news_cache = st.session_state.get("news_cache_v7", {})
nifty_change, us_avg_chg = st.session_state.get("market_cues_v7", (0.0, 0.0))

if not results_df.empty:
    top_btst = results_df.sort_values("BTST Score", ascending=False).iloc[0]
    top_id = results_df.sort_values("Intraday Score", ascending=False).iloc[0]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(
        "Nifty 50 Trend",
        f"{nifty_change:+.2f}%",
        "Bullish Tailwind" if nifty_change >= 0 else "Mean-Reversion Favored",
    )
    c2.metric(
        "Overnight US Cues",
        f"{us_avg_chg:+.2f}%",
        "Positive Cue" if us_avg_chg >= 0 else "Soft Global Cue",
    )
    c3.metric(
        "#1 1-Day Swing (BTST)",
        f"{top_btst['Symbol']} ({top_btst['BTST Score']})",
        f"{top_btst['Qty (Shares)']} sh | Net Est: +₹{top_btst['BTST Net Profit (₹)']:,.0f}",
    )
    c4.metric(
        "#1 Intraday Setup",
        f"{top_id['Symbol']} ({top_id['Intraday Score']})",
        f"{top_id['Qty (Shares)']} sh | Net Est: +₹{top_id['Intraday Net Profit (₹)']:,.0f}",
    )

    st.divider()

    f1, f2 = st.columns([2, 1])
    with f1:
        algo_view = st.radio(
            "Select Active Algorithm Ranking:",
            options=[
                "🌙 1-Day Swing / BTST Algorithm (Buy Evening -> Sell Tomorrow)",
                "⚡ Intraday Algorithm (Same-Day Bounce & Volatility)",
            ],
            horizontal=True,
        )
    with f2:
        show_top_k = st.selectbox("Rows to Display:", options=[15, 25, 40, 60], index=1)

    if algo_view.startswith("🌙"):
        ranked_df = results_df.sort_values(by="BTST Score", ascending=False).reset_index(drop=True)
        ranked_df.insert(0, "Rank", range(1, len(ranked_df) + 1))
        display_cols = [
            "Rank",
            "Symbol",
            "BTST Score",
            "Intraday Score",
            "Qty (Shares)",
            "Ref Price (₹)",
            "BTST Buy (Evening)",
            "BTST Sell (Tomorrow)",
            "BTST Target (₹)",
            "BTST SL (₹)",
            "BTST Net Profit (₹)",
            "1D %",
            "Close Str %",
            "ATR %",
            "Vol Ratio",
            "Key Triggers",
        ]
        st.subheader(f"🌙 Top {min(show_top_k, len(ranked_df))} 1-Day Swing (BTST) Picks")
        st.caption(
            "BTST Net Profit deducts Zerodha CNC delivery STT (0.1% buy + 0.1% sell), stamp duty, and ₹15.34 DP charge."
        )
    else:
        ranked_df = results_df.sort_values(by="Intraday Score", ascending=False).reset_index(drop=True)
        ranked_df.insert(0, "Rank", range(1, len(ranked_df) + 1))
        display_cols = [
            "Rank",
            "Symbol",
            "Intraday Score",
            "BTST Score",
            "Qty (Shares)",
            "Ref Price (₹)",
            "Intraday Buy",
            "Intraday Sell",
            "Intraday Target (₹)",
            "Intraday SL (₹)",
            "Intraday Net Profit (₹)",
            "1D %",
            "14D RSI",
            "ATR %",
            "Vol Ratio",
            "Key Triggers",
        ]
        st.subheader(f"⚡ Top {min(show_top_k, len(ranked_df))} Intraday Picks")
        st.caption(
            "Intraday Net Profit deducts Zerodha MIS brokerage (0.03% or ₹20), sell-side STT (0.025%), stamp duty, and GST."
        )

    st.dataframe(
        ranked_df[display_cols].head(show_top_k),
        use_container_width=True,
        hide_index=True,
    )

    st.divider()
    st.subheader("🔍 Stock Execution Ticket & Fresh News Inspector")
    selected_sym = st.selectbox(
        "Select a stock to view both Intraday and 1-Day Swing execution plans:",
        options=ranked_df["Ticker"].tolist(),
        format_func=lambda x: f"#{int(ranked_df.loc[ranked_df['Ticker']==x, 'Rank'].values[0])} — {x.replace('.NS', '')}",
    )

    sel_row = ranked_df[ranked_df["Ticker"] == selected_sym].iloc[0]

    t1, t2 = st.columns(2)
    with t1:
        st.info(
            f"**🌙 1-Day Swing / BTST Ticket ({sel_row['Symbol']}) — Score: {sel_row['BTST Score']}/100**\n\n"
            f"• **Buy Qty:** {sel_row['Qty (Shares)']} shares (~₹{sel_row['Capital Used (₹)']:,.0f})\n\n"
            f"• **Buy Window:** {sel_row['BTST Buy (Evening)']} IST\n\n"
            f"• **Sell Window:** {sel_row['BTST Sell (Tomorrow)']} IST\n\n"
            f"• **Target:** ₹{sel_row['BTST Target (₹)']}  |  **Stop-Loss:** ₹{sel_row['BTST SL (₹)']}  |  **Est. Net Profit:** +₹{sel_row['BTST Net Profit (₹)']:,.2f}"
        )
    with t2:
        st.success(
            f"**⚡ Intraday MIS Ticket ({sel_row['Symbol']}) — Score: {sel_row['Intraday Score']}/100**\n\n"
            f"• **Buy Qty:** {sel_row['Qty (Shares)']} shares (~₹{sel_row['Capital Used (₹)']:,.0f})\n\n"
            f"• **Buy Window:** {sel_row['Intraday Buy']} IST\n\n"
            f"• **Sell Window:** {sel_row['Intraday Sell']} IST\n\n"
            f"• **Target:** ₹{sel_row['Intraday Target (₹)']}  |  **Stop-Loss:** ₹{sel_row['Intraday SL (₹)']}  |  **Est. Net Profit:** +₹{sel_row['Intraday Net Profit (₹)']:,.2f}"
        )

    col_chart, col_news = st.columns([3, 2])
    with col_chart:
        cached_df = frames_dict.get(selected_sym)
        if cached_df is not None and not cached_df.empty and "Close" in cached_df.columns:
            st.line_chart(cached_df["Close"].dropna().tail(65), height=280)
        else:
            st.info("3-month chart unavailable for this symbol.")

    with col_news:
        st.markdown(f"**Verified Fresh Headlines (≤ {news_max_hours}h) for {sel_row['Symbol']}**")
        headlines = news_cache.get(selected_sym, [])
        if headlines:
            for title, age_str in headlines:
                st.markdown(f"- **{title}** *({age_str})*")
        else:
            st.info(f"No fresh news headlines published within the last {news_max_hours} hours.")
else:
    st.warning(
        "No stocks matched your current Capital per Trade or Min ATR % filter, or Yahoo Finance temporarily rate-limited the cloud IP. "
        "Try lowering **Min Daily Volatility (ATR %)** in the sidebar or click **Run Dual-Algorithm Scan**."
    )
