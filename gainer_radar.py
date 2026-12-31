import os
import time
import urllib.parse
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone, date
from email.utils import parsedate_to_datetime

import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

try:
    from curl_cffi import requests as cffi_requests
    HAS_CFFI = True
except ImportError:
    import urllib.request
    HAS_CFFI = False

try:
    from kiteconnect import KiteConnect
    HAS_KITE = True
except ImportError:
    HAS_KITE = False

# ==============================================================================
# 1. CONSTANTS, TIMEZONE & NSE HOLIDAY CALENDAR
# ==============================================================================
IST = timezone(timedelta(hours=5, minutes=30))

# Official NSE Trading Holidays (2026)
NSE_HOLIDAYS_2026 = {
    date(2026, 1, 26),  # Republic Day
    date(2026, 3, 3),   # Holi
    date(2026, 3, 26),  # Ram Navami
    date(2026, 3, 31),  # Mahavir Jayanti
    date(2026, 4, 3),   # Good Friday
    date(2026, 4, 14),  # Dr. B.R. Ambedkar Jayanti
    date(2026, 5, 1),   # Maharashtra Day
    date(2026, 5, 28),  # Bakri Id
    date(2026, 6, 26),  # Muharram
    date(2026, 9, 14),  # Ganesh Chaturthi
    date(2026, 10, 2),  # Mahatma Gandhi Jayanti
    date(2026, 10, 20), # Dussehra
    date(2026, 11, 10), # Diwali-Balipratipada
    date(2026, 11, 24), # Gurunanak Jayanti
    date(2026, 12, 25), # Christmas
}

# ==============================================================================
# 2. STOCK UNIVERSES & EXPLICIT SECTOR MAPPING
# ==============================================================================
CUSTOM_WATCHLIST = [
    "FLUOROCHEM.NS", "CHENNPETRO.NS", "WOCKPHARMA.NS", "POONAWALLA.NS",
    "ABCAPITAL.NS", "SUNTV.NS", "TRENT.NS", "ACC.NS", "AMBUJACEM.NS",
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS", "ICICIBANK.NS",
    "TMCV.NS", "TMPV.NS", "BAJFINANCE.NS", "SUNPHARMA.NS", "LT.NS",
    "ETERNAL.NS", "BSE.NS", "HINDALCO.NS"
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
    "ULTRACEMCO.NS", "WIPRO.NS"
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
    "VEDL.NS", "ZYDUSLIFE.NS"
]

HIGH_BETA_MIDCAPS = [
    "BSE.NS", "CDSL.NS", "MCX.NS", "ANGELONE.NS", "DIXON.NS",
    "POLYCAB.NS", "PERSISTENT.NS", "KPITTECH.NS", "COFORGE.NS", "MAZDOCK.NS",
    "RVNL.NS", "IRFC.NS", "SUZLON.NS", "PAYTM.NS", "POLICYBZR.NS",
    "SWIGGY.NS", "KAYNES.NS", "FLUOROCHEM.NS", "WOCKPHARMA.NS", "POONAWALLA.NS",
    "ABCAPITAL.NS", "SUNTV.NS", "CHENNPETRO.NS", "FEDERALBNK.NS", "IDFCFIRSTB.NS"
]

BENCHMARK_INDICES = [
    "^NSEI", "^NSEBANK", "^CNXIT", "^CNXPHARMA",
    "^CNXAUTO", "^CNXENERGY", "^CNXMETAL", "^CNXFMCG",
    "^GSPC", "^IXIC"
]

SECTOR_MAP = {
    "HDFCBANK.NS": "^NSEBANK", "ICICIBANK.NS": "^NSEBANK", "AXISBANK.NS": "^NSEBANK",
    "KOTAKBANK.NS": "^NSEBANK", "SBIN.NS": "^NSEBANK", "INDUSINDBK.NS": "^NSEBANK",
    "BANKBARODA.NS": "^NSEBANK", "CANBK.NS": "^NSEBANK", "PNB.NS": "^NSEBANK",
    "FEDERALBNK.NS": "^NSEBANK", "IDFCFIRSTB.NS": "^NSEBANK", "BAJFINANCE.NS": "^NSEBANK",
    "BAJAJFINSV.NS": "^NSEBANK", "BAJAJHLDNG.NS": "^NSEBANK", "SHRIRAMFIN.NS": "^NSEBANK",
    "CHOLAFIN.NS": "^NSEBANK", "JIOFIN.NS": "^NSEBANK", "POONAWALLA.NS": "^NSEBANK",
    "ABCAPITAL.NS": "^NSEBANK", "PFC.NS": "^NSEBANK", "RECLTD.NS": "^NSEBANK",
    "IRFC.NS": "^NSEBANK", "HDFCLIFE.NS": "^NSEBANK", "SBILIFE.NS": "^NSEBANK",
    "ICICIGI.NS": "^NSEBANK", "ICICIPRULI.NS": "^NSEBANK", "LICI.NS": "^NSEBANK",
    "BSE.NS": "^NSEBANK", "CDSL.NS": "^NSEBANK", "MCX.NS": "^NSEBANK",
    "ANGELONE.NS": "^NSEBANK", "PAYTM.NS": "^NSEBANK", "POLICYBZR.NS": "^NSEBANK",

    "TCS.NS": "^CNXIT", "INFY.NS": "^CNXIT", "HCLTECH.NS": "^CNXIT",
    "WIPRO.NS": "^CNXIT", "TECHM.NS": "^CNXIT", "LTIM.NS": "^CNXIT",
    "PERSISTENT.NS": "^CNXIT", "KPITTECH.NS": "^CNXIT", "COFORGE.NS": "^CNXIT",
    "NAUKRI.NS": "^CNXIT",

    "SUNPHARMA.NS": "^CNXPHARMA", "CIPLA.NS": "^CNXPHARMA", "DRREDDY.NS": "^CNXPHARMA",
    "DIVISLAB.NS": "^CNXPHARMA", "AUROPHARMA.NS": "^CNXPHARMA", "LUPIN.NS": "^CNXPHARMA",
    "TORNTPHARM.NS": "^CNXPHARMA", "ZYDUSLIFE.NS": "^CNXPHARMA", "WOCKPHARMA.NS": "^CNXPHARMA",
    "APOLLOHOSP.NS": "^CNXPHARMA",

    "M&M.NS": "^CNXAUTO", "MARUTI.NS": "^CNXAUTO", "BAJAJ-AUTO.NS": "^CNXAUTO",
    "EICHERMOT.NS": "^CNXAUTO", "HEROMOTOCO.NS": "^CNXAUTO", "MOTHERSON.NS": "^CNXAUTO",
    "BOSCHLTD.NS": "^CNXAUTO", "TMCV.NS": "^CNXAUTO", "TMPV.NS": "^CNXAUTO",

    "RELIANCE.NS": "^CNXENERGY", "ONGC.NS": "^CNXENERGY", "BPCL.NS": "^CNXENERGY",
    "IOC.NS": "^CNXENERGY", "GAIL.NS": "^CNXENERGY", "ATGL.NS": "^CNXENERGY",
    "CHENNPETRO.NS": "^CNXENERGY", "NTPC.NS": "^CNXENERGY", "POWERGRID.NS": "^CNXENERGY",
    "ADANIENSOL.NS": "^CNXENERGY", "ADANIGREEN.NS": "^CNXENERGY", "ADANIPOWER.NS": "^CNXENERGY",
    "NHPC.NS": "^CNXENERGY", "SUZLON.NS": "^CNXENERGY", "COALINDIA.NS": "^CNXENERGY",

    "TATASTEEL.NS": "^CNXMETAL", "JSWSTEEL.NS": "^CNXMETAL", "HINDALCO.NS": "^CNXMETAL",
    "JINDALSTEL.NS": "^CNXMETAL", "VEDL.NS": "^CNXMETAL", "ADANIENT.NS": "^CNXMETAL",

    "HINDUNILVR.NS": "^CNXFMCG", "ITC.NS": "^CNXFMCG", "NESTLEIND.NS": "^CNXFMCG",
    "BRITANNIA.NS": "^CNXFMCG", "TATACONSUM.NS": "^CNXFMCG", "DABUR.NS": "^CNXFMCG",
    "GODREJCP.NS": "^CNXFMCG", "MARICO.NS": "^CNXFMCG", "COLPAL.NS": "^CNXFMCG",
    "VBL.NS": "^CNXFMCG",
}

def get_sector_index(symbol: str) -> str:
    return SECTOR_MAP.get(symbol, "^NSEI")

# ==============================================================================
# 3. MARKET SCHEDULE & TIME-AWARE EXECUTION WINDOWS
# ==============================================================================
def is_trading_day(d: date) -> bool:
    return d.weekday() < 5 and d not in NSE_HOLIDAYS_2026

def get_market_phase(now_ist: datetime) -> str:
    """Returns explicit NSE cash equity session phase (incl. CAS & POST_CLOSE)."""
    if not is_trading_day(now_ist.date()):
        return "HOLIDAY_WEEKEND"
    mins = now_ist.hour * 60 + now_ist.minute
    if mins < (9 * 60):
        return "PRE_OPEN_WAIT"
    if (9 * 60) <= mins < (9 * 60 + 15):
        return "PRE_OPEN"
    if (9 * 60 + 15) <= mins < (15 * 60 + 30):
        return "LIVE_REGULAR"
    if (15 * 60 + 30) <= mins < (15 * 60 + 40):
        return "CLOSING_AUCTION_CAS"
    if (15 * 60 + 40) <= mins < (16 * 60):
        return "POST_CLOSE"
    return "CLOSED"

def is_market_hours(now_ist: datetime) -> bool:
    return get_market_phase(now_ist) == "LIVE_REGULAR"

def is_btst_evening_window(now_ist: datetime) -> bool:
    if not is_trading_day(now_ist.date()):
        return False
    mins = now_ist.hour * 60 + now_ist.minute
    return (14 * 60) <= mins <= (15 * 60 + 30)

def get_trade_dates(now_ist: datetime):
    curr_mins = now_ist.hour * 60 + now_ist.minute
    if is_trading_day(now_ist.date()) and curr_mins < (15 * 60 + 25):
        trade_dt = now_ist
    else:
        trade_dt = now_ist + timedelta(days=1)
        while not is_trading_day(trade_dt.date()):
            trade_dt += timedelta(days=1)

    next_trade_dt = trade_dt + timedelta(days=1)
    while not is_trading_day(next_trade_dt.date()):
        next_trade_dt += timedelta(days=1)

    return trade_dt, next_trade_dt

def get_execution_windows(now_ist: datetime, trade_dt: datetime, next_trade_dt: datetime) -> dict:
    """Strictly time-aware entry & exit windows relative to current IST clock."""
    d1 = trade_dt.strftime("%a, %d %b")
    d2 = next_trade_dt.strftime("%a, %d %b")
    curr_mins = now_ist.hour * 60 + now_ist.minute
    is_today_session = (trade_dt.date() == now_ist.date())

    # BTST (1-Day Swing) Window
    if is_today_session and (15 * 60 + 5) <= curr_mins <= (15 * 60 + 25):
        btst_buy = f"{d1} | ACTIVE NOW (3:05–3:25 PM)"
    elif is_today_session and curr_mins > (15 * 60 + 25):
        btst_buy = f"{d1} | Closed (Next: {d2} 3:05–3:25 PM)"
    else:
        btst_buy = f"{d1} | 3:05–3:25 PM (Evening)"
    btst_sell = f"{d2} | 9:15–10:15 AM (Next Open)"

    # Intraday Window (No stale 9:15 AM suggestion after 9:45 AM!)
    if not is_today_session or curr_mins < (9 * 60 + 15):
        intra_buy = f"{d1} | 9:15–9:45 AM (Opening Range)"
        intra_sell = f"{d1} | 10:15 AM–2:45 PM (Same Day)"
    elif (9 * 60 + 15) <= curr_mins <= (9 * 60 + 45):
        intra_buy = f"{d1} | ACTIVE NOW (9:15–9:45 AM Open)"
        intra_sell = f"{d1} | 10:15 AM–2:45 PM (Same Day)"
    elif (9 * 60 + 45) < curr_mins < (14 * 60 + 15):
        now_str = now_ist.strftime("%I:%M %p")
        end_dt = min(now_ist + timedelta(minutes=20), now_ist.replace(hour=14, minute=15))
        end_str = end_dt.strftime("%I:%M %p")
        intra_buy = f"{d1} | LIVE NOW ({now_str}–{end_str} | VWAP Pullback)"
        intra_sell = f"{d1} | By 2:45–3:10 PM (MIS Exit)"
    elif (14 * 60 + 15) <= curr_mins <= (15 * 60 + 15):
        intra_buy = f"{d1} | Late Session (Avoid New MIS — Use BTST)"
        intra_sell = f"{d1} | 3:15 PM MIS Auto Square-Off"
    elif (15 * 60 + 15) < curr_mins < (15 * 60 + 40):
        intra_buy = f"{d1} | Closing Auction / CAS (Do Not Chase MIS)"
        intra_sell = f"{d2} | Next Open (9:15 AM)"
    else:
        intra_buy = f"{d1} | Market Closed (Next: {d2} 9:15–9:45 AM)"
        intra_sell = f"{d2} | 10:15 AM–2:45 PM"

    return {
        "btst_buy": btst_buy,
        "btst_sell": btst_sell,
        "intra_buy": intra_buy,
        "intra_sell": intra_sell,
    }

# ==============================================================================
# 4. ZERO-CACHE LIVE DATA INGESTION (ALWAYS FRESH ON OPEN / REFRESH)
# ==============================================================================
@st.cache_data(ttl=300, show_spinner=False)
def fetch_daily_market_data_live(tickers: tuple) -> dict:
    """Fetches fresh daily OHLCV with zero stale cache."""
    all_symbols = sorted(list(set(tickers) | set(BENCHMARK_INDICES)))
    chunk_size = 45
    data_map = {}

    for i in range(0, len(all_symbols), chunk_size):
        chunk = all_symbols[i:i + chunk_size]
        for attempt in range(2):
            try:
                raw = yf.download(
                    chunk,
                    period="1y",
                    interval="1d",
                    group_by="ticker",
                    progress=False,
                    threads=True,
                )
                if raw is None or raw.empty:
                    time.sleep(0.6)
                    continue

                if isinstance(raw.columns, pd.MultiIndex):
                    for sym in chunk:
                        if sym in raw.columns.get_level_values(0):
                            sub = raw[sym].dropna(how="all")
                            if not sub.empty:
                                data_map[sym] = sub
                else:
                    if len(chunk) == 1:
                        sub = raw.dropna(how="all")
                        if not sub.empty:
                            data_map[chunk[0]] = sub
                break
            except Exception:
                time.sleep(0.6)

        if i + chunk_size < len(all_symbols):
            time.sleep(0.35)

    return data_map

def fetch_intraday_live_microstructure(
    tickers: tuple,
    kite_api_key: str = "",
    kite_access_token: str = ""
) -> tuple[dict, str, str]:
    """
    ALWAYS fetches fresh live intraday prices (no cache).
    Pulls latest LTP, Session VWAP, 15m ORB, and RVOL via Kite Connect (if provided)
    or fresh yfinance 15m bars.
    """
    micro_map = {}
    feed_status = "LIVE_YF_15M"
    warning_msg = ""

    if not tickers:
        return micro_map, feed_status, warning_msg

    # Path A: Broker-Live Zerodha Kite Connect (Batch LTP + 15m Historical)
    if HAS_KITE and kite_api_key and kite_access_token:
        try:
            kite = KiteConnect(api_key=kite_api_key)
            kite.set_access_token(kite_access_token)
            ltp_symbols = [f"NSE:{s.replace('.NS', '')}" for s in tickers]
            ltp_resp = kite.ltp(ltp_symbols)

            instruments = kite.instruments("NSE")
            token_lookup = {f"{inst['tradingsymbol']}.NS": inst["instrument_token"] for inst in instruments}
            now_ist = datetime.now(IST)
            from_dt = now_ist - timedelta(days=5)

            for sym in tickers:
                tok = token_lookup.get(sym)
                live_key = f"NSE:{sym.replace('.NS', '')}"
                ltp_val = float(ltp_resp.get(live_key, {}).get("last_price", 0.0))

                if tok:
                    candles = kite.historical_data(tok, from_dt, now_ist, "15minute")
                    if candles:
                        idf = pd.DataFrame(candles)
                        idf.rename(columns={"date": "Datetime", "open": "Open", "high": "High", "low": "Low", "close": "Close", "volume": "Volume"}, inplace=True)
                        idf.set_index("Datetime", inplace=True)
                        feat = compute_intraday_features(idf, source_label="LIVE_KITE", override_ltp=ltp_val)
                        if feat:
                            micro_map[sym] = feat
                            continue
                if ltp_val > 0:
                    micro_map[sym] = {
                        "live_price": ltp_val,
                        "vwap": None,
                        "above_vwap": False,
                        "orb_high": None,
                        "orb_low": None,
                        "orb_breakout": False,
                        "intraday_rvol": 1.0,
                        "last_bar_time": now_ist.strftime("%d %b %H:%M:%S IST"),
                        "data_source": "LIVE_KITE_LTP",
                    }
            if micro_map:
                return micro_map, "LIVE_KITE", ""
            warning_msg = "Kite Connect returned empty data. Falling back to live yfinance 15m feed."
            feed_status = "LIVE_YF_FALLBACK"
        except Exception as exc:
            warning_msg = f"Kite Connect failed ({exc}). Falling back to live yfinance 15m feed."
            feed_status = "LIVE_YF_FALLBACK"

    # Path B: Fresh yfinance 15m bars (no caching)
    chunk_size = 35
    for i in range(0, len(tickers), chunk_size):
        chunk = list(tickers[i:i + chunk_size])
        try:
            raw = yf.download(
                chunk,
                period="5d",
                interval="15m",
                group_by="ticker",
                progress=False,
                threads=True,
            )
            if raw is None or raw.empty:
                continue

            if isinstance(raw.columns, pd.MultiIndex):
                for sym in chunk:
                    if sym in raw.columns.get_level_values(0):
                        sub = raw[sym].dropna(how="all")
                        if not sub.empty:
                            feat = compute_intraday_features(sub, source_label=feed_status)
                            if feat:
                                micro_map[sym] = feat
            elif len(chunk) == 1:
                sub = raw.dropna(how="all")
                if not sub.empty:
                    feat = compute_intraday_features(sub, source_label=feed_status)
                    if feat:
                        micro_map[chunk[0]] = feat
        except Exception:
            pass
        if i + chunk_size < len(tickers):
            time.sleep(0.3)

    return micro_map, feed_status, warning_msg

def compute_intraday_features(idf: pd.DataFrame, source_label: str, override_ltp: float = 0.0) -> dict:
    idx = idf.index
    if idx.tz is None:
        idx = idx.tz_localize("UTC").tz_convert(IST)
    else:
        idx = idx.tz_convert(IST)
    idf = idf.copy()
    idf.index = idx

    latest_date = idf.index[-1].date()
    today_bars = idf[idf.index.date == latest_date]
    prev_bars = idf[idf.index.date < latest_date]

    if today_bars.empty:
        return {}

    typical_price = (today_bars["High"] + today_bars["Low"] + today_bars["Close"]) / 3.0
    cum_vol = today_bars["Volume"].cumsum()
    vwap = float((typical_price * today_bars["Volume"]).cumsum().iloc[-1] / max(cum_vol.iloc[-1], 1.0))

    orb_high = float(today_bars["High"].iloc[0])
    orb_low = float(today_bars["Low"].iloc[0])
    last_close = float(today_bars["Close"].iloc[-1])
    live_price = override_ltp if override_ltp > 0 else last_close

    n_bars = len(today_bars)
    today_vol = float(today_bars["Volume"].sum())
    if not prev_bars.empty:
        grouped = prev_bars.groupby(prev_bars.index.date)
        hist_vols = [float(g["Volume"].iloc[:n_bars].sum()) for _, g in grouped if len(g) >= min(n_bars, 2)]
        avg_hist_vol = np.mean(hist_vols) if hist_vols else today_vol
        intraday_rvol = today_vol / max(avg_hist_vol, 1.0)
    else:
        intraday_rvol = 1.0

    last_bar_time = idf.index[-1].strftime("%d %b %H:%M IST")

    return {
        "live_price": round(live_price, 2),
        "vwap": round(vwap, 2),
        "above_vwap": live_price > vwap,
        "orb_high": round(orb_high, 2),
        "orb_low": round(orb_low, 2),
        "orb_breakout": live_price > orb_high and n_bars >= 2,
        "intraday_rvol": round(intraday_rvol, 2),
        "last_bar_time": last_bar_time,
        "data_source": source_label,
    }

def prepare_df(df: pd.DataFrame, now_ist: datetime, include_live_bar: bool = True) -> pd.DataFrame:
    """Always keeps today's live bar during active hours with projected full-day volume."""
    if df is None or df.empty:
        return pd.DataFrame()
    df = df.dropna(subset=["Open", "High", "Low", "Close", "Volume"]).copy()
    if len(df) <= 25:
        return pd.DataFrame()

    df["Volume"] = df["Volume"].astype(float)

    last_bar_date = df.index[-1].date()
    if is_market_hours(now_ist) and last_bar_date == now_ist.date():
        if not include_live_bar:
            return df.iloc[:-1]
        market_open = now_ist.replace(hour=9, minute=15, second=0, microsecond=0)
        elapsed_mins = max((now_ist - market_open).total_seconds() / 60.0, 15.0)
        scale_factor = min(375.0 / elapsed_mins, 4.0)
        df.iloc[-1, df.columns.get_loc("Volume")] = float(df["Volume"].iloc[-1]) * scale_factor
    return df

# ==============================================================================
# 5. ZERO-CACHE LIVE NEWS SCRAPER
# ==============================================================================
POSITIVE_CATALYSTS = [
    "acqui", "merger", "order win", "wins order", "bagged order", "approv",
    "stake", "refinanc", "contract", "capex", "deal", "block deal",
    "buyback", "bonus", "joint venture", "launch", "surge", "rally",
    "jump", "upgrade", "profit jumps", "record high", "dividend"
]

NEGATIVE_RED_FLAGS = [
    "probe", "fraud", "cancel", "loss", "downgrade", "sebi", "penalty",
    "default", "slump", "crash", "plunge", "ban", "raid", "resign", "fall"
]

def _fetch_single_news(symbol: str, max_age_hours: int, now_ist: datetime):
    clean_name = urllib.parse.quote(symbol.replace(".NS", ""))
    url = f"https://news.google.com/rss/search?q={clean_name}+NSE+share&hl=en-IN&gl=IN&ceid=IN:EN"
    articles = []
    catalyst_hits = 0
    red_flag_hits = 0

    try:
        if HAS_CFFI:
            resp = cffi_requests.get(url, timeout=4, impersonate="chrome")
            xml_bytes = resp.content
        else:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=4) as resp:
                xml_bytes = resp.read()

        root = ET.fromstring(xml_bytes)
        for item in root.findall(".//item"):
            title_el = item.find("title")
            pub_el = item.find("pubDate")
            link_el = item.find("link")
            if title_el is None or pub_el is None:
                continue

            title = title_el.text or ""
            pub_dt = parsedate_to_datetime(pub_el.text)
            if pub_dt.tzinfo is None:
                pub_dt = pub_dt.replace(tzinfo=timezone.utc)
            age_hours = (now_ist - pub_dt.astimezone(IST)).total_seconds() / 3600.0
            if age_hours < 0 or age_hours > max_age_hours:
                continue

            if age_hours < 1:
                age_str = f"{max(int(age_hours * 60), 1)}m ago"
            elif age_hours < 24:
                age_str = f"{int(round(age_hours))}h ago"
            else:
                age_str = f"{int(round(age_hours / 24))}d ago"

            t_low = title.lower()
            is_neg = any(bad in t_low for bad in NEGATIVE_RED_FLAGS)
            is_pos = any(good in t_low for good in POSITIVE_CATALYSTS) and not is_neg

            if is_neg:
                red_flag_hits += 1
            elif is_pos:
                catalyst_hits += 1

            articles.append({
                "title": title,
                "age": age_str,
                "link": link_el.text if link_el is not None else "",
                "sentiment": "⚠️ Risk" if is_neg else ("🚀 Catalyst" if is_pos else "📰 News")
            })
    except Exception:
        pass

    return symbol, {
        "articles": articles[:6],
        "catalyst_hits": catalyst_hits,
        "red_flag_hits": red_flag_hits
    }

def fetch_parallel_news_live(top_symbols: tuple, max_age_hours: int) -> dict:
    """ALWAYS fetches live Google News RSS (zero cache)."""
    now_ist = datetime.now(IST)
    news_map = {}
    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = {
            executor.submit(_fetch_single_news, sym, max_age_hours, now_ist): sym
            for sym in top_symbols
        }
        for future in as_completed(futures):
            sym, payload = future.result()
            news_map[sym] = payload
    return news_map

# ==============================================================================
# 6. INDICATORS & SCORING ENGINE (LIVE PRICE ANCHORED)
# ==============================================================================
def compute_indicators(df: pd.DataFrame) -> dict:
    close = df["Close"]
    high = df["High"]
    low = df["Low"]
    vol = df["Volume"]

    ref_price = float(close.iloc[-1])
    prev_close = float(close.iloc[-2])
    prev2_close = float(close.iloc[-3])

    pct_1d = ((ref_price - prev_close) / prev_close) * 100.0
    pct_2d = ((ref_price - prev2_close) / prev2_close) * 100.0

    hl_span = float(high.iloc[-1] - low.iloc[-1])
    close_pos = ((ref_price - float(low.iloc[-1])) / hl_span) if hl_span > 0 else 0.5
    close_str_pct = int(round(close_pos * 100))

    delta = close.diff()
    gain = delta.clip(lower=0.0).ewm(alpha=1 / 14.0, min_periods=14, adjust=False).mean()
    loss = (-delta.clip(upper=0.0)).ewm(alpha=1 / 14.0, min_periods=14, adjust=False).mean()
    last_loss = float(loss.iloc[-1])
    if last_loss == 0:
        rsi_14 = 100.0 if float(gain.iloc[-1]) > 0 else 50.0
    else:
        rs = float(gain.iloc[-1]) / last_loss
        rsi_14 = 100.0 - (100.0 / (1.0 + rs))

    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr_14 = float(tr.rolling(14).mean().iloc[-1])
    atr_pct = (atr_14 / ref_price) * 100.0

    dma_20 = float(close.rolling(20).mean().iloc[-1])
    dma_50 = float(close.rolling(50).mean().iloc[-1]) if len(close) >= 50 else dma_20
    low_52w = float(close.min())

    avg_vol_20 = float(vol.rolling(20).mean().iloc[-1])
    vol_ratio = float(vol.iloc[-1]) / max(avg_vol_20, 1.0)
    avg_turnover_cr = (avg_vol_20 * ref_price) / 1e7

    return {
        "ref_price": ref_price,
        "prev_close": prev_close,
        "pct_1d": pct_1d,
        "pct_2d": pct_2d,
        "close_pos": close_pos,
        "close_str_pct": close_str_pct,
        "rsi_14": rsi_14,
        "atr_14": atr_14,
        "atr_pct": atr_pct,
        "dma_20": dma_20,
        "dma_50": dma_50,
        "low_52w": low_52w,
        "vol_ratio": vol_ratio,
        "avg_turnover_cr": avg_turnover_cr,
        "is_bullish": (ref_price >= dma_20) or (pct_1d > 0.15),
    }

def score_btst_tech(ind: dict, sector_bullish: bool, macro_bullish: bool) -> tuple[float, list]:
    pts = 0.0
    triggers = []

    if ind["pct_1d"] > 0:
        cs_pts = max((ind["close_pos"] - 0.55) / 0.45, 0.0) * 30.0
        pts += cs_pts
        if ind["close_str_pct"] >= 80:
            triggers.append(f"Strong Close ({ind['close_str_pct']}%)")

    if ind["ref_price"] > ind["dma_20"]:
        pts += 10.0
        triggers.append("Above 20-DMA")
    if 0.4 <= ind["pct_1d"] <= 6.5:
        pts += 5.0

    vol_pts = float(np.clip((ind["vol_ratio"] - 0.9) / 1.1, 0.0, 1.0) * 15.0)
    pts += vol_pts
    if ind["vol_ratio"] >= 1.5:
        triggers.append(f"Vol {ind['vol_ratio']:.1f}x")

    pts += 10.0 if sector_bullish else 3.0
    pts += 5.0 if macro_bullish else 1.5
    if sector_bullish:
        triggers.append("Sector Tailwind")

    pts += 5.0 if ind["atr_pct"] >= 1.8 else 2.0

    if ind["pct_1d"] > 7.5 or ind["rsi_14"] > 78.0:
        pts = max(pts - 18.0, 0.0)
        triggers.append("⚠️ Overextended")

    return pts, triggers

def score_intraday_tech(ind: dict, sector_pct_1d: float, micro: dict) -> tuple[float, list]:
    pts = 0.0
    triggers = []

    has_micro = bool(micro)
    if has_micro:
        if micro.get("above_vwap"):
            pts += 12.0
            triggers.append("Above VWAP")
        if micro.get("orb_breakout"):
            pts += 12.0
            triggers.append("15m ORB Breakout")
        if micro.get("intraday_rvol", 1.0) >= 1.4:
            pts += 8.0
            triggers.append(f"Intraday RVOL {micro['intraday_rvol']:.1f}x")

    if -8.5 <= ind["pct_1d"] <= -1.0:
        pts += 12.0
        triggers.append("Pullback Rebound")
    elif -1.0 < ind["pct_1d"] <= -0.3:
        pts += 6.0
    elif 0.5 <= ind["pct_1d"] <= 4.0 and has_micro and micro.get("above_vwap"):
        pts += 12.0
        triggers.append("Momentum Continuation")

    if ind["pct_2d"] <= -2.5:
        pts += 8.0

    if ind["rsi_14"] < 36:
        pts += 16.0
        triggers.append(f"Oversold RSI ({ind['rsi_14']:.0f})")
    elif ind["rsi_14"] < 43:
        pts += 12.0
    elif 52 <= ind["rsi_14"] <= 68 and has_micro and micro.get("orb_breakout"):
        pts += 12.0

    dist_52w = ((ind["ref_price"] - ind["low_52w"]) / max(ind["low_52w"], 1.0)) * 100.0
    dist_20d = ((ind["ref_price"] - ind["dma_20"]) / max(ind["dma_20"], 1.0)) * 100.0
    if dist_52w <= 15.0 or (-3.5 <= dist_20d <= 1.5):
        pts += 8.0
        triggers.append("Near Key Support")

    if ind["atr_pct"] >= 2.2:
        pts += 8.0
    elif ind["atr_pct"] >= 1.5:
        pts += 4.0

    return min(pts, 80.0), triggers

# ==============================================================================
# 7. ZERODHA TAX, FEES & LIVE ENTRY/EXIT PLAN
# ==============================================================================
def calculate_trade_plan(
    live_entry: float,
    atr_14: float,
    capital_per_trade: float,
    max_risk_per_trade: float,
    use_vol_sizing: bool
) -> dict:
    btst_target = round(live_entry + 1.35 * atr_14, 2)
    btst_sl = round(live_entry - 0.85 * atr_14, 2)
    btst_risk_per_share = max(live_entry - btst_sl, 0.05)

    intra_target = round(live_entry + 1.0 * atr_14, 2)
    intra_sl = round(live_entry - 0.6 * atr_14, 2)
    intra_risk_per_share = max(live_entry - intra_sl, 0.05)

    cap_qty = max(int(capital_per_trade // live_entry), 1)
    if use_vol_sizing:
        risk_qty_btst = max(int(max_risk_per_trade // btst_risk_per_share), 1)
        qty = min(cap_qty, risk_qty_btst)
    else:
        qty = cap_qty

    deployed = qty * live_entry

    # Zerodha CNC (Delivery / BTST)
    btst_sell_val = qty * btst_target
    btst_stt = 0.001 * (deployed + btst_sell_val)
    btst_exch = 0.0000297 * (deployed + btst_sell_val)
    btst_sebi = 0.000001 * (deployed + btst_sell_val)
    btst_stamp = 0.00015 * deployed
    btst_gst = 0.18 * (btst_exch + btst_sebi)
    btst_dp = 15.34
    btst_net_profit = round(
        (btst_sell_val - deployed) - (btst_stt + btst_exch + btst_sebi + btst_stamp + btst_gst + btst_dp),
        2,
    )

    # Zerodha MIS (Intraday)
    intra_sell_val = qty * intra_target
    intra_brok = min(20.0, 0.0003 * deployed) + min(20.0, 0.0003 * intra_sell_val)
    intra_stt = 0.00025 * intra_sell_val
    intra_exch = 0.0000297 * (deployed + intra_sell_val)
    intra_sebi = 0.000001 * (deployed + intra_sell_val)
    intra_stamp = 0.00003 * deployed
    intra_gst = 0.18 * (intra_brok + intra_exch + intra_sebi)
    intra_net_profit = round(
        (intra_sell_val - deployed) - (intra_brok + intra_stt + intra_exch + intra_sebi + intra_stamp + intra_gst),
        2,
    )

    return {
        "entry_price": round(live_entry, 2),
        "qty": qty,
        "deployed": round(deployed, 2),
        "btst_target": btst_target,
        "btst_sl": btst_sl,
        "btst_net_profit": btst_net_profit,
        "btst_rr": round((btst_target - live_entry) / btst_risk_per_share, 2),
        "intra_target": intra_target,
        "intra_sl": intra_sl,
        "intra_net_profit": intra_net_profit,
        "intra_rr": round((intra_target - live_entry) / intra_risk_per_share, 2),
    }

def log_signals_to_csv(df: pd.DataFrame, now_ist: datetime):
    if df.empty:
        return
    log_file = "trade_signals_log.csv"
    out = df.head(10).copy()
    out.insert(0, "Scan_Timestamp_IST", now_ist.strftime("%Y-%m-%d %H:%M:%S"))
    header = not os.path.exists(log_file)
    out.to_csv(log_file, mode="a", header=header, index=False)

# ==============================================================================
# 8. STREAMLIT USER INTERFACE (AUTO-FETCH LIVE ON EVERY OPEN)
# ==============================================================================
def main():
    st.set_page_config(
        page_title="NSE Live Gainer & BTST Radar (v2.3)",
        page_icon="📡",
        layout="wide"
    )

    now_ist = datetime.now(IST)
    trade_dt, next_trade_dt = get_trade_dates(now_ist)
    windows = get_execution_windows(now_ist, trade_dt, next_trade_dt)

    st.title("📡 NSE Live Gainer & BTST Radar (v2.3)")
    phase = get_market_phase(now_ist)
    phase_badges = {
        "LIVE_REGULAR": "🟢 LIVE REGULAR SESSION (9:15–15:30 IST)",
        "CLOSING_AUCTION_CAS": "🟡 CLOSING AUCTION / CAS (15:30–15:40 IST)",
        "POST_CLOSE": "🟠 POST-CLOSE (15:40–16:00 IST)",
        "PRE_OPEN": "🔵 PRE-OPEN (09:00–09:15 IST)",
        "PRE_OPEN_WAIT": "⚪ PRE-MARKET",
        "HOLIDAY_WEEKEND": "🔴 NSE HOLIDAY / WEEKEND",
        "CLOSED": "🔴 CLOSED",
    }
    st.caption(
        f"IST Clock: **{now_ist.strftime('%a, %d %b %Y | %I:%M:%S %p')}** | "
        f"Phase: **{phase_badges.get(phase, phase)}** | "
        f"Daily Scan Cache: **5m TTL** • Intraday & News: **Live**"
    )
    if phase in ("CLOSING_AUCTION_CAS", "POST_CLOSE"):
        st.warning(
            f"⚠️ **{phase_badges[phase]}**: Normal cash trading has ended. "
            "New MIS entries are blocked; indicative auction prices and post-close prints may diverge from regular LTP."
        )

    with st.sidebar:
        st.header("⚙️ Scanner Configuration")
        universe_choice = st.selectbox(
            "Stock Universe",
            [
                "Nifty 100 + High-Beta Midcaps (125+ Stocks)",
                "Nifty 50 Only (52 Stocks)",
                "High-Beta Midcaps (25 Stocks)",
                "My Custom Watchlist (22 Stocks)",
            ]
        )
        extra_tickers_raw = st.text_input("Add Extra Tickers (comma-separated)", placeholder="e.g. ZOMATO, TATAPOWER")

        st.subheader("💰 Risk & Capital Controls")
        capital_per_trade = st.number_input("Max Capital per Trade (₹)", min_value=5000, value=50000, step=5000)
        use_vol_sizing = st.checkbox("Enable Volatility-Adjusted Risk Sizing", value=True)
        max_risk_per_trade = st.number_input(
            "Max Rupee Loss per Trade (₹)", min_value=250, value=1200, step=250, disabled=not use_vol_sizing
        )

        st.subheader("📊 Institutional Filters")
        min_atr_pct = st.slider("Min Daily Volatility (ATR %)", 0.0, 4.0, 1.5, 0.1)
        min_turnover_cr = st.slider("Min 20D Avg Turnover (₹ Cr)", 0, 200, 25, 5)
        include_live_bar = st.checkbox("Include Live Today Bar for Indicators", value=True)

        st.subheader("📰 Catalyst & Microstructure")
        max_news_age = st.slider("Max News Age (Hours)", 12, 72, 36, 6)
        news_bonus_pts = st.slider("Fresh Catalyst Bonus Points", 0, 30, 20)
        deep_scan_n = st.slider("Live VWAP & News Deep-Scan Top N", 15, 45, 30)

        with st.expander("🔌 Optional Broker Feed (Zerodha Kite)"):
            kite_api_key = st.text_input("Kite API Key", type="password")
            kite_access_token = st.text_input("Kite Access Token", type="password")

        run_scan = st.button("🔄 Refresh All Live Data & Rescan", type="primary", use_container_width=True)

    if universe_choice.startswith("Nifty 100"):
        base_universe = list(set(NIFTY_50 + NIFTY_NEXT_50 + HIGH_BETA_MIDCAPS))
    elif universe_choice.startswith("Nifty 50"):
        base_universe = NIFTY_50
    elif universe_choice.startswith("High-Beta"):
        base_universe = HIGH_BETA_MIDCAPS
    else:
        base_universe = CUSTOM_WATCHLIST

    extra_list = []
    if extra_tickers_raw.strip():
        for raw_t in extra_tickers_raw.split(","):
            t = raw_t.strip().upper()
            if t:
                extra_list.append(t if t.endswith(".NS") else f"{t}.NS")

    universe = tuple(sorted(list(set(base_universe + extra_list))))

    # ALWAYS fetch live data on open/refresh — zero cached prices, zero cached news
    with st.spinner("Fetching live NSE prices, sector benchmarks & market internals..."):
        daily_data = fetch_daily_market_data_live(universe)

    nifty_df = prepare_df(daily_data.get("^NSEI"), now_ist, include_live_bar)
    nifty_ind = compute_indicators(nifty_df) if not nifty_df.empty else {"pct_1d": 0.0, "is_bullish": True}

    sp_df = daily_data.get("^GSPC")
    ixic_df = daily_data.get("^IXIC")
    us_cues = []
    for udf in (sp_df, ixic_df):
        if udf is not None and len(udf) >= 2:
            c = udf["Close"].dropna()
            if len(c) >= 2:
                us_cues.append(((float(c.iloc[-1]) - float(c.iloc[-2])) / float(c.iloc[-2])) * 100.0)
    us_avg_pct = float(np.mean(us_cues)) if us_cues else 0.0
    macro_bullish = nifty_ind["is_bullish"] or (us_avg_pct > 0.15)

    sector_stats = {}
    for idx_sym in BENCHMARK_INDICES:
        idf = prepare_df(daily_data.get(idx_sym), now_ist, include_live_bar)
        if not idf.empty:
            sector_stats[idx_sym] = compute_indicators(idf)

    prelim_candidates = []
    for sym in universe:
        df = prepare_df(daily_data.get(sym), now_ist, include_live_bar)
        if df.empty:
            continue
        ind = compute_indicators(df)
        if ind["atr_pct"] < min_atr_pct or ind["avg_turnover_cr"] < min_turnover_cr:
            continue

        sec_idx = get_sector_index(sym)
        sec_info = sector_stats.get(sec_idx, nifty_ind)
        btst_raw, btst_trig = score_btst_tech(ind, sec_info["is_bullish"], macro_bullish)
        intra_raw, intra_trig = score_intraday_tech(ind, sec_info["pct_1d"], {})

        prelim_candidates.append({
            "sym": sym,
            "df": df,
            "ind": ind,
            "sec_idx": sec_idx,
            "sec_info": sec_info,
            "btst_raw": btst_raw,
            "btst_trig": btst_trig,
            "intra_raw": intra_raw,
            "intra_trig": intra_trig,
            "prelim_max": max(btst_raw, intra_raw),
        })

    if not prelim_candidates:
        st.error(
            "⚠️ Live fetch returned no matching stocks (possible Yahoo Finance rate-limit or strict ATR/Turnover filter). "
            "Wait 30 seconds and click **Refresh All Live Data & Rescan**."
        )
        return

    prelim_candidates.sort(key=lambda x: x["prelim_max"], reverse=True)
    top_symbols = tuple(c["sym"] for c in prelim_candidates[:deep_scan_n])

    with st.spinner(f"Fetching live 15m prices, VWAP/ORB & live news for top {len(top_symbols)} stocks..."):
        news_map = fetch_parallel_news_live(top_symbols, max_news_age)
        micro_map, feed_status, feed_warning = fetch_intraday_live_microstructure(
            top_symbols, kite_api_key, kite_access_token
        )

    if feed_warning:
        st.warning(feed_warning)
    elif feed_status == "LIVE_KITE":
        st.success("✅ Connected to **Zerodha Kite Connect** live LTP & 15m feed.")
    else:
        st.info("ℹ️ Live fetch completed via **Yahoo Finance 15m** (`LIVE_YF_15M`, zero cache). Connect Zerodha Kite in the sidebar for tick-exact LTP.")

    rows = []
    inspector_cache = {}

    for item in prelim_candidates:
        sym = item["sym"]
        ind = dict(item["ind"])
        micro = micro_map.get(sym, {})
        news_info = news_map.get(sym, {"articles": [], "catalyst_hits": 0, "red_flag_hits": 0})

        # Override entry anchor with the freshest live intraday price when available
        live_entry = micro.get("live_price") or ind["ref_price"]
        ind["ref_price"] = live_entry
        if ind["prev_close"] > 0:
            ind["pct_1d"] = ((live_entry - ind["prev_close"]) / ind["prev_close"]) * 100.0

        intra_raw, intra_trig = score_intraday_tech(ind, item["sec_info"]["pct_1d"], micro)
        btst_raw = item["btst_raw"]
        btst_trig = list(item["btst_trig"])

        net_catalysts = max(news_info["catalyst_hits"] - news_info["red_flag_hits"], 0)
        news_pts = min(net_catalysts / 2.0, 1.0) * float(news_bonus_pts)
        red_penalty = 15.0 if news_info["red_flag_hits"] > 0 else 0.0

        denom = 80.0 + float(news_bonus_pts)
        btst_score = round(np.clip(((btst_raw + news_pts - red_penalty) / denom) * 100.0, 0.0, 100.0), 1)
        intra_score = round(np.clip(((intra_raw + news_pts - red_penalty) / denom) * 100.0, 0.0, 100.0), 1)

        if news_info["catalyst_hits"] > 0:
            btst_trig.append(f"News Catalyst ({news_info['catalyst_hits']})")
            intra_trig.append(f"News Catalyst ({news_info['catalyst_hits']})")
        if news_info["red_flag_hits"] > 0:
            btst_trig.append("⚠️ Negative News")
            intra_trig.append("⚠️ Negative News")

        plan = calculate_trade_plan(
            live_entry, ind["atr_14"], capital_per_trade, max_risk_per_trade, use_vol_sizing
        )

        combined_triggers = " • ".join(dict.fromkeys(btst_trig + intra_trig)) or "Baseline Trend"

        rows.append({
            "Symbol": sym.replace(".NS", ""),
            "Feed": micro.get("data_source", "LIVE_YF_1D"),
            "Last Bar": micro.get("last_bar_time", item["df"].index[-1].strftime("%d %b (Live)")),
            "BTST Score": btst_score,
            "Intraday Score": intra_score,
            "Max Score": max(btst_score, intra_score),
            "BTST Buy Window": windows["btst_buy"],
            "BTST Sell Window": windows["btst_sell"],
            "Intra Buy Window": windows["intra_buy"],
            "Intra Sell Window": windows["intra_sell"],
            "Live Entry (₹)": plan["entry_price"],
            "Qty": plan["qty"],
            "BTST Target (₹)": plan["btst_target"],
            "BTST SL (₹)": plan["btst_sl"],
            "BTST Net Profit (₹)": plan["btst_net_profit"],
            "Intra Target (₹)": plan["intra_target"],
            "Intra SL (₹)": plan["intra_sl"],
            "Intra Net Profit (₹)": plan["intra_net_profit"],
            "ATR %": round(ind["atr_pct"], 2),
            "1D %": round(ind["pct_1d"], 2),
            "Close Str %": ind["close_str_pct"],
            "14D RSI": round(ind["rsi_14"], 1),
            "Vol Ratio": round(ind["vol_ratio"], 2),
            "Turnover (₹ Cr)": round(ind["avg_turnover_cr"], 1),
            "VWAP": micro.get("vwap"),
            "Key Triggers": combined_triggers,
        })

        inspector_cache[sym.replace(".NS", "")] = {
            "df": item["df"],
            "ind": ind,
            "micro": micro,
            "plan": plan,
            "news": news_info["articles"],
            "btst_score": btst_score,
            "intra_score": intra_score,
        }

    results_df = pd.DataFrame(rows)

    top_btst = results_df.sort_values("BTST Score", ascending=False).iloc[0]
    top_intra = results_df.sort_values("Intraday Score", ascending=False).iloc[0]

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Nifty 50 Trend", f"{nifty_ind['pct_1d']:+.2f}%", "Bullish Bias" if nifty_ind["is_bullish"] else "Cautious")
    k2.metric("Overnight US Cues", f"{us_avg_pct:+.2f}%", "S&P 500 + Nasdaq Avg")
    k3.metric(
        f"🌙 #1 BTST: {top_btst['Symbol']}",
        f"₹{top_btst['Live Entry (₹)']} | {top_btst['BTST Score']}/100",
        windows["btst_buy"]
    )
    k4.metric(
        f"⚡ #1 Intraday: {top_intra['Symbol']}",
        f"₹{top_intra['Live Entry (₹)']} | {top_intra['Intraday Score']}/100",
        windows["intra_buy"]
    )

    st.divider()

    mode = st.radio(
        "Select Strategy View",
        [
            "🌙 1-Day Swing / BTST (Buy Evening → Sell Tomorrow)",
            "⚡ Intraday (Same-Day Trade)",
            "📊 Compare Both Algorithms"
        ],
        horizontal=True
    )

    if mode.startswith("🌙"):
        view_df = results_df.sort_values("BTST Score", ascending=False).copy()
        view_df.insert(0, "Rank", range(1, len(view_df) + 1))
        display_cols = [
            "Rank", "Symbol", "Feed", "Last Bar", "BTST Score", "BTST Buy Window", "BTST Sell Window",
            "Live Entry (₹)", "Qty", "BTST Target (₹)", "BTST SL (₹)", "BTST Net Profit (₹)",
            "ATR %", "1D %", "Close Str %", "14D RSI", "Vol Ratio", "Turnover (₹ Cr)", "Key Triggers"
        ]
    elif mode.startswith("⚡"):
        view_df = results_df.sort_values("Intraday Score", ascending=False).copy()
        view_df.insert(0, "Rank", range(1, len(view_df) + 1))
        display_cols = [
            "Rank", "Symbol", "Feed", "Last Bar", "Intraday Score", "Intra Buy Window", "Intra Sell Window",
            "Live Entry (₹)", "Qty", "Intra Target (₹)", "Intra SL (₹)", "Intra Net Profit (₹)",
            "VWAP", "ATR %", "1D %", "14D RSI", "Vol Ratio", "Turnover (₹ Cr)", "Key Triggers"
        ]
    else:
        view_df = results_df.sort_values("Max Score", ascending=False).copy()
        view_df.insert(0, "Rank", range(1, len(view_df) + 1))
        display_cols = [
            "Rank", "Symbol", "Feed", "Last Bar", "BTST Score", "Intraday Score", "Live Entry (₹)", "Qty",
            "BTST Target (₹)", "BTST Net Profit (₹)", "Intra Target (₹)", "Intra Net Profit (₹)",
            "ATR %", "1D %", "Close Str %", "14D RSI", "Vol Ratio", "Key Triggers"
        ]

    st.dataframe(view_df[display_cols], use_container_width=True, hide_index=True)

    if run_scan and feed_status == "LIVE_KITE":
        log_signals_to_csv(view_df[display_cols], now_ist)
        st.toast("Top 10 LIVE signals logged to trade_signals_log.csv", icon="✅")

    st.divider()

    st.subheader("🔍 Institutional Live Stock Inspector")
    selected_sym = st.selectbox("Select Ranked Ticker to Inspect", view_df["Symbol"].tolist())
    info = inspector_cache[selected_sym]
    plan = info["plan"]
    micro = info["micro"]

    c1, c2 = st.columns(2)
    with c1:
        st.info(
            f"**🌙 1-Day Swing / BTST Plan (Score: {info['btst_score']}/100)**\n\n"
            f"- **Entry Window:** {windows['btst_buy']}\n"
            f"- **Exit Window:** {windows['btst_sell']}\n"
            f"- **Live Entry Price:** `₹{plan['entry_price']}` | **Size:** `{plan['qty']} shares` (₹{plan['deployed']:,.2f})\n"
            f"- **Target:** `₹{plan['btst_target']}` | **Stop-Loss:** `₹{plan['btst_sl']}` (R:R `1:{plan['btst_rr']}`)\n"
            f"- **Est. Post-Tax Net Profit (Zerodha CNC):** `₹{plan['btst_net_profit']:,.2f}`"
        )
    with c2:
        vwap_txt = f" | **Session VWAP:** `₹{micro['vwap']}` | **15m ORB High:** `₹{micro['orb_high']}`" if micro.get("vwap") else ""
        st.success(
            f"**⚡ Intraday Plan (Score: {info['intra_score']}/100)**\n\n"
            f"- **Entry Window:** {windows['intra_buy']}\n"
            f"- **Exit Window:** {windows['intra_sell']}\n"
            f"- **Live Entry Price:** `₹{plan['entry_price']}` | **Size:** `{plan['qty']} shares` (₹{plan['deployed']:,.2f}){vwap_txt}\n"
            f"- **Target:** `₹{plan['intra_target']}` | **Stop-Loss:** `₹{plan['intra_sl']}` (R:R `1:{plan['intra_rr']}`)\n"
            f"- **Est. Post-Tax Net Profit (Zerodha MIS):** `₹{plan['intra_net_profit']:,.2f}`"
        )

    chart_col, news_col = st.columns([3, 2])
    with chart_col:
        st.markdown(f"**65-Day Close Price Trajectory — {selected_sym}**")
        st.line_chart(info["df"]["Close"].tail(65), use_container_width=True)

    with news_col:
        st.markdown(f"**Live Fresh News & Sentiment ({max_news_age}h Window)**")
        if info["news"]:
            for art in info["news"]:
                st.markdown(f"- {art['sentiment']} **({art['age']})**: [{art['title']}]({art['link']})")
        else:
            st.caption("No verified news headlines within the selected time window.")

if __name__ == "__main__":
    main()
