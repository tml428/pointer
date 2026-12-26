import redis
from app.config import settings

def get_redis_client() -> redis.Redis:
    return redis.Redis(
        host=settings.REDIS_HOST,
        port=settings.REDIS_PORT,
        password=settings.REDIS_PASSWORD,
        decode_responses=True,
    )

def claim_deal_alert(client: redis.Redis, user_id: int, origin: str, destination: str, ttl_days: int = 7) -> bool:
    """
    Atomically checks if a user has been alerted for this route recently.
    Returns True if this worker successfully claimed the right to send the alert.
    Returns False if an alert was already sent within the TTL window.
    """
    key = f"alert_sent:user:{user_id}:{origin}-{destination}"
    ttl_seconds = ttl_days * 24 * 60 * 60
    # nx=True ensures the key is only set if it does NOT already exist
    was_set = client.set(name=key, value="1", ex=ttl_seconds, nx=True)
    return bool(was_set)