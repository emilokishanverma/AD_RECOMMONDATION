from pymongo import MongoClient, ASCENDING
from app.core.config import settings
from app.core.exceptions import build_exception
from app.core.logger import logger

MODULE = "app.db.mongo"

try:
    mongo_client = MongoClient(settings.MONGO_URI)
    db = mongo_client[settings.MONGO_DB]
    ads_collection = db[settings.ADS_COLLECTION]
    users_collection = db[settings.USERS_COLLECTION]
except Exception as exc:
    raise build_exception(exc, MODULE, "module_init", "Failed to initialize MongoDB", "MONGO_INIT_ERROR")


def ping_mongo() -> bool:
    try:
        mongo_client.admin.command("ping")
        logger.info("MongoDB connected")
        return True
    except Exception as exc:
        raise build_exception(exc, MODULE, "ping_mongo", "MongoDB ping failed", "MONGO_PING_ERROR")


def ensure_mongo_indexes():
    try:
        ads_collection.create_index([("status", ASCENDING)])
        ads_collection.create_index([("budget_remaining", ASCENDING)])
        ads_collection.create_index([("ai_enriched", ASCENDING)])
        ads_collection.create_index([("ai_category", ASCENDING)])
        ads_collection.create_index([("ai_tags", ASCENDING)])
        users_collection.create_index([("user_id", ASCENDING)], unique=True)
        logger.info("MongoDB indexes ensured")
    except Exception as exc:
        raise build_exception(exc, MODULE, "ensure_mongo_indexes", "Failed to create Mongo indexes", "MONGO_INDEX_ERROR")
