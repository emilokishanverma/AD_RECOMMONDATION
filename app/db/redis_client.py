import redis
from app.core.config import settings
from app.core.exceptions import build_exception
from app.core.logger import logger

MODULE = "app.db.redis_client"

try:
    redis_client = redis.Redis(
        host=settings.REDIS_HOST,
        port=settings.REDIS_PORT,
        db=settings.REDIS_DB,
        decode_responses=True,
    )
except Exception as exc:
    raise build_exception(exc, MODULE, "module_init", "Failed to initialize Redis", "REDIS_INIT_ERROR")


def ping_redis() -> bool:
    try:
        redis_client.ping()
        logger.info("Redis connected")
        return True
    except Exception as exc:
        raise build_exception(exc, MODULE, "ping_redis", "Redis ping failed", "REDIS_PING_ERROR")
