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

@st.cache_data(ttl=60)
def get_market_data(interval, period):
    df = yf.download(
        "GC=F",
        period=period,
        interval=interval,
        progress=False,
        auto_adjust=False
    )

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    return df.dropna()

def analyze_market(df):

    df = df.copy()

    df["EMA20"] = ta.trend.ema_indicator(df["Close"], 20)
    df["EMA50"] = ta.trend.ema_indicator(df["Close"], 50)
    df["EMA200"] = ta.trend.ema_indicator(df["Close"], 200)

    df["RSI"] = ta.momentum.rsi(df["Close"], 14)
    df["MACD"] = ta.trend.macd(df["Close"])
    df["MACD_SIGNAL"] = ta.trend.macd_signal(df["Close"])

    df["ATR"] = ta.volatility.average_true_range(
        df["High"], df["Low"], df["Close"], 14
    )

    return df.dropna()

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

def detect_structure(df):

    c = df.iloc[-2]

    previous = df.iloc[-22:-2]

    if c["Close"] > previous["High"].max():
        return "BULLISH"

    if c["Close"] < previous["Low"].min():
        return "BEARISH"

    return "NO CLEAR BREAK"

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

def detect_fvg(df):

    c = df.iloc[-2]
    three_candles_ago = df.iloc[-4]

    if c["Low"] > three_candles_ago["High"]:
        return "BULLISH FVG"

    if c["High"] < three_candles_ago["Low"]:
        return "BEARISH FVG"

    return "NO RECENT FVG"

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

try:

    raw15 = get_market_data("15m", "5d")
    raw1h = get_market_data("1h", "3mo")

    if len(raw15) < 220 or len(raw1h) < 220:
        st.error("Insufficient market data. Try refreshing later.")
        st.stop()

    df15 = analyze_market(raw15)
    df1h = analyze_market(raw1h)

    trend15 = detect_trend(df15)
    trend1h = detect_trend(df1h)

    structure15 = detect_structure(df15)
    structure1h = detect_structure(df1h)

    liquidity = detect_liquidity(df15)
    fvg = detect_fvg(df15)

    signal = generate_signal(
        df15, df1h, trend15, trend1h, structure15
    )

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

    st.success("MARKET DATA CONNECTED")
    st.caption("Data source: GC=F Gold Futures | Not broker XAUUSD")

    st.subheader("Market Information")

    col1, col2, col3 = st.columns(3)

    col1.metric("Reference Price", round(entry, 2))
    col2.metric("15M Trend", trend15)
    col3.metric("1H Trend", trend1h)

    st.subheader("Market Structure")

    col4, col5 = st.columns(2)

    col4.metric("15M Structure", structure15)
    col5.metric("1H Structure", structure1h)

    st.subheader("Liquidity & FVG")

    col6, col7 = st.columns(2)

    col6.metric("Liquidity", liquidity)
    col7.metric("Fair Value Gap", fvg)

    st.divider()

    st.subheader("AI Trading Signal")

    if signal == "BUY":
        st.success("BUY SIGNAL")

    elif signal == "SELL":
        st.error("SELL SIGNAL")

    else:
        st.warning("WAIT - NO COMPLETE SETUP")

    if signal != "WAIT":

        st.write("Entry:", round(entry, 2))
        st.write("Stop Loss:", round(sl, 2))
        st.write("Take Profit:", round(tp, 2))
        st.write("Risk Reward: 1:2")

        minimum_lot_risk = (
            abs(entry - sl) * CONTRACT_SIZE * MIN_LOT
        )

        st.subheader("Risk Management")

        st.metric("Account Balance", "$100")
        st.metric("Maximum Risk", "$1")
        st.metric(
            "Minimum Lot Risk",
            f"${minimum_lot_risk:.2f}"
        )

        if minimum_lot_risk > ACCOUNT_BALANCE * RISK_PERCENT / 100:
            st.error("NO TRADE: Minimum lot exceeds risk budget")
        else:
            st.info("Risk validation passed. Verify broker specifications.")

    else:
        st.info("No complete setup. Wait for confirmation.")

    st.caption(
        "Signals are experimental. GC=F is not Exness XAUUSD. "
        "No automatic trading or order execution."
    )

    st.caption(
        "Last completed 15M candle: "
        + str(df15.index[-2])
    )

except Exception as e:

    st.error("Market data error")
    st.write(str(e))
