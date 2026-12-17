import streamlit as st
import yfinance as yf
import pandas as pd
from datetime import datetime

st.set_page_config(
    page_title="StockScanner",
    page_icon="📈",
    layout="wide"
)

st.title("📈 StockScanner")
st.subheader("US Technology Stock Market Scanner")

stocks = {
    "NVDA": "NVIDIA",
    "AMD": "Advanced Micro Devices",
    "MU": "Micron Technology",
    "PLTR": "Palantir",
    "MRVL": "Marvell Technology"
}

st.caption("Market data provided by Yahoo Finance. Data may be delayed.")

if st.button("🔄 Refresh Stock Data"):
    st.cache_data.clear()

@st.cache_data(ttl=60)
def get_stock_data(symbol):
    ticker = yf.Ticker(symbol)
    data = ticker.history(period="1d", interval="5m")

    if data.empty:
        return None

    data = data.dropna()

    if data.empty:
        return None

    current = float(data["Close"].iloc[-1])
    opening = float(data["Open"].iloc[0])
    high = float(data["High"].max())
    low = float(data["Low"].min())
    volume = int(data["Volume"].sum())

    typical_price = (
        data["High"] + data["Low"] + data["Close"]
    ) / 3

    total_volume = data["Volume"].sum()

    vwap = (
        (typical_price * data["Volume"]).sum() / total_volume
        if total_volume > 0 else 0
    )

    change = current - opening
    change_pct = (change / opening * 100) if opening else 0

    signal = (
        "Bullish"
        if current > vwap and change_pct > 0
        else "Bearish"
        if current < vwap and change_pct < 0
        else "Neutral"
    )

    return {
        "Price": current,
        "Open": opening,
        "High": high,
        "Low": low,
        "Change %": change_pct,
        "Volume": volume,
        "VWAP": vwap,
        "Signal": signal
    }

if st.button("📊 Scan All 5 Stocks"):
    st.session_state["scan"] = True

if st.session_state.get("scan", True):

    results = []

    with st.spinner("Scanning technology stocks..."):

        for symbol, company in stocks.items():

            try:
                stock = get_stock_data(symbol)

                if stock:
                    stock["Symbol"] = symbol
                    stock["Company"] = company
                    results.append(stock)

            except Exception as e:
                st.warning(f"Unable to retrieve {symbol}: {e}")

    if results:

        df = pd.DataFrame(results)

        st.success(f"Successfully scanned {len(df)} stocks")

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

        st.subheader("📊 Individual Stock Analysis")

        for item in results:

            with st.expander(
                f"{item['Symbol']} - {item['Company']}"
            ):

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "Current Price",
                    f"${item['Price']:.2f}"
                )

                c2.metric(
                    "Change %",
                    f"{item['Change %']:.2f}%"
                )

                c3.metric(
                    "VWAP",
                    f"${item['VWAP']:.2f}"
                )

                st.write("Opening Price:", f"${item['Open']:.2f}")
                st.write("Day High:", f"${item['High']:.2f}")
                st.write("Day Low:", f"${item['Low']:.2f}")
                st.write("Volume:", f"{item['Volume']:,}")
                st.write("Screening Signal:", item["Signal"])

                if item["Signal"] == "Bullish":
                    st.success("Positive price and VWAP conditions")
                elif item["Signal"] == "Bearish":
                    st.error("Negative price and VWAP conditions")
                else:
                    st.info("Mixed market conditions")

        st.caption(
            "Last scanned: " +
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )

    else:
        st.warning(
            "No stock data available. Please try again during market hours."
        )

st.divider()

st.caption(
    "StockScanner MVP | Educational screening tool. "
    "Signals are indicators, not buy or sell recommendations."
)
