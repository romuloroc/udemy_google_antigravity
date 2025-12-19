from app.d1_client import execute_sql

def get_by_email(email: str):
    sql = "SELECT * FROM users WHERE email = ? LIMIT 1"
    result = execute_sql(sql, [email])
    
    # D1 REST API response structure:
    # { "success": true, "result": [ { "results": [ ...rows... ], "meta": ... } ] }
    # Or sometimes single object depending on api version, but typically 'result' is list of query results.
    
    if result.get("success") and result.get("result"):
        # The first item in 'result' list corresponds to the first query
        query_res = result["result"][0]
        rows = query_res.get("results", [])
        if rows:
            return rows[0]
    return None

def create(email: str, password_hash: str, is_admin: int = 0, is_approved: int = 0):
    sql = """
    INSERT INTO users (email, password_hash, is_admin, is_approved)
    VALUES (?, ?, ?, ?)
    """
    execute_sql(sql, [email, password_hash, is_admin, is_approved])
    # Fetch back to return or just return True
    return get_by_email(email)

def get_pending_users():
    sql = "SELECT id, email, created_at, is_approved FROM users WHERE is_approved = 0"
    result = execute_sql(sql)
    if result.get("success") and result.get("result"):
        return result["result"][0].get("results", [])
    return []

def get_all_users():
    sql = "SELECT id, email, created_at, is_approved, is_admin FROM users"
    result = execute_sql(sql)
    if result.get("success") and result.get("result"):
        return result["result"][0].get("results", [])
    return []

def update_approval(user_id: int, is_approved: int):
    sql = "UPDATE users SET is_approved = ? WHERE id = ?"
    execute_sql(sql, [is_approved, user_id])
