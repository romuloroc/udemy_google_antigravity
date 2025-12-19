from app.d1_client import execute_sql

def get_by_symbol_recent(symbol: str, date_limit: str):
    """
    Get prices for a symbol. date_limit typically today's date to check if we have it.
    Actually we need the whole series for the dashboard.
    """
    sql = "SELECT * FROM prices WHERE symbol = ? ORDER BY date ASC"
    result = execute_sql(sql, [symbol])
    if result.get("success") and result.get("result"):
        return result["result"][0].get("results", [])
    return []

def get_latest_date(symbol: str):
    sql = "SELECT date FROM prices WHERE symbol = ? ORDER BY date DESC LIMIT 1"
    result = execute_sql(sql, [symbol])
    if result.get("success") and result.get("result"):
        rows = result["result"][0].get("results", [])
        if rows:
            return rows[0]["date"]
    return None

def insert_many(items: list):
    """
    items: list of dicts {symbol, date, close}
    D1 HTTP API doesn't support massive bulk inserts easily in one parameterized query 
    if strictly following standard SQL binding limits, but we can try batching or loop.
    For simplicity/safety with current D1 API limits: loop or small batches.
    """
    # Assuming items is not huge (365 days).
    # We can construct a multi-value insert: INSERT INTO prices (...) VALUES (...), (...)
    # Limit is 100 parameters typically? D1 is SQLite.
    # Safe approach: Insert one by one or blocks of 10.
    
    if not items:
        return

    # Let's try to batch INSERT INTO ... VALUES (...), (...) 
    # Max parameters is a concern. SQLite default is 999. 3 params per row -> 333 rows max.
    
    batch_size = 30 # Reduced to 30 to avoid "too many SQL variables" (limit seems internal strict <100 params sometimes)
    for i in range(0, len(items), batch_size):
        chunk = items[i:i+batch_size]
        values_str = []
        params = []
        for item in chunk:
            values_str.append("(?, ?, ?)")
            params.extend([item["symbol"], item["date"], item["close"]])
        
        sql = f"INSERT INTO prices (symbol, date, close) VALUES {', '.join(values_str)}"
        execute_sql(sql, params)

def delete_by_symbol(symbol: str):
    sql = "DELETE FROM prices WHERE symbol = ?"
    execute_sql(sql, [symbol])
