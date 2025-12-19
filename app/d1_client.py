import requests
from app.config import settings

BASE_URL = f"https://api.cloudflare.com/client/v4/accounts/{settings.CF_ACCOUNT_ID}/d1/database/{settings.CF_D1_DB_ID}/query"

def execute_sql(sql: str, params: list | None = None) -> dict:
    """
    Executes a SQL query against Cloudflare D1 via REST API.
    """
    headers = {
        "Authorization": f"Bearer {settings.CF_D1_TOKEN}",
        "Content-Type": "application/json"
    }
    
    # D1 API expects params as a list of values, but sometimes needs specific formatting.
    # The simple query endpoint payload: {"sql": "...", "params": [...]}
    data = {
        "sql": sql,
        "params": params or []
    }

    try:
        response = requests.post(BASE_URL, json=data, headers=headers, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        print(f"D1 API Error: {e}")
        if getattr(e, 'response', None) is not None:
             print(f"Response Body: {e.response.text}")
        return {"success": False, "errors": [str(e)]}

def init_db():
    """
    Initializes the database tables if they do not exist.
    """
    # Table Users
    # SQLite in D1 is strict, but we use standard types.
    # Storing boolean as INTEGER (0/1).
    sql_users = """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        is_admin INTEGER NOT NULL DEFAULT 0,
        is_approved INTEGER NOT NULL DEFAULT 0,
        created_at TEXT DEFAULT (datetime('now'))
    );
    """
    execute_sql(sql_users)

    # Table Prices
    sql_prices = """
    CREATE TABLE IF NOT EXISTS prices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        symbol TEXT NOT NULL,
        date TEXT NOT NULL,
        close REAL NOT NULL,
        created_at TEXT DEFAULT (datetime('now'))
    );
    """
    execute_sql(sql_prices)
    
    # Create index on prices for faster lookups
    execute_sql("CREATE INDEX IF NOT EXISTS idx_prices_symbol_date ON prices(symbol, date);")
    
    print("Database tables initialized.")
