from typing import Optional, Set
from app.db.mongo import ads_collection
from app.services.ad_service import find_ad_by_id, enrich_ad_document
from app.services.qdrant_service import upsert_ad_to_qdrant, update_ad_payload_in_qdrant, deactivate_ad_in_qdrant, delete_ad_from_qdrant
from app.core.exceptions import build_exception

MODULE = "app.sync.qdrant_sync"

MEANING_FIELDS = {"title", "description", "ai_tags", "ai_category"}
PAYLOAD_FIELDS = {"status", "budget_remaining", "gender", "age_min", "age_max"}


def sync_single_ad_to_qdrant(ad_id, changed_fields: Optional[Set[str]] = None) -> str:
    try:
        ad = find_ad_by_id(ad_id)
        if not ad:
            delete_ad_from_qdrant(ad_id)
            return "deleted_from_qdrant"
        if ad.get("status") == "deleted" or ad.get("is_deleted") is True:
            delete_ad_from_qdrant(ad_id)
            return "deleted_from_qdrant"
        if ad.get("budget_remaining", 0) <= 0:
            deactivate_ad_in_qdrant(ad_id)
            return "deactivated_budget_out"
        if ad.get("status") != "active":
            deactivate_ad_in_qdrant(ad_id)
            return "deactivated_status"
        changed_fields = changed_fields or set()
        if changed_fields.intersection(MEANING_FIELDS):
            ads_collection.update_one({"_id": ad["_id"]}, {"$set": {"ai_enriched": False}})
            ad["ai_enriched"] = False
            ad = enrich_ad_document(ad)
            upsert_ad_to_qdrant(ad)
            return "meaning_changed_regenerated_and_upserted"
        if changed_fields and changed_fields.issubset(PAYLOAD_FIELDS):
            update_ad_payload_in_qdrant(ad)
            return "payload_updated"
        if not ad.get("ai_enriched"):
            ad = enrich_ad_document(ad)
        upsert_ad_to_qdrant(ad)
        return "upserted_to_qdrant"
    except Exception as exc:
        raise build_exception(exc, MODULE, "sync_single_ad_to_qdrant", "Failed to sync single ad to Qdrant", "SYNC_SINGLE_AD_ERROR")
