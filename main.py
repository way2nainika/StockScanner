import os
from datetime import datetime, timezone
from typing import List
import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

API_KEY = os.getenv("TWELVE_DATA_API_KEY")
BASE_URL = "https://api.twelvedata.com"
DEFAULT_SYMBOLS = ["NVDA", "AMD", "MU", "PLTR", "MRVL"]

app = FastAPI(title="StockScanner API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict this to your app/backend domain before deployment.
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"status": "ok", "time": datetime.now(timezone.utc).isoformat()}

async def get_quote(client: httpx.AsyncClient, symbol: str):
    if not API_KEY:
        raise HTTPException(status_code=503, detail="Set TWELVE_DATA_API_KEY on the backend.")
    response = await client.get(
        f"{BASE_URL}/quote",
        params={"symbol": symbol, "apikey": API_KEY},
        timeout=20,
    )
    response.raise_for_status()
    data = response.json()
    if "code" in data or "status" in data and data.get("status") == "error":
        raise HTTPException(status_code=502, detail=data.get("message", "Market-data provider error"))
    def num(key):
        try:
            return float(data[key])
        except (KeyError, TypeError, ValueError):
            return None
    return {
        "symbol": symbol,
        "name": data.get("name", symbol),
        "exchange": data.get("exchange"),
        "currency": data.get("currency", "USD"),
        "price": num("close") or num("price"),
        "change": num("change"),
        "percent_change": num("percent_change"),
        "open": num("open"),
        "high": num("high"),
        "low": num("low"),
        "previous_close": num("previous_close"),
        "volume": num("volume"),
        "timestamp": data.get("datetime"),
    }

@app.get("/stocks")
async def stocks(symbols: str = Query(",".join(DEFAULT_SYMBOLS))):
    requested = [s.strip().upper() for s in symbols.split(",") if s.strip()]
    if not requested or len(requested) > 20:
        raise HTTPException(status_code=400, detail="Provide between 1 and 20 ticker symbols.")
    if any(not s.replace(".", "").replace("-", "").isalnum() for s in requested):
        raise HTTPException(status_code=400, detail="Invalid ticker symbol.")
    async with httpx.AsyncClient() as client:
        results = []
        errors = []
        for symbol in requested:
            try:
                results.append(await get_quote(client, symbol))
            except Exception as exc:
                errors.append({"symbol": symbol, "error": str(exc)})
    return {
        "as_of": datetime.now(timezone.utc).isoformat(),
        "stocks": results,
        "errors": errors,
        "note": "Quotes may be delayed or limited by your market-data subscription."
    }
