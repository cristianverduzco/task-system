import os
import redis

_redis = None

def get_redis_client() -> redis.Redis:
    global _redis
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    if _redis is None:
        _redis = redis.Redis.from_url(redis_url, decode_responses=True)
    return _redis

def get_queue_name() -> str:
    return os.getenv("QUEUE_NAME", "task_queue")
