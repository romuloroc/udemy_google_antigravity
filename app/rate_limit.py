import redis
import time
from app.config import settings

# Initialize Redis client
# Try/except block to allow running app without redis (mocking) if needed, 
# but requirements say use REDIS_URL.
try:
    r = redis.from_url(settings.REDIS_URL, decode_responses=True)
    r.ping() # Force connection to verify availability
except Exception as e:
    print(f"Warning: Redis connection failed (Rate Limiting Disabled): {e}")
    r = None

MAX_ATTEMPTS = 5
BLOCK_TIME = 900  # 15 minutes in seconds

def check_rate_limit(key: str) -> dict:
    """
    Checks if a key (IP or email) is rate limited.
    Returns:
       allowed (bool)
       attempts_left (int)
       retry_after (int) - seconds remaining if blocked
    """
    if not r:
        return {"allowed": True, "attempts_left": MAX_ATTEMPTS, "retry_after": 0}

    current_time = int(time.time())
    
    # Keys for tracking
    attempts_key = f"login_attempts:{key}"
    block_key = f"login_blocked:{key}"

    # Check if blocked
    blocked_until = r.get(block_key)
    if blocked_until:
        ttl = int(blocked_until) - current_time
        if ttl > 0:
            return {"allowed": False, "attempts_left": 0, "retry_after": ttl}
        else:
            # Block expired
            r.delete(block_key)
            r.delete(attempts_key)

    return {"allowed": True, "attempts_left": -1, "retry_after": 0}

def record_login_attempt(key: str, success: bool) -> dict:
    """
    Records a login attempt.
    If success=True, clears attempts.
    If success=False, increments counter and might block.
    """
    if not r:
        return {"blocked": False}

    attempts_key = f"login_attempts:{key}"
    block_key = f"login_blocked:{key}"

    if success:
        r.delete(attempts_key)
        r.delete(block_key)
        return {"blocked": False}

    # Increment failure count
    attempts = r.incr(attempts_key)
    if attempts == 1:
        # Set expiry for the counter window (e.g., failed 5 times WITHIN 15 mins)
        r.expire(attempts_key, BLOCK_TIME)

    if attempts >= MAX_ATTEMPTS:
        # Block user
        expire_at = int(time.time()) + BLOCK_TIME
        r.set(block_key, expire_at)
        r.expire(block_key, BLOCK_TIME)
        return {"blocked": True, "retry_after": BLOCK_TIME}

    return {"blocked": False, "attempts": attempts, "remaining": MAX_ATTEMPTS - attempts}
