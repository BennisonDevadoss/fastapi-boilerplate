import redis.asyncio as redis

from .settings import SETTINGS

redis_client = redis.from_url(str(SETTINGS.REDIS_BASE_URL), decode_responses=True)
