from typing import List, Dict, Any, Optional
from app.db.mongo import ads_collection
from app.services.ad_service import to_str_id
from app.core.exceptions import build_exception

MODULE = "app.recommendation.retrieval"


def build_query_from_interests(latest_interests: List[Dict[str, Any]]) -> str:
    parts = []
    for interest in latest_interests:
        parts.append(str(interest.get("category", "")))
        parts.extend(interest.get("tags", []))
    return " ".join(part for part in parts if part).strip()


def build_query_from_clicked_context(context: Dict[str, Any]) -> str:
    parts = []
    if context.get("category"):
        parts.append(context["category"])
    parts.extend(context.get("tags", []))
    return " ".join(parts).strip()


def get_baseline_ads(user_age: int, user_gender: str, limit: int = 20, exclude_ad_ids: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    try:
        query = {
            "status": "active",
            "budget_remaining": {"$gt": 0},
            "age_min": {"$lte": user_age},
            "age_max": {"$gte": user_age},
            "$or": [
                {"gender": "all"},
                {"gender": user_gender},
                {"gender": {"$in": ["all", user_gender]}},
            ],
        }
        excluded = set(str(ad_id) for ad_id in (exclude_ad_ids or []))
        cursor = ads_collection.find(query).sort("budget_remaining", -1).limit(limit)
        ads = []
        for ad in cursor:
            ad_id = to_str_id(ad["_id"])
            if ad_id in excluded:
                continue
            ads.append({
                "ad_id": ad_id,
                "title": ad.get("title"),
                "category": ad.get("ai_category"),
                "tags": ad.get("ai_tags", []),
                "status": ad.get("status"),
                "budget_remaining": ad.get("budget_remaining", 0),
                "score": 0.0,
                "source": "baseline",
            })
        return ads
    except Exception as exc:
        raise build_exception(exc, MODULE, "get_baseline_ads", "Failed to get baseline ads", "BASELINE_ADS_ERROR")
