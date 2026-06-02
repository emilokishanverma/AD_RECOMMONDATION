import uuid
from typing import Optional, List, Dict, Any
from qdrant_client.models import PointStruct, PointIdsList, Filter, FieldCondition, MatchValue, Range, MatchAny
from app.core.config import settings
from app.db.qdrant import qdrant_client
from app.db.mongo import ads_collection
from app.services.embedding_service import embed_text, build_ad_embedding_text
from app.services.ad_service import enrich_ad_document
from app.core.exceptions import build_exception
from app.core.logger import logger

MODULE = "app.services.qdrant_service"


def qdrant_point_id(ad_id):
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, str(ad_id)))


def build_qdrant_payload(ad: dict) -> dict:
    return {
        "ad_id": str(ad["_id"]),
        "title": ad.get("title", ""),
        "category": ad.get("ai_category", "general"),
        "tags": ad.get("ai_tags", []),
        "status": ad.get("status", "active"),
        "budget_remaining": float(ad.get("budget_remaining", 0)),
        "gender": ad.get("gender", ["all"]),
        "age_min": int(ad.get("age_min", 0)),
        "age_max": int(ad.get("age_max", 100)),
    }


def upsert_ad_to_qdrant(ad: dict) -> bool:
    try:
        if not ad.get("ai_enriched"):
            ad = enrich_ad_document(ad)
        vector = embed_text(build_ad_embedding_text(ad))
        qdrant_client.upsert(
            collection_name=settings.QDRANT_COLLECTION,
            points=[PointStruct(id=qdrant_point_id(ad["_id"]), vector=vector, payload=build_qdrant_payload(ad))],
        )
        ads_collection.update_one({"_id": ad["_id"]}, {"$set": {"vector_synced": True}})
        logger.info(f"Ad upserted to Qdrant: {ad['_id']}")
        return True
    except Exception as exc:
        raise build_exception(exc, MODULE, "upsert_ad_to_qdrant", "Failed to upsert ad to Qdrant", "QDRANT_UPSERT_ERROR")


def update_ad_payload_in_qdrant(ad: dict) -> bool:
    try:
        qdrant_client.set_payload(collection_name=settings.QDRANT_COLLECTION, points=[qdrant_point_id(ad["_id"])], payload=build_qdrant_payload(ad))
        logger.info(f"Qdrant payload updated: {ad['_id']}")
        return True
    except Exception as exc:
        raise build_exception(exc, MODULE, "update_ad_payload_in_qdrant", "Failed to update Qdrant payload", "QDRANT_PAYLOAD_UPDATE_ERROR")


def deactivate_ad_in_qdrant(ad_id) -> bool:
    try:
        qdrant_client.set_payload(collection_name=settings.QDRANT_COLLECTION, points=[qdrant_point_id(ad_id)], payload={"status": "inactive", "budget_remaining": 0})
        logger.info(f"Ad deactivated in Qdrant: {ad_id}")
        return True
    except Exception as exc:
        raise build_exception(exc, MODULE, "deactivate_ad_in_qdrant", "Failed to deactivate ad in Qdrant", "QDRANT_DEACTIVATE_ERROR")


def delete_ad_from_qdrant(ad_id) -> bool:
    try:
        qdrant_client.delete(collection_name=settings.QDRANT_COLLECTION, points_selector=PointIdsList(points=[qdrant_point_id(ad_id)]))
        logger.info(f"Ad deleted from Qdrant: {ad_id}")
        return True
    except Exception as exc:
        raise build_exception(exc, MODULE, "delete_ad_from_qdrant", "Failed to delete ad from Qdrant", "QDRANT_DELETE_ERROR")


def sync_active_ads_to_qdrant(limit: int = 100) -> int:
    try:
        count = 0
        for ad in ads_collection.find({"status": "active", "budget_remaining": {"$gt": 0}}).limit(limit):
            upsert_ad_to_qdrant(ad)
            count += 1
        logger.info(f"Synced {count} active ads to Qdrant")
        return count
    except Exception as exc:
        raise build_exception(exc, MODULE, "sync_active_ads_to_qdrant", "Failed to sync active ads", "QDRANT_SYNC_ACTIVE_ERROR")


def build_hard_filter(user_age: int, user_gender: str, exclude_ad_ids: Optional[List[str]] = None) -> Filter:
    must_conditions = [
        FieldCondition(key="status", match=MatchValue(value="active")),
        FieldCondition(key="budget_remaining", range=Range(gt=0)),
        FieldCondition(key="age_min", range=Range(lte=user_age)),
        FieldCondition(key="age_max", range=Range(gte=user_age)),
        FieldCondition(key="gender", match=MatchAny(any=["all", user_gender])),
    ]
    must_not_conditions = []
    if exclude_ad_ids:
        for ad_id in exclude_ad_ids:
            must_not_conditions.append(FieldCondition(key="ad_id", match=MatchValue(value=str(ad_id))))
    return Filter(must=must_conditions, must_not=must_not_conditions or None)


def qdrant_search_ads(query_text: str, user_age: int, user_gender: str, limit: int = 20, source: str = "interest", exclude_ad_ids: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    try:
        if not query_text.strip():
            return []
        query_vector = embed_text(query_text)
        results = qdrant_client.search(
            collection_name=settings.QDRANT_COLLECTION,
            query_vector=query_vector,
            query_filter=build_hard_filter(user_age, user_gender, exclude_ad_ids),
            limit=limit,
            with_payload=True,
        )
        ads = []
        for point in results:
            payload = point.payload or {}
            ads.append({
                "ad_id": payload.get("ad_id"),
                "title": payload.get("title"),
                "category": payload.get("category"),
                "tags": payload.get("tags", []),
                "status": payload.get("status"),
                "budget_remaining": payload.get("budget_remaining", 0),
                "score": float(point.score),
                "source": source,
            })
        return ads
    except Exception as exc:
        raise build_exception(exc, MODULE, "qdrant_search_ads", "Failed to search Qdrant ads", "QDRANT_SEARCH_ERROR")
