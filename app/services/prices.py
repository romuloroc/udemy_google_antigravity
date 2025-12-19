import requests
from datetime import datetime, date
from app.config import settings
from app.repositories import prices as prices_repo

BASE_FMP_URL = "https://financialmodelingprep.com/stable/historical-price-eod/full"

def get_price_history(symbol: str):
    # 1. Check last date in DB
    last_date_str = prices_repo.get_latest_date(symbol)
    today_str = date.today().isoformat()

    needs_update = False
    if not last_date_str:
        needs_update = True
    else:
        # If last date is not today, update. 
        # (Actually FMP updates EOD, so yesterdays close is usually what we get until market closes).
        # Simplification: Only fetch if last_date < today.
        if last_date_str < today_str:
            needs_update = True
    
    if needs_update:
        print(f"Updating data for {symbol}...")
        fetch_and_store(symbol)
    
    # 2. Return data from DB
    return prices_repo.get_by_symbol_recent(symbol, today_str)

def fetch_and_store(symbol: str):
    # Fetch 365 days
    try:
        r = requests.get(
            BASE_FMP_URL,
            params={"symbol": symbol, "timeseries": 365, "apikey": settings.FMP_API_KEY},
            timeout=30
        )
        r.raise_for_status()
        data = r.json()
        print(f"DEBUG: FMP Response for {symbol}: type={type(data)}")
        if isinstance(data, dict):
             print(f"DEBUG: Keys: {data.keys()}")
        
        # FMP returns { "symbol": "AAPL", "historical": [...] } OR sometimes just a list [...]
        print(f"DEBUG: Historical items count: {len(data) if isinstance(data, list) else len(data.get('historical', []))}")
        
        historical = []
        if isinstance(data, dict):
            historical = data.get("historical", [])
        elif isinstance(data, list):
            historical = data
        
        if not historical:
             # Sometimes FMP structure varies slightly or error logic
             # If error or empty, just return
             return
        
        # Prepare for DB
        # Note: If we already have some data, we might duplicate if we just blindly insert 365 days.
        # Strategy: Delete all for symbol and rewrite? Or careful merge?
        # "Atomic" replace for this symbol is easiest for this scope.
        prices_repo.delete_by_symbol(symbol)
        
        items = []
        for point in historical:
            d = point.get("date")
            c = point.get("close")
            if d and c:
                items.append({"symbol": symbol, "date": d, "close": c})
        
        prices_repo.insert_many(items)
        
    except Exception as e:
        print(f"Error fetching FMP data: {e}")
