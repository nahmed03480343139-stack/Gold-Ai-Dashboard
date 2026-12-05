
import streamlit as st
import yfinance as yf
import pandas as pd
import ta

from streamlit_autorefresh import st_autorefresh
from supabase import create_client
from supabase.lib.client_options import ClientOptions

# =========================================================
# GOLD AI SYSTEM
# Dashboard + Market Analysis + Supabase Signal History
# =========================================================

st.set_page_config(
    page_title="GOLD AI SYSTEM",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st_autorefresh(interval=60 * 1000, key="gold_auto_refresh")

# ---------------- CONFIGURATION ----------------

TICKER = "GC=F"
ACCOUNT_BALANCE = 100.0
RISK_PERCENT = 1.0
CONTRACT_SIZE = 100
MIN_LOT = 0.01
MAX_CANDLE_AGE_MINUTES = 45
HISTORY_LIMIT = 100

# ---------------- SIMPLE UI DESIGN ----------------

st.markdown("""
<style>
:root {
    --gold:#D9AE52;
    --goldlight:#F2D58C;
    --bg:#0B1220;
    --panel:#131E30;
    --line:#26364D;
    --muted:#9BAAC0;
}
.stApp {
    background:linear-gradient(145deg,#0B1220 0%,#101B2D 60%,#0B1220 100%);
    color:#F3F6FA;
}
[data-testid="stHeader"] {
    background:rgba(11,18,32,.9);
}
.block-container {
    max-width:1380px;
    padding-top:1.1rem;
    padding-bottom:2rem;
}
h1,h2,h3 {
    color:var(--goldlight)!important;
}
[data-testid="stMetric"] {
    background:#131E30;
    border:1px solid #26364D;
    border-radius:12px;
    padding:13px 15px;
}
[data-testid="stMetricLabel"] {
    color:#AAB8CB!important;
}
[data-testid="stMetricValue"] {
    color:#F2D58C!important;
}
.hero {
    padding:22px 24px;
    border:1px solid rgba(217,174,82,.55);
    border-radius:16px;
    background:linear-gradient(110deg,#17263B,#202C3D 65%,#342B1C);
    margin-bottom:12px;
}
.eyebrow {
    color:#D9AE52;
    font-size:11px;
    font-weight:800;
    letter-spacing:2.5px;
}
.hero-title {
    color:#F2D58C;
    font-size:30px;
    font-weight:900;
    letter-spacing:1px;
    margin-top:3px;
}
.hero-sub {
    color:#B6C2D2;
    font-size:12px;
    margin-top:4px;
}
.section-title {
    color:#D9AE52;
    font-size:12px;
    font-weight:800;
    letter-spacing:1.6px;
    margin:8px 0 12px;
}
.signal {
    border-radius:14px;
    padding:18px 20px;
    border:1px solid #A88945;
    background:#292719;
}
.signal.buy {
    border-color:#239B75;
    background:#102C29;
}
.signal.sell {
    border-color:#C65C68;
    background:#301C27;
}
.signal.wait {
    border-color:#A88945;
    background:#292719;
}
.signal-label {
    color:#AEBBCD;
    font-size:11px;
    letter-spacing:1.5px;
    font-weight:700;
}
.signal-value {
    color:#F2D58C;
    font-size:29px;
    font-weight:900;
    margin:3px 0;
}
.signal.buy .signal-value {
    color:#77D9B4;
}
.signal.sell .signal-value {
    color:#FF9CA6;
}
.signal-note {
    color:#C2CCDA;
    font-size:12px;
}
div.stButton>button,
div.stDownloadButton>button {
    border-radius:9px;
    border:1px solid #B58C3E;
    background:#D9AE52;
    color:#111827;
    font-weight:800;
}
div.stButton>button:hover,
div.stDownloadButton>button:hover {
    background:#F2D58C;
    color:#111827;
    border-color:#F2D58C;
}
hr {
    border-color:#26364D;
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
    <div class="eyebrow">MARKET ANALYSIS DASHBOARD</div>
    <div class="hero-title">GOLD AI SYSTEM</div>
    <div class="hero-sub">
        GOLD FUTURES MONITOR · 15 MINUTE + 1 HOUR
    </div>
</div>
""", unsafe_allow_html=True)

head_left, head_right = st.columns([3, 1])

with head_left:
    st.caption("Auto-refresh: 60 seconds · Completed candles only")

with head_right:
    if st.button("↻ Refresh now", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# =========================================================
# SUPABASE CONNECTION + DIAGNOSTICS
# =========================================================

@st.cache_resource
def get_supabase_client():
    try:
        url = st.secrets["SUPABASE_URL"]
        key = st.secrets["SUPABASE_SERVICE_ROLE_KEY"]

        if not url or not key:
            raise ValueError("Supabase URL or Secret Key is empty.")

        if not url.startswith("https://"):
            raise ValueError("SUPABASE_URL must start with https://")

        client = create_client(
            url,
            key,
            options=ClientOptions(
                postgrest_client_timeout=15,
                storage_client_timeout=15
            )
        )

        return client, None

    except Exception as exc:
        return None, f"{type(exc).__name__}: {str(exc)}"


supabase, connection_error = get_supabase_client()


def check_database_connection():
    if supabase is None:
        return False, connection_error

    try:
        # Small read query tests actual database/API access.
        supabase.table("signal_history").select("id").limit(1).execute()
        return True, None

    except Exception as exc:
        return False, f"{type(exc).__name__}: {str(exc)}"


db_connected, db_connection_error = check_database_connection()


def save_signal_to_database(record):

    if not db_connected:
        return False, db_connection_error or "Database is not connected."

    payload = {
        "symbol": TICKER,
        "candle_time": record["candle_time"],
        "signal": record["signal"],
        "setup_signal": record["setup_signal"],
        "execution_status": record["execution_status"],
        "reference_price": record["reference_price"],
        "entry_price": record["entry_price"],
        "stop_loss": record["stop_loss"],
        "take_profit": record["take_profit"],
        "trend_15m": record["trend_15m"],
        "trend_1h": record["trend_1h"],
        "structure_15m": record["structure_15m"],
        "structure_1h": record["structure_1h"],
        "liquidity": record["liquidity"],
        "fvg": record["fvg"],
        "confidence_score": record["confidence_score"],
        "data_age_minutes": record["data_age_minutes"],
        "reason": record["reason"],
    }

    try:
        supabase.table("signal_history").insert(payload).execute()
        return True, "Saved"

    except Exception as exc:
        message = str(exc).lower()

        if (
            "duplicate" in message
            or "23505" in message
            or "unique" in message
        ):
            return True, "Already recorded"

        return False, f"{type(exc).__name__}: {str(exc)}"


def load_signal_history(limit=HISTORY_LIMIT):

    if not db_connected:
        return [], db_connection_error or "Database is not connected."

    try:
        result = (
            supabase.table("signal_history")
            .select("*")
            .eq("symbol", TICKER)
            .order("candle_time", desc=True)
            .limit(limit)
            .execute()
        )

        return result.data or [], None

    except Exception as exc:
        return [], f"{type(exc).__name__}: {str(exc)}"


# =========================================================
# MARKET SESSION
# =========================================================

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


# =========================================================
# MARKET DATA
# =========================================================

@st.cache_data(ttl=60)
def get_market_data(interval, period):

    df = yf.download(
        TICKER,
        period=period,
        interval=interval,
        progress=False,
        auto_adjust=False,
        threads=False
    )

    if df is None or df.empty:
        raise ValueError(f"No {interval} market data received.")

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    required = ["Open", "High", "Low", "Close", "Volume"]

    missing = [x for x in required if x not in df.columns]

    if missing:
        raise ValueError("Missing market columns: " + ", ".join(missing))

    return df[required].dropna().sort_index()


# =========================================================
# INDICATORS
# =========================================================

def analyze_market(df):

    out = df.copy()

    out["EMA20"] = ta.trend.ema_indicator(out["Close"], 20)
    out["EMA50"] = ta.trend.ema_indicator(out["Close"], 50)
    out["EMA200"] = ta.trend.ema_indicator(out["Close"], 200)

    out["RSI"] = ta.momentum.rsi(out["Close"], 14)

    out["MACD"] = ta.trend.macd(out["Close"])
    out["MACD_SIGNAL"] = ta.trend.macd_signal(out["Close"])

    out["ATR"] = ta.volatility.average_true_range(
        out["High"],
        out["Low"],
        out["Close"],
        14
    )

    return out.dropna()


# =========================================================
# MARKET ANALYSIS
# =========================================================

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

    prior_high = previous["High"].max()
    prior_low = previous["Low"].min()

    if c["High"] > prior_high and c["Close"] < prior_high:
        return "BUY-SIDE LIQUIDITY SWEPT"

    if c["Low"] < prior_low and c["Close"] > prior_low:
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


# =========================================================
# SIGNAL ENGINE
# =========================================================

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
        f"No complete trend and structure alignment. "
        f"15M: {trend15}; 1H: {trend1h}; structure: {structure15}."
    )


def calculate_setup_score(
    signal,
    df15,
    trend15,
    trend1h,
    structure15,
    liquidity,
    fvg
):

    # Heuristic confluence score, not win probability.
    if signal not in ("BUY", "SELL"):
        return 0

    c = df15.iloc[-2]

    score = 60

    score += 10 if trend15 == trend1h else 0

    score += (
        10
        if structure15 == ("BULLISH" if signal == "BUY" else "BEARISH")
        else 0
    )

    if signal == "BUY":

        score += 5 if c["RSI"] >= 55 else 0
        score += 5 if liquidity == "SELL-SIDE LIQUIDITY SWEPT" else 0
        score += 5 if fvg == "BULLISH FVG" else 0

    else:

        score += 5 if c["RSI"] <= 45 else 0
        score += 5 if liquidity == "BUY-SIDE LIQUIDITY SWEPT" else 0
        score += 5 if fvg == "BEARISH FVG" else 0

    return int(min(score, 100))


def fmt_price(value):
    return f"{value:,.2f}"


# =========================================================
# MAIN DASHBOARD
# =========================================================

try:

    raw15 = get_market_data("15m", "5d")
    raw1h = get_market_data("1h", "3mo")

    if len(raw15) < 220 or len(raw1h) < 220:
        st.error("Insufficient market data to calculate indicators safely.")
        st.stop()

    df15 = analyze_market(raw15)
    df1h = analyze_market(raw1h)

    if len(df15) < 22 or len(df1h) < 22:
        st.error("Insufficient indicator history.")
        st.stop()

    # Completed 15M candle
    candle_time = pd.Timestamp(df15.index[-2])

    if candle_time.tzinfo is None:
        candle_time = candle_time.tz_localize("UTC")
    else:
        candle_time = candle_time.tz_convert("UTC")

    now_utc = pd.Timestamp.now(tz="UTC")

    age_minutes = max(
        0,
        (now_utc - candle_time).total_seconds() / 60
    )

    data_is_fresh = age_minutes <= MAX_CANDLE_AGE_MINUTES

    market_status = get_market_session_status(age_minutes)

    # Market analysis
    trend15 = detect_trend(df15)
    trend1h = detect_trend(df1h)

    structure15 = detect_structure(df15)
    structure1h = detect_structure(df1h)

    liquidity = detect_liquidity(df15)
    fvg = detect_fvg(df15)

    setup_signal = generate_signal(
        df15,
        trend15,
        trend1h,
        structure15
    )

    candle = df15.iloc[-2]

    entry = float(candle["Close"])
    atr = float(candle["ATR"])

    # Stop loss and take profit
    if setup_signal == "BUY":

        sl = entry - 1.5 * atr
        tp = entry + 3.0 * atr

    elif setup_signal == "SELL":

        sl = entry + 1.5 * atr
        tp = entry - 3.0 * atr

    else:

        sl = None
        tp = None

    # Risk calculation
    max_risk_usd = ACCOUNT_BALANCE * RISK_PERCENT / 100

    minimum_lot_risk = (
        abs(entry - sl) * CONTRACT_SIZE * MIN_LOT
        if sl is not None
        else None
    )

    # Execution checks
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

    setup_score = calculate_setup_score(
        setup_signal,
        df15,
        trend15,
        trend1h,
        structure15,
        liquidity,
        fvg
    )

    # =====================================================
    # DATABASE RECORD
    # =====================================================

    record = {
        "candle_time": candle_time.isoformat(),
        "signal": displayed_signal,
        "setup_signal": setup_signal,
        "execution_status": execution_status,
        "reference_price": round(entry, 2),
        "entry_price": round(entry, 2) if setup_signal in ("BUY", "SELL") else None,
        "stop_loss": round(sl, 2) if sl is not None else None,
        "take_profit": round(tp, 2) if tp is not None else None,
        "trend_15m": trend15,
        "trend_1h": trend1h,
        "structure_15m": structure15,
        "structure_1h": structure1h,
        "liquidity": liquidity,
        "fvg": fvg,
        "confidence_score": setup_score,
        "data_age_minutes": round(age_minutes, 2),
        "reason": signal_reason(
            setup_signal,
            trend15,
            trend1h,
            structure15
        ),
    }

    # One database attempt per candle per app session.
    if "last_db_candle_attempt" not in st.session_state:
        st.session_state.last_db_candle_attempt = None

    db_message = "Database is not connected."

    if db_connected:

        current_candle = candle_time.isoformat()

        if st.session_state.last_db_candle_attempt != current_candle:

            db_saved, db_message = save_signal_to_database(record)

            if db_saved:
                st.session_state.last_db_candle_attempt = current_candle

        else:
            db_message = "Already checked this candle in this session."

    # =====================================================
    # MARKET STATUS STRIP
    # =====================================================

    st.markdown(
        '<div class="section-title">MARKET STATUS</div>',
        unsafe_allow_html=True
    )

    a, b, c, d = st.columns(4)

    a.metric("Market session", market_status)
    b.metric("15M data age", f"{age_minutes:.1f} min")
    c.metric("Data quality", "FRESH" if data_is_fresh else "STALE")
    d.metric("Database", "CONNECTED" if db_connected else "NOT CONNECTED")

    # Database diagnostic messages
    if not db_connected:

        st.error("SUPABASE DATABASE CONNECTION FAILED")

        st.code(
            str(db_connection_error),
            language="text"
        )

        st.caption(
            "Check Streamlit Secrets, Supabase URL, Secret Key, "
            "table name and database permissions. Never share your secret key."
        )

    elif db_message not in (
        "Saved",
        "Already recorded",
        "Already checked this candle in this session."
    ):

        st.error(f"Database save issue: {db_message}")

    else:

        st.success(f"Database history: {db_message}")

    # Market warnings
    if market_status == "MARKET OPEN (ESTIMATED)" and data_is_fresh:

        st.caption(
            "Freshness check passed. Session status is estimated, "
            "not exchange-verified."
        )

    elif market_status == "MARKET CLOSED (ESTIMATED)":

        st.warning("Market is estimated closed. Trading signals are blocked.")

    else:

        st.error("Market data is stale or delayed. Trading signals are blocked.")

    st.caption(
        f"Source: Yahoo Finance {TICKER} Gold Futures · "
        f"Last completed 15M candle: "
        f"{candle_time.strftime('%Y-%m-%d %H:%M UTC')} · "
        "Not broker XAUUSD data."
    )

    st.divider()

    # =====================================================
    # MARKET OVERVIEW
    # =====================================================

    st.markdown(
        '<div class="section-title">MARKET OVERVIEW</div>',
        unsafe_allow_html=True
    )

    p1, p2, p3, p4 = st.columns(4)

    p1.metric("Gold reference price", fmt_price(entry))
    p2.metric("15M trend", trend15)
    p3.metric("1H trend", trend1h)
    p4.metric("15M RSI", f"{float(candle['RSI']):.1f}")

    overview_tab, structure_tab, history_tab = st.tabs(
        ["Overview", "Structure & Risk", "Signal History"]
    )

    # =====================================================
    # OVERVIEW TAB
    # =====================================================

    with overview_tab:

        left, right = st.columns([1.05, 1.95])

        with left:

            signal_class = (
                "buy" if displayed_signal == "BUY"
                else "sell" if displayed_signal == "SELL"
                else "wait"
            )

            note = (
                "Bullish setup detected. Review risk status before any independent decision."
                if displayed_signal == "BUY"
                else
                "Bearish setup detected. Review risk status before any independent decision."
                if displayed_signal == "SELL"
                else
                "No actionable setup, or market/data checks are blocking signals."
            )

            st.markdown(
                f"""
                <div class="signal {signal_class}">
                    <div class="signal-label">CURRENT SYSTEM SIGNAL</div>
                    <div class="signal-value">{displayed_signal}</div>
                    <div class="signal-note">{note}</div>
                </div>
                """,
                unsafe_allow_html=True
            )

            st.write("")

            st.metric("Execution / risk status", execution_status)

            st.metric(
                "Setup confluence score",
                f"{setup_score}/100" if setup_signal != "WAIT" else "N/A"
            )

            st.caption(
                "Heuristic score only; it is not a probability of winning."
            )

            st.caption(
                signal_reason(
                    setup_signal,
                    trend15,
                    trend1h,
                    structure15
                )
            )

        with right:

            chart = df15[
                ["Close", "EMA20", "EMA50", "EMA200"]
            ].tail(100).copy()

            chart.columns = [
                "Gold price",
                "EMA 20",
                "EMA 50",
                "EMA 200"
            ]

            st.markdown(
                '<div class="section-title">15M PRICE CHART</div>',
                unsafe_allow_html=True
            )

            st.line_chart(
                chart,
                height=330,
                use_container_width=True
            )

            st.caption("Last 100 available 15M candles · EMA overlays")

    # =====================================================
    # STRUCTURE & RISK TAB
    # =====================================================

    with structure_tab:

        st.markdown(
            '<div class="section-title">MARKET STRUCTURE</div>',
            unsafe_allow_html=True
        )

        s1, s2, s3, s4 = st.columns(4)

        s1.metric("15M structure", structure15)
        s2.metric("1H structure", structure1h)
        s3.metric("Liquidity", liquidity)
        s4.metric("Fair value gap", fvg)

        st.divider()

        st.markdown(
            '<div class="section-title">TRADE PLAN & RISK CONTROL</div>',
            unsafe_allow_html=True
        )

        if (
            setup_signal in ("BUY", "SELL")
            and data_is_fresh
            and market_status == "MARKET OPEN (ESTIMATED)"
        ):

            t1, t2, t3 = st.columns(3)

            t1.metric("Reference entry", fmt_price(entry))
            t2.metric("Stop loss", fmt_price(sl))
            t3.metric("Take profit", fmt_price(tp))

            r1, r2, r3 = st.columns(3)

            r1.metric("Account balance", f"${ACCOUNT_BALANCE:.2f}")
            r2.metric("Maximum risk (1%)", f"${max_risk_usd:.2f}")
            r3.metric("Estimated min-lot risk", f"${minimum_lot_risk:.2f}")

            if execution_status == "NO TRADE — RISK LIMIT":

                st.error(
                    "NO TRADE: Estimated minimum-lot risk exceeds "
                    "the configured risk budget."
                )

            else:

                st.warning(
                    "Contract size and minimum lot are assumptions. "
                    "Verify exact broker XAUUSD specifications. "
                    "No orders are placed."
                )

        else:

            st.info(
                "No trade plan available. Wait for fresh data "
                "and a complete setup."
            )

    # =====================================================
    # SIGNAL HISTORY TAB
    # =====================================================

    with history_tab:

        st.markdown(
            '<div class="section-title">PERMANENT SIGNAL HISTORY</div>',
            unsafe_allow_html=True
        )

        history, history_error = load_signal_history()

        if history_error:

            st.error(f"Could not load database history: {history_error}")

        elif history:

            hist_df = pd.DataFrame(history)

            labels = {
                "candle_time": "Candle Time UTC",
                "recorded_at": "Recorded At",
                "signal": "Signal",
                "setup_signal": "Setup",
                "execution_status": "Execution Status",
                "reference_price": "Reference Price",
                "entry_price": "Entry",
                "stop_loss": "Stop Loss",
                "take_profit": "Take Profit",
                "trend_15m": "15M Trend",
                "trend_1h": "1H Trend",
                "structure_15m": "15M Structure",
                "structure_1h": "1H Structure",
                "liquidity": "Liquidity",
                "fvg": "FVG",
                "confidence_score": "Setup Score",
                "data_age_minutes": "Data Age (min)",
                "reason": "Reason",
            }

            hist_df = hist_df.rename(columns=labels)

            wanted = [
                name
                for name in labels.values()
                if name in hist_df.columns
            ]

            hist_df = hist_df[wanted]

            st.caption(
                f"Showing {len(hist_df)} latest database records."
            )

            st.dataframe(
                hist_df,
                use_container_width=True,
                hide_index=True
            )

            st.download_button(
                "Download history CSV",
                hist_df.to_csv(index=False).encode("utf-8"),
                "gold_ai_signal_history.csv",
                "text/csv"
            )

        else:

            st.info(
                "No database records yet. A record is saved once "
                "for each completed 15M candle."
            )

    # =====================================================
    # FOOTER
    # =====================================================

    st.divider()

    st.markdown("""
    <div style="
        text-align:center;
        color:#9BAAC0;
        font-size:11px;
        line-height:1.8;
    ">
        <b style="color:#D9AE52;">GOLD AI SYSTEM</b><br>
        Experimental market analysis · 15M + 1H<br>
        Yahoo Finance GC=F is Gold Futures, not broker XAUUSD.
        Signals are not guaranteed.<br>
        Setup score is heuristic confluence, not a win probability.
        No automatic trading is performed.<br>
        Market session status is estimated, not official exchange confirmation.
    </div>
    """, unsafe_allow_html=True)


except Exception as exc:

    st.error("MARKET DATA / DASHBOARD ERROR")
    st.exception(exc)
