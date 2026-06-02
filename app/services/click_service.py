import json
from app.core.config import settings
from app.db.redis_client import redis_client
from app.services.ad_service import find_ad_by_id
from app.core.exceptions import build_exception
from app.core.logger import logger

MODULE = "app.services.click_service"


def clicked_ad_redis_key(user_id: str) -> str:
    return f"user:{user_id}:clicked_ad_context"


def save_clicked_ad_context(user_id: str, ad_id):
    try:
        ad = find_ad_by_id(ad_id)
        if not ad:
            raise ValueError(f"Ad not found: {ad_id}")
        context = {"ad_id": str(ad["_id"]), "category": ad.get("ai_category"), "tags": ad.get("ai_tags", [])}
        redis_client.setex(clicked_ad_redis_key(user_id), settings.CLICK_TTL_SECONDS, json.dumps(context))
        logger.info(f"Clicked ad context saved for user={user_id}, ad={ad_id}")
        return context
    except Exception as exc:
        raise build_exception(exc, MODULE, "save_clicked_ad_context", "Failed to save clicked ad context", "CLICK_SAVE_ERROR")


def get_clicked_ad_context(user_id: str):
    try:
        value = redis_client.get(clicked_ad_redis_key(user_id))
        return json.loads(value) if value else None
    except Exception as exc:
        raise build_exception(exc, MODULE, "get_clicked_ad_context", "Failed to get clicked ad context", "CLICK_GET_ERROR")


def clear_clicked_ad_context(user_id: str):
    try:
        redis_client.delete(clicked_ad_redis_key(user_id))
        return True
    except Exception as exc:
        raise build_exception(exc, MODULE, "clear_clicked_ad_context", "Failed to clear clicked ad context", "CLICK_CLEAR_ERROR")
