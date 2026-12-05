import streamlit as st
import yfinance as yf
import pandas as pd
import ta

from streamlit_autorefresh import st_autorefresh

# =========================================================
# GOLD AI SYSTEM | DASHBOARD + SIGNAL HISTORY
# =========================================================

st.set_page_config(
    page_title="GOLD AI SYSTEM",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Refresh dashboard every 60 seconds
st_autorefresh(interval=60 * 1000, key="gold_auto_refresh")

# ---------------- SETTINGS ----------------
ACCOUNT_BALANCE = 100.0
RISK_PERCENT = 1.0
CONTRACT_SIZE = 100       # Assumption only; verify broker instrument specs
MIN_LOT = 0.01            # Assumption only; verify broker minimum lot
MAX_CANDLE_AGE_MINUTES = 45
TICKER = "GC=F"

# ---------------- SESSION STORAGE ----------------
if "signal_history" not in st.session_state:
    st.session_state.signal_history = []

if "logged_candles" not in st.session_state:
    st.session_state.logged_candles = set()

# ---------------- PREMIUM DARK UI ----------------
st.markdown("""
<style>
:root {
    --gold: #E8BD55;
    --gold2: #F6D98A;
    --bg: #080E1A;
    --panel: #111C2D;
    --panel2: #17243A;
    --line: #293A55;
    --muted: #9EADC3;
    --white: #F2F5FA;
}
.stApp {
    background:
      radial-gradient(circle at 15% 0%, rgba(232,189,85,.09), transparent 28%),
      linear-gradient(145deg, #080E1A 0%, #0C1525 55%, #080E1A 100%);
    color: var(--white);
}
[data-testid="stHeader"] { background: rgba(8,14,26,.92); }
.block-container {
    max-width: 1450px;
    padding-top: 1.2rem;
    padding-bottom: 2.5rem;
}
h1, h2, h3 { color: var(--gold2) !important; }
p, label, span { color: inherit; }
[data-testid="stMetric"] {
    background: linear-gradient(145deg, #17243A, #101A2B);
    border: 1px solid #2B3D59;
    border-radius: 14px;
    padding: 15px 17px;
    box-shadow: 0 5px 18px rgba(0,0,0,.16);
}
[data-testid="stMetricLabel"] { color: #AAB8CC !important; }
[data-testid="stMetricValue"] { color: #F6D98A !important; }
[data-testid="stMetricDelta"] { color: #B9C7D9 !important; }
div.stButton > button, div.stDownloadButton > button {
    background: linear-gradient(100deg, #C99A35, #F0CE75);
    color: #111827;
    border: 0;
    border-radius: 10px;
    font-weight: 800;
    min-height: 42px;
}
div.stButton > button:hover, div.stDownloadButton > button:hover {
    background: #FFE19A;
    color: #101827;
    border: 0;
}
hr { border-color: #293A55; }
[data-testid="stAlert"] { border-radius: 12px; }
div[data-testid="stDataFrame"] {
    border: 1px solid #293A55;
    border-radius: 12px;
    overflow: hidden;
}
.gold-hero {
    background: linear-gradient(115deg, #17243A 0%, #263750 58%, #3A2D19 100%);
    border: 1px solid rgba(232,189,85,.65);
    border-radius: 20px;
    padding: 25px 28px;
    margin-bottom: 16px;
    box-shadow: 0 12px 35px rgba(0,0,0,.25);
}
.gold-kicker {
    color: #E8BD55;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 3px;
}
.gold-title {
    color: #FFE3A0;
    font-size: 34px;
    font-weight: 900;
    letter-spacing: 1.5px;
    margin: 4px 0;
}
.gold-subtitle {
    color: #B9C7D9;
    font-size: 13px;
    letter-spacing: 1.2px;
}
.section-label {
    color: #E8BD55;
    font-size: 12px;
    font-weight: 800;
    letter-spacing: 2px;
    margin: 8px 0 12px 0;
}
.info-card {
    background: linear-gradient(145deg, #17243A, #101A2B);
    border: 1px solid #293A55;
    border-radius: 14px;
    padding: 16px 18px;
    min-height: 88px;
}
.info-label {
    color: #9EADC3;
    font-size: 11px;
    letter-spacing: 1.2px;
    font-weight: 700;
}
.info-value {
    color: #F4D17A;
    font-size: 18px;
    font-weight: 800;
    margin-top: 7px;
}
.signal-buy {
    background: linear-gradient(110deg, rgba(16,105,75,.28), rgba(20,50,55,.6));
    border: 1px solid #20A879;
    border-radius: 16px;
    padding: 20px;
}
.signal-sell {
    background: linear-gradient(110deg, rgba(135,38,48,.3), rgba(55,28,42,.65));
    border: 1px solid #D45A68;
    border-radius: 16px;
    padding: 20px;
}
.signal-wait {
    background: linear-gradient(110deg, rgba(150,112,32,.22), rgba(54,47,32,.6));
    border: 1px solid #B58B39;
    border-radius: 16px;
    padding: 20px;
}
.signal-word {
    font-size: 27px;
    font-weight: 900;
    letter-spacing: 1.5px;
}
.signal-note { color: #C1CCDA; font-size: 13px; margin-top: 5px; }
.small-muted { color: #9EADC3; font-size: 11px; }
</style>
""", unsafe_allow_html=True)

# ---------------- HEADER ----------------
st.markdown("""
<div class="gold-hero">
  <div class="gold-kicker">INTELLIGENT MARKET MONITOR</div>
  <div class="gold-title">GOLD AI SYSTEM</div>
  <div class="gold-subtitle">SMART GOLD FUTURES ANALYSIS &nbsp; | &nbsp; 15M + 1H</div>
</div>
""", unsafe_allow_html=True)

top_a, top_b = st.columns([3, 1])
with top_a:
    st.caption("Automatic refresh: every 60 seconds · Analysis uses completed candles")
with top_b:
    if st.button("↻  REFRESH DATA", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# ---------------- MARKET SESSION ----------------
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

# ---------------- DATA ----------------
@st.cache_data(ttl=60)
def get_market_data(interval, period):
    df = yf.download(
        TICKER,
        period=period,
        interval=interval,
        progress=False,
        auto_adjust=False
    )
    if df is None or df.empty:
        raise ValueError(f"No {interval} market data received.")

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    required = ["Open", "High", "Low", "Close", "Volume"]
    missing = [column for column in required if column not in df.columns]
    if missing:
        raise ValueError("Missing market columns: " + ", ".join(missing))

    return df[required].dropna().sort_index()

# ---------------- INDICATORS ----------------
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

# ---------------- ANALYSIS FUNCTIONS ----------------
def detect_trend(df):
    c = df.iloc[-2]
    if (
        c["Close"] > c["EMA20"] > c["EMA50"] > c["EMA200"]
        and c["RSI"] > 50
        and c["MACD"] > c["MACD_SIGNAL"]
    ):
        return "BULLISH"
    if (
        c["Close"] < c["EMA20"] < c["EMA50"] < c["EMA200"]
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
    buy_sweep = c["High"] > previous["High"].max() and c["Close"] < previous["High"].max()
    sell_sweep = c["Low"] < previous["Low"].min() and c["Close"] > previous["Low"].min()
    if buy_sweep:
        return "BUY-SIDE LIQUIDITY SWEPT"
    if sell_sweep:
        return "SELL-SIDE LIQUIDITY SWEPT"
    return "NO RECENT SWEEP"

def detect_fvg(df):
    c = df.iloc[-2]
    previous = df.iloc[-4]
    if c["Low"] > previous["High"]:
        return "BULLISH FVG"
    if c["High"] < previous["Low"]:
        return "BEARISH FVG"
    return "NO RECENT FVG"

def generate_signal(df15, trend15, trend1h, structure15):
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

def signal_reason(signal, trend15, trend1h, structure15):
    if signal == "BUY":
        return "15M and 1H bullish alignment with bullish 15M structure."
    if signal == "SELL":
        return "15M and 1H bearish alignment with bearish 15M structure."
    return (
        "No complete trend and structure alignment. "
        f"15M: {trend15}; 1H: {trend1h}; structure: {structure15}."
    )

def fmt_price(value):
    return f"{value:,.2f}"

# ---------------- MAIN DASHBOARD ----------------
try:
    raw15 = get_market_data("15m", "5d")
    raw1h = get_market_data("1h", "3mo")

    if len(raw15) < 220 or len(raw1h) < 220:
        st.error("Insufficient market data to calculate the indicators safely.")
        st.stop()

    df15 = analyze_market(raw15)
    df1h = analyze_market(raw1h)

    if len(df15) < 22 or len(df1h) < 22:
        st.error("Insufficient indicator history.")
        st.stop()

    # Last completed 15M candle; provider timestamps may vary.
    candle_time = pd.Timestamp(df15.index[-2])
    if candle_time.tzinfo is None:
        candle_time = candle_time.tz_localize("UTC")
    else:
        candle_time = candle_time.tz_convert("UTC")

    now_utc = pd.Timestamp.now(tz="UTC")
    age_minutes = max(0, (now_utc - candle_time).total_seconds() / 60)
    data_is_fresh = age_minutes <= MAX_CANDLE_AGE_MINUTES
    market_status = get_market_session_status(age_minutes)

    trend15 = detect_trend(df15)
    trend1h = detect_trend(df1h)
    structure15 = detect_structure(df15)
    structure1h = detect_structure(df1h)
    liquidity = detect_liquidity(df15)
    fvg = detect_fvg(df15)

    setup_signal = generate_signal(df15, trend15, trend1h, structure15)
    c = df15.iloc[-2]

    entry = float(c["Close"])
    atr = float(c["ATR"])

    if setup_signal == "BUY":
        sl = entry - (1.5 * atr)
        tp = entry + (3.0 * atr)
    elif setup_signal == "SELL":
        sl = entry + (1.5 * atr)
        tp = entry - (3.0 * atr)
    else:
        sl = None
        tp = None

    max_risk_usd = ACCOUNT_BALANCE * RISK_PERCENT / 100
    minimum_lot_risk = (
        abs(entry - sl) * CONTRACT_SIZE * MIN_LOT
        if sl is not None else None
    )

    # Separate market setup from permission to consider a trade.
    if not data_is_fresh or market_status != "MARKET OPEN (ESTIMATED)":
        displayed_signal = "WAIT"
        execution_status = "BLOCKED — MARKET / DATA STATUS"
    elif setup_signal == "WAIT":
        displayed_signal = "WAIT"
        execution_status = "NO COMPLETE SETUP"
    elif minimum_lot_risk is not None and minimum_lot_risk > max_risk_usd:
        displayed_signal = setup_signal
        execution_status = "NO TRADE — RISK LIMIT"
    else:
        displayed_signal = setup_signal
        execution_status = "RISK CHECK PASSED — VERIFY BROKER SPECS"

    # ---------------- SIGNAL LOGGING ----------------
    # One record per completed 15M candle, not one record per page refresh.
    candle_key = candle_time.isoformat()
    if candle_key not in st.session_state.logged_candles:
        record = {
            "Candle Time UTC": candle_time.strftime("%Y-%m-%d %H:%M:%S"),
            "Recorded At UTC": now_utc.strftime("%Y-%m-%d %H:%M:%S"),
            "Signal": displayed_signal,
            "Setup": setup_signal,
            "Execution Status": execution_status,
            "Reference Price": round(entry, 2),
            "Stop Loss": round(sl, 2) if sl is not None else None,
            "Take Profit": round(tp, 2) if tp is not None else None,
            "15M Trend": trend15,
            "1H Trend": trend1h,
            "15M Structure": structure15,
            "Liquidity": liquidity,
            "FVG": fvg,
            "Data Age Minutes": round(age_minutes, 1),
            "Reason": signal_reason(setup_signal, trend15, trend1h, structure15)
        }
        st.session_state.signal_history.insert(0, record)
        st.session_state.logged_candles.add(candle_key)

    # ---------------- STATUS STRIP ----------------
    st.markdown('<div class="section-label">MARKET CONNECTION</div>', unsafe_allow_html=True)
    s1, s2, s3 = st.columns(3)
    s1.metric("MARKET SESSION", market_status)
    s2.metric("15M DATA AGE", f"{age_minutes:.1f} min")
    s3.metric("DATA QUALITY", "FRESH" if data_is_fresh else "STALE")

    if market_status == "MARKET OPEN (ESTIMATED)" and data_is_fresh:
        st.success("Data freshness check passed. Session status is estimated, not exchange-verified.")
    elif market_status == "MARKET CLOSED (ESTIMATED)":
        st.warning("Market is estimated closed. Trading signals are blocked.")
    else:
        st.error("Market data is stale or delayed. Trading signals are blocked.")

    st.caption(
        f"Source: Yahoo Finance {TICKER} Gold Futures · "
        f"Last completed 15M candle: {candle_time} · "
        "This is not broker XAUUSD data."
    )

    st.divider()

    # ---------------- OVERVIEW ----------------
    st.markdown('<div class="section-label">01 / MARKET OVERVIEW</div>', unsafe_allow_html=True)
    p1, p2, p3, p4 = st.columns(4)
    p1.metric("GOLD REFERENCE PRICE", fmt_price(entry))
    p2.metric("15M TREND", trend15)
    p3.metric("1H TREND", trend1h)
    p4.metric("15M RSI", f"{float(c['RSI']):.1f}")

    # ---------------- PRICE CHART ----------------
    st.markdown('<div class="section-label">02 / PRICE & TREND STRUCTURE</div>', unsafe_allow_html=True)
    chart_df = df15[["Close", "EMA20", "EMA50", "EMA200"]].tail(100).copy()
    chart_df.columns = ["Gold Price", "EMA 20", "EMA 50", "EMA 200"]
    st.line_chart(chart_df, height=310, use_container_width=True)
    st.caption("15M chart · Last 100 available candles · EMA overlays")

    # ---------------- STRUCTURE / LIQUIDITY ----------------
    st.markdown('<div class="section-label">03 / MARKET STRUCTURE</div>', unsafe_allow_html=True)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("15M STRUCTURE", structure15)
    m2.metric("1H STRUCTURE", structure1h)
    m3.metric("LIQUIDITY", liquidity)
    m4.metric("FAIR VALUE GAP", fvg)

    st.divider()

    # ---------------- SIGNAL ----------------
    st.markdown('<div class="section-label">04 / AI SIGNAL ENGINE</div>', unsafe_allow_html=True)
    if displayed_signal == "BUY":
        signal_class = "signal-buy"
        signal_note = "Bullish setup detected. Review risk eligibility before any independent decision."
    elif displayed_signal == "SELL":
        signal_class = "signal-sell"
        signal_note = "Bearish setup detected. Review risk eligibility before any independent decision."
    else:
        signal_class = "signal-wait"
        signal_note = "No actionable setup, or market/data safety checks are blocking signals."

    st.markdown(
        f'<div class="{signal_class}">'
        f'<div class="small-muted">CURRENT SYSTEM SIGNAL</div>'
        f'<div class="signal-word">{displayed_signal}</div>'
        f'<div class="signal-note">{signal_note}</div>'
        f'</div>',
        unsafe_allow_html=True
    )

    st.write("")
    st.metric("EXECUTION / RISK STATUS", execution_status)
    st.caption(signal_reason(setup_signal, trend15, trend1h, structure15))

    # ---------------- TRADE PLAN ----------------
    st.markdown('<div class="section-label">05 / TRADE PLAN & RISK CONTROL</div>', unsafe_allow_html=True)
    if setup_signal in ["BUY", "SELL"] and data_is_fresh and market_status == "MARKET OPEN (ESTIMATED)":
        t1, t2, t3 = st.columns(3)
        t1.metric("REFERENCE ENTRY", fmt_price(entry))
        t2.metric("STOP LOSS", fmt_price(sl))
        t3.metric("TAKE PROFIT", fmt_price(tp))

        r1, r2, r3 = st.columns(3)
        r1.metric("ACCOUNT BALANCE", f"${ACCOUNT_BALANCE:.2f}")
        r2.metric("MAXIMUM RISK (1%)", f"${max_risk_usd:.2f}")
        r3.metric("EST. MIN LOT RISK", f"${minimum_lot_risk:.2f}")

        if execution_status == "NO TRADE — RISK LIMIT":
            st.error("NO TRADE: Estimated minimum-lot risk is above the configured risk budget.")
        else:
            st.warning(
                "Risk calculation uses assumed contract size and minimum lot. "
                "Verify the exact Exness XAUUSD contract specifications before relying on it."
            )
        st.caption("Illustrative plan only. No order is placed by this dashboard.")
    else:
        st.info("No trade plan available. Wait for fresh data and a complete setup.")

    st.divider()

    # ---------------- SIGNAL HISTORY ----------------
    st.markdown('<div class="section-label">06 / SIGNAL HISTORY</div>', unsafe_allow_html=True)
    history = st.session_state.signal_history

    h1, h2 = st.columns([2, 1])
    with h1:
        st.caption(f"Recorded signals in this active browser session: {len(history)}")
    with h2:
        if st.button("CLEAR SESSION HISTORY", use_container_width=True):
            st.session_state.signal_history = []
            st.session_state.logged_candles = set()
            st.rerun()

    if history:
        history_df = pd.DataFrame(history)
        st.dataframe(
            history_df,
            use_container_width=True,
            hide_index=True
        )
        csv_data = history_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "DOWNLOAD SIGNAL HISTORY (CSV)",
            data=csv_data,
            file_name="gold_ai_signal_history.csv",
            mime="text/csv",
            use_container_width=True
        )
    else:
        st.info("No signal records yet.")

    # ---------------- FOOTER ----------------
    st.divider()
    st.markdown(
        '<div style="text-align:center;color:#9EADC3;font-size:11px;line-height:1.8;">'
        '<b style="color:#E8BD55;">GOLD AI SYSTEM</b><br>'
        'Experimental market analysis · 15M + 1H<br>'
        'Yahoo GC=F is Gold Futures, not broker XAUUSD. '
        'Signals are not guaranteed and no automatic trading is performed.<br>'
        'Signal history is held in the active Streamlit session; download CSV to keep a copy. '
        'It may reset after a session ends or the app restarts.<br>'
        'Market session status is an estimate, not official exchange confirmation.'
        '</div>',
        unsafe_allow_html=True
    )

except Exception as e:
    st.error("MARKET DATA / DASHBOARD ERROR")
    st.exception(e)
