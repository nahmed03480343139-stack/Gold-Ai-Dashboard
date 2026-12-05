
import streamlit as st
import yfinance as yf
import pandas as pd
import ta

from streamlit_autorefresh import st_autorefresh

# PAGE SETTINGS
st.set_page_config(
    page_title="GOLD AI SYSTEM",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# AUTO REFRESH: EVERY 60 SECONDS
st_autorefresh(
    interval=60 * 1000,
    key="gold_auto_refresh"
)

# SETTINGS
ACCOUNT_BALANCE = 100.0
RISK_PERCENT = 1.0
CONTRACT_SIZE = 100
MIN_LOT = 0.01
MAX_CANDLE_AGE_MINUTES = 45

# PROFESSIONAL DARK UI
st.markdown("""
<style>
.stApp {
    background: #0B1120;
    color: #E8EDF5;
}

[data-testid="stHeader"] {
    background: rgba(11,17,32,0.95);
}

.block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
    max-width: 1250px;
}

h1, h2, h3 {
    color: #F3C75B !important;
}

[data-testid="stMetric"] {
    background: #172236;
    border: 1px solid #293951;
    padding: 16px;
    border-radius: 12px;
}

[data-testid="stMetricLabel"] {
    color: #AAB8CC !important;
}

[data-testid="stMetricValue"] {
    color: #F3C75B !important;
}

div.stButton > button {
    background: #D5A83D;
    color: #101827;
    border: none;
    border-radius: 9px;
    font-weight: bold;
    min-height: 42px;
}

div.stButton > button:hover {
    background: #F3C75B;
    color: #101827;
}

hr {
    border-color: #293951;
}

[data-testid="stAlert"] {
    border-radius: 10px;
}
</style>
""", unsafe_allow_html=True)


# HEADER
st.markdown("""
<div style="
background:linear-gradient(120deg,#172236,#26364D);
padding:24px;
border-radius:16px;
border:1px solid #D5A83D;
margin-bottom:20px;">
<h1 style="margin:0;color:#F3C75B;">
GOLD AI SYSTEM
</h1>
<p style="color:#B8C5D8;margin-bottom:0;">
SMART GOLD MARKET ANALYSIS | 15M + 1H
</p>
</div>
""", unsafe_allow_html=True)

st.caption("Automatic dashboard refresh: Every 60 seconds")


# MARKET SESSION STATUS
def get_market_session_status(age_minutes):

    now = pd.Timestamp.now(tz="America/New_York")

    weekday = now.weekday()
    current_time = now.hour + now.minute / 60

    if weekday == 5:
        return "MARKET CLOSED (ESTIMATED)"

    if weekday == 6 and current_time < 18:
        return "MARKET CLOSED (ESTIMATED)"

    if weekday == 4 and current_time >= 17:
        return "MARKET CLOSED (ESTIMATED)"

    if weekday < 5 and 17 <= current_time < 18:
        return "MARKET CLOSED (ESTIMATED)"

    if age_minutes > MAX_CANDLE_AGE_MINUTES:
        return "DATA DELAYED"

    return "MARKET OPEN (ESTIMATED)"


# MARKET DATA
@st.cache_data(ttl=60)
def get_market_data(interval, period):

    df = yf.download(
        "GC=F",
        period=period,
        interval=interval,
        progress=False,
        auto_adjust=False
    )

    if df is None or df.empty:
        raise ValueError("No market data received.")

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    return df.dropna().sort_index()


# INDICATORS
def analyze_market(df):

    df = df.copy()

    df["EMA20"] = ta.trend.ema_indicator(df["Close"], 20)
    df["EMA50"] = ta.trend.ema_indicator(df["Close"], 50)
    df["EMA200"] = ta.trend.ema_indicator(df["Close"], 200)

    df["RSI"] = ta.momentum.rsi(df["Close"], 14)
    df["MACD"] = ta.trend.macd(df["Close"])
    df["MACD_SIGNAL"] = ta.trend.macd_signal(df["Close"])

    df["ATR"] = ta.volatility.average_true_range(
        df["High"],
        df["Low"],
        df["Close"],
        14
    )

    return df.dropna()


# TREND
def detect_trend(df):

    c = df.iloc[-2]

    if (
        c["Close"] > c["EMA20"] >
        c["EMA50"] > c["EMA200"]
        and c["RSI"] > 50
        and c["MACD"] > c["MACD_SIGNAL"]
    ):
        return "BULLISH"

    if (
        c["Close"] < c["EMA20"] <
        c["EMA50"] < c["EMA200"]
        and c["RSI"] < 50
        and c["MACD"] < c["MACD_SIGNAL"]
    ):
        return "BEARISH"

    return "SIDEWAYS / MIXED"


# MARKET STRUCTURE
def detect_structure(df):

    c = df.iloc[-2]
    previous = df.iloc[-22:-2]

    if c["Close"] > previous["High"].max():
        return "BULLISH"

    if c["Close"] < previous["Low"].min():
        return "BEARISH"

    return "NO CLEAR BREAK"


# LIQUIDITY
def detect_liquidity(df):

    c = df.iloc[-2]
    previous = df.iloc[-22:-2]

    buy_sweep = (
        c["High"] > previous["High"].max()
        and c["Close"] < previous["High"].max()
    )

    sell_sweep = (
        c["Low"] < previous["Low"].min()
        and c["Close"] > previous["Low"].min()
    )

    if buy_sweep:
        return "BUY-SIDE LIQUIDITY SWEPT"

    if sell_sweep:
        return "SELL-SIDE LIQUIDITY SWEPT"

    return "NO RECENT SWEEP"


# FAIR VALUE GAP
def detect_fvg(df):

    c = df.iloc[-2]
    previous = df.iloc[-4]

    if c["Low"] > previous["High"]:
        return "BULLISH FVG"

    if c["High"] < previous["Low"]:
        return "BEARISH FVG"

    return "NO RECENT FVG"


# SIGNAL ENGINE
def generate_signal(df15, df1h, trend15, trend1h, structure15):

    c = df15.iloc[-2]

    if (
        trend15 == "BULLISH"
        and trend1h == "BULLISH"
        and structure15 == "BULLISH"
        and c["RSI"] > 50
        and c["MACD"] > c["MACD_SIGNAL"]
    ):
        return "BUY"

    if (
        trend15 == "BEARISH"
        and trend1h == "BEARISH"
        and structure15 == "BEARISH"
        and c["RSI"] < 50
        and c["MACD"] < c["MACD_SIGNAL"]
    ):
        return "SELL"

    return "WAIT"


# MANUAL REFRESH
if st.button("REFRESH MARKET DATA"):

    st.cache_data.clear()
    st.rerun()


# MAIN DASHBOARD
try:

    raw15 = get_market_data("15m", "5d")
    raw1h = get_market_data("1h", "3mo")

    if len(raw15) < 220 or len(raw1h) < 220:
        st.error("Insufficient market data.")
        st.stop()

    df15 = analyze_market(raw15)
    df1h = analyze_market(raw1h)

    if len(df15) < 22 or len(df1h) < 22:
        st.error("Insufficient indicator data.")
        st.stop()

    # FRESHNESS CHECK
    last_completed_time = pd.Timestamp(df15.index[-2])

    if last_completed_time.tzinfo is None:
        last_completed_time = last_completed_time.tz_localize("UTC")
    else:
        last_completed_time = last_completed_time.tz_convert("UTC")

    now_utc = pd.Timestamp.now(tz="UTC")

    candle_age = now_utc - last_completed_time

    age_minutes = max(
        0,
        candle_age.total_seconds() / 60
    )

    data_is_fresh = age_minutes <= MAX_CANDLE_AGE_MINUTES

    market_status = get_market_session_status(age_minutes)

    # ANALYSIS
    trend15 = detect_trend(df15)
    trend1h = detect_trend(df1h)

    structure15 = detect_structure(df15)
    structure1h = detect_structure(df1h)

    liquidity = detect_liquidity(df15)
    fvg = detect_fvg(df15)

    signal = generate_signal(
        df15,
        df1h,
        trend15,
        trend1h,
        structure15
    )

    # SIGNAL SAFETY
    if not data_is_fresh or market_status != "MARKET OPEN (ESTIMATED)":
        signal = "WAIT"

    # PRICE
    c = df15.iloc[-2]

    entry = float(c["Close"])
    atr = float(c["ATR"])

    if signal == "BUY":
        sl = entry - (1.5 * atr)
        tp = entry + (3 * atr)

    elif signal == "SELL":
        sl = entry + (1.5 * atr)
        tp = entry - (3 * atr)

    else:
        sl = None
        tp = None

    # STATUS SECTION
    st.subheader("MARKET STATUS")

    status_col1, status_col2 = st.columns(2)

    status_col1.metric(
        "Market Session",
        market_status
    )

    status_col2.metric(
        "Last Candle Age",
        f"{age_minutes:.1f} min"
    )

    if market_status == "MARKET OPEN (ESTIMATED)":

        st.success("Market session estimated open.")

    elif market_status == "MARKET CLOSED (ESTIMATED)":

        st.warning("Market estimated closed. Signals blocked.")

    else:

        st.error("Data delayed. Signals blocked.")

    if data_is_fresh:
        st.success("MARKET DATA FRESH")
    else:
        st.error("STALE DATA — TRADING BLOCKED")

    st.caption(
        "GC=F Gold Futures | Not broker XAUUSD"
    )

    st.caption(
        "Last completed 15M candle: "
        + str(last_completed_time)
    )

    st.divider()

    # MARKET OVERVIEW
    st.subheader("MARKET OVERVIEW")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Gold Reference Price",
        f"{entry:.2f}"
    )

    col2.metric(
        "15M Trend",
        trend15
    )

    col3.metric(
        "1H Trend",
        trend1h
    )

    st.divider()

    # STRUCTURE
    st.subheader("MARKET STRUCTURE")

    col4, col5 = st.columns(2)

    col4.metric(
        "15M Structure",
        structure15
    )

    col5.metric(
        "1H Structure",
        structure1h
    )

    # LIQUIDITY
    st.divider()

    st.subheader("LIQUIDITY & FAIR VALUE GAP")

    col6, col7 = st.columns(2)

    col6.metric(
        "Liquidity",
        liquidity
    )

    col7.metric(
        "Fair Value Gap",
        fvg
    )

    st.divider()

    # TRADING SIGNAL
    st.subheader("AI TRADING SIGNAL")

    if market_status == "MARKET CLOSED (ESTIMATED)":

        st.warning("WAIT — MARKET ESTIMATED CLOSED")

    elif not data_is_fresh:

        st.error("WAIT — STALE MARKET DATA")

    elif signal == "BUY":

        st.success("BUY SIGNAL")

    elif signal == "SELL":

        st.error("SELL SIGNAL")

    else:

        st.warning("WAIT — NO COMPLETE SETUP")

    # TRADE PLAN
    if signal != "WAIT" and data_is_fresh:

        st.subheader("TRADE PLAN")

        trade1, trade2, trade3 = st.columns(3)

        trade1.metric("ENTRY", f"{entry:.2f}")
        trade2.metric("STOP LOSS", f"{sl:.2f}")
        trade3.metric("TAKE PROFIT", f"{tp:.2f}")

        st.caption("Risk Reward: 1:2")

        # RISK MANAGEMENT
        minimum_lot_risk = (
            abs(entry - sl) * CONTRACT_SIZE * MIN_LOT
        )

        st.subheader("RISK MANAGEMENT")

        risk1, risk2, risk3 = st.columns(3)

        risk1.metric(
            "Account Balance",
            f"${ACCOUNT_BALANCE:.2f}"
        )

        risk2.metric(
            "Maximum Risk",
            f"${ACCOUNT_BALANCE * RISK_PERCENT / 100:.2f}"
        )

        risk3.metric(
            "Minimum Lot Risk",
            f"${minimum_lot_risk:.2f}"
        )

        if minimum_lot_risk > ACCOUNT_BALANCE * RISK_PERCENT / 100:

            st.error("NO TRADE: Minimum lot exceeds risk budget.")

        else:

            st.info(
                "Risk validation passed. Verify broker specifications."
            )

    else:

        st.info(
            "No trade plan available. Wait for a valid setup "
            "and fresh market data."
        )

    # FOOTER
    st.divider()

    st.caption(
        "GOLD AI SYSTEM | Experimental market analysis"
    )

    st.caption(
        "GC=F is not Exness XAUUSD. "
        "Signals are not guaranteed. "
        "No automatic trading or order execution."
    )

    st.caption(
        "Market session status is estimated, not officially verified."
    )

except Exception as e:

    st.error("MARKET DATA ERROR")
    st.write(str(e))
