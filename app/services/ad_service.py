from datetime import datetime, timezone
from bson import ObjectId
from app.db.mongo import ads_collection
from app.services.llm_service import generate_tags_with_llm
from app.core.exceptions import build_exception
from app.core.logger import logger

MODULE = "app.services.ad_service"


def utc_now_iso():
    return datetime.now(timezone.utc).isoformat()


def to_str_id(value):
    return str(value)


def find_ad_by_id(ad_id):
    try:
        if ObjectId.is_valid(str(ad_id)):
            ad = ads_collection.find_one({"_id": ObjectId(str(ad_id))})
            if ad:
                return ad
        return ads_collection.find_one({"_id": ad_id})
    except Exception as exc:
        raise build_exception(exc, MODULE, "find_ad_by_id", "Failed to find ad", "AD_FIND_ERROR")


def enrich_ad_document(ad: dict) -> dict:
    try:
        llm_output = generate_tags_with_llm(ad_title=ad.get("title", ""), ad_description=ad.get("description", ""))
        update_data = {
            "ai_category": llm_output["category"],
            "ai_tags": llm_output["tags"],
            "ai_enriched": True,
            "ai_enriched_at": utc_now_iso(),
            "ai_model_provider": "ollama",
        }
        ads_collection.update_one({"_id": ad["_id"]}, {"$set": update_data})
        logger.info(f"Ad enriched: {ad['_id']}")
        return ads_collection.find_one({"_id": ad["_id"]})
    except Exception as exc:
        raise build_exception(exc, MODULE, "enrich_ad_document", "Failed to enrich ad", "AD_ENRICH_ERROR")


def enrich_pending_ads(limit: int = 10) -> int:
    try:
        cursor = ads_collection.find({
            "$or": [
                {"ai_enriched": {"$ne": True}},
                {"ai_tags": {"$exists": False}},
                {"ai_category": {"$exists": False}},
            ],
            "status": {"$ne": "deleted"},
        }).limit(limit)
        count = 0
        for ad in cursor:
            enrich_ad_document(ad)
            count += 1
        logger.info(f"Enriched {count} ads")
        return count
    except Exception as exc:
        raise build_exception(exc, MODULE, "enrich_pending_ads", "Failed to enrich pending ads", "AD_ENRICH_PENDING_ERROR")
