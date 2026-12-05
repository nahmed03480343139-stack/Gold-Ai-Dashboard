
import streamlit as st
import yfinance as yf
import pandas as pd
import ta

st.set_page_config(
    page_title="Gold AI System",
    page_icon="📊",
    layout="wide"
)

st.title("GOLD AI SYSTEM")
st.caption("Dynamic Gold Futures Analysis | 15M + 1H")

# SETTINGS
ACCOUNT_BALANCE = 100.0
RISK_PERCENT = 1.0
CONTRACT_SIZE = 100
MIN_LOT = 0.01
MAX_CANDLE_AGE_MINUTES = 45


# MARKET SESSION STATUS (ESTIMATE)
def get_market_session_status(age_minutes):

    now = pd.Timestamp.now(tz="America/New_York")

    weekday = now.weekday()
    current_time = now.hour + now.minute / 60

    # Saturday
    if weekday == 5:
        return "MARKET CLOSED (ESTIMATED)"

    # Sunday before 6 PM New York
    if weekday == 6 and current_time < 18:
        return "MARKET CLOSED (ESTIMATED)"

    # Friday after 5 PM New York
    if weekday == 4 and current_time >= 17:
        return "MARKET CLOSED (ESTIMATED)"

    # Approximate weekday maintenance break
    if weekday < 5 and 17 <= current_time < 18:
        return "MARKET CLOSED (ESTIMATED)"

    # Data freshness check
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
        raise ValueError("No market data received from Yahoo Finance.")

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    return df.dropna()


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
    three_candles_ago = df.iloc[-4]

    if c["Low"] > three_candles_ago["High"]:
        return "BULLISH FVG"

    if c["High"] < three_candles_ago["Low"]:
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


# REFRESH
if st.button("Refresh Market Data"):
    st.cache_data.clear()
    st.rerun()


# MAIN SYSTEM
try:

    raw15 = get_market_data("15m", "5d")
    raw1h = get_market_data("1h", "3mo")

    if len(raw15) < 220 or len(raw1h) < 220:
        st.error("Insufficient market data. Try refreshing later.")
        st.stop()

    df15 = analyze_market(raw15)
    df1h = analyze_market(raw1h)

    if len(df15) < 2 or len(df1h) < 2:
        st.error("Insufficient indicator data.")
        st.stop()

    # DATA FRESHNESS PROTECTION
    last_completed_time = pd.Timestamp(df15.index[-2])

    if last_completed_time.tzinfo is None:
        last_completed_time = last_completed_time.tz_localize("UTC")
    else:
        last_completed_time = last_completed_time.tz_convert("UTC")

    now_utc = pd.Timestamp.now(tz="UTC")

    candle_age = now_utc - last_completed_time
    age_minutes = max(0, candle_age.total_seconds() / 60)

    data_is_fresh = age_minutes <= MAX_CANDLE_AGE_MINUTES

    # MARKET SESSION STATUS
    market_status = get_market_session_status(age_minutes)

    # MARKET ANALYSIS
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

    # BLOCK SIGNALS WHEN DATA IS STALE OR MARKET ESTIMATED CLOSED
    if not data_is_fresh or market_status != "MARKET OPEN (ESTIMATED)":
        signal = "WAIT"

    # PRICE AND RISK LEVELS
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

    # MARKET STATUS DISPLAY
    st.subheader("Market Session Status")

    st.metric("Market Status", market_status)

    if market_status == "MARKET OPEN (ESTIMATED)":

        st.success("Estimated open session. Check data freshness.")

    elif market_status == "MARKET CLOSED (ESTIMATED)":

        st.warning("Estimated market closure. Trading signals blocked.")

    else:

        st.error("Data delayed. Trading signals blocked.")

    st.caption(
        "Session status is an estimate based on New York time, "
        "not an official exchange status."
    )

    # DATA STATUS
    if data_is_fresh:

        st.success("MARKET DATA FRESH")

    else:

        st.error("STALE DATA — TRADING SIGNALS BLOCKED")

    st.caption(
        "Data source: GC=F Gold Futures | Not broker XAUUSD"
    )

    st.metric(
        "Last Completed 15M Candle Age",
        f"{age_minutes:.1f} minutes"
    )

    st.caption(
        "Last completed candle: "
        + str(last_completed_time)
    )

    st.caption(
        f"Freshness threshold: {MAX_CANDLE_AGE_MINUTES} minutes"
    )

    # MARKET INFORMATION
    st.subheader("Market Information")

    col1, col2, col3 = st.columns(3)

    col1.metric("Reference Price", round(entry, 2))
    col2.metric("15M Trend", trend15)
    col3.metric("1H Trend", trend1h)

    # STRUCTURE
    st.subheader("Market Structure")

    col4, col5 = st.columns(2)

    col4.metric("15M Structure", structure15)
    col5.metric("1H Structure", structure1h)

    # LIQUIDITY AND FVG
    st.subheader("Liquidity & FVG")

    col6, col7 = st.columns(2)

    col6.metric("Liquidity", liquidity)
    col7.metric("Fair Value Gap", fvg)

    st.divider()

    # TRADING SIGNAL
    st.subheader("AI Trading Signal")

    if market_status == "MARKET CLOSED (ESTIMATED)":

        st.warning("WAIT — MARKET ESTIMATED CLOSED")

    elif not data_is_fresh:

        st.error("WAIT — STALE MARKET DATA")

    elif signal == "BUY":

        st.success("BUY SIGNAL")

    elif signal == "SELL":

        st.error("SELL SIGNAL")

    else:

        st.warning("WAIT - NO COMPLETE SETUP")

    # TRADE DETAILS
    if signal != "WAIT" and data_is_fresh:

        st.write("Entry:", round(entry, 2))
        st.write("Stop Loss:", round(sl, 2))
        st.write("Take Profit:", round(tp, 2))
        st.write("Risk Reward: 1:2")

        minimum_lot_risk = (
            abs(entry - sl) * CONTRACT_SIZE * MIN_LOT
        )

        st.subheader("Risk Management")

        st.metric("Account Balance", f"${ACCOUNT_BALANCE:.2f}")

        st.metric(
            "Maximum Risk",
            f"${ACCOUNT_BALANCE * RISK_PERCENT / 100:.2f}"
        )

        st.metric(
            "Minimum Lot Risk",
            f"${minimum_lot_risk:.2f}"
        )

        if minimum_lot_risk > ACCOUNT_BALANCE * RISK_PERCENT / 100:

            st.error("NO TRADE: Minimum lot exceeds risk budget")

        else:

            st.info(
                "Risk validation passed. Verify broker specifications."
            )

    else:

        st.info("No trade details: signal is blocked or no setup exists.")

    # DISCLAIMER
    st.caption(
        "Signals are experimental. GC=F is not Exness XAUUSD. "
        "No automatic trading or order execution."
    )

except Exception as e:

    st.error("Market data error")
    st.write(str(e))
