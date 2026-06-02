from typing import List, Dict, Any
from app.db.mongo import users_collection
from app.services.click_service import get_clicked_ad_context
from app.services.qdrant_service import qdrant_search_ads
from app.recommendation.retrieval import build_query_from_interests, build_query_from_clicked_context, get_baseline_ads
from app.recommendation.ranking import calculate_ad_mix_counts, rank_ads, apply_category_diversity
from app.core.exceptions import build_exception

MODULE = "app.recommendation.recommender"


def get_user_profile(user_id: str) -> Dict[str, Any]:
    user = users_collection.find_one({"user_id": user_id})
    if not user:
        user = {"user_id": user_id, "latest_interests": []}
        users_collection.insert_one(user)
        user = users_collection.find_one({"user_id": user_id})
    return user


def recommend_ads(user_id: str, user_age: int, user_gender: str, total_ads: int = 10, max_per_category: int = 2) -> List[Dict[str, Any]]:
    try:
        user = get_user_profile(user_id)
        latest_interests = user.get("latest_interests", [])
        clicked_context = get_clicked_ad_context(user_id)
        mix = calculate_ad_mix_counts(total_ads, clicked_context is not None, bool(latest_interests))
        clicked_ads = []
        interest_ads = []
        baseline_ads = []
        used_ids = []
        if mix["click_ads"] > 0 and clicked_context:
            clicked_ads = qdrant_search_ads(
                query_text=build_query_from_clicked_context(clicked_context),
                user_age=user_age,
                user_gender=user_gender,
                limit=mix["click_ads"] * 3,
                source="clicked",
                exclude_ad_ids=[clicked_context["ad_id"]],
            )
            used_ids.extend([ad["ad_id"] for ad in clicked_ads])
        if mix["interest_ads"] > 0 and latest_interests:
            interest_ads = qdrant_search_ads(
                query_text=build_query_from_interests(latest_interests),
                user_age=user_age,
                user_gender=user_gender,
                limit=mix["interest_ads"] * 3,
                source="interest",
                exclude_ad_ids=used_ids,
            )
            used_ids.extend([ad["ad_id"] for ad in interest_ads])
        if mix["baseline_ads"] > 0:
            baseline_ads = get_baseline_ads(user_age, user_gender, mix["baseline_ads"] * 3, used_ids)
        combined_ads = clicked_ads + interest_ads + baseline_ads
        deduped_ads = {}
        for ad in combined_ads:
            ad_id = ad["ad_id"]
            if ad_id not in deduped_ads or ad.get("score", 0) > deduped_ads[ad_id].get("score", 0):
                deduped_ads[ad_id] = ad
        ranked_ads = rank_ads(list(deduped_ads.values()), latest_interests, clicked_context)
        diversified_ads = apply_category_diversity(ranked_ads, max_per_category)
        final_ads = diversified_ads[:total_ads]
        if len(final_ads) < total_ads:
            existing_ids = {ad["ad_id"] for ad in final_ads}
            for ad in ranked_ads:
                if ad["ad_id"] not in existing_ids:
                    final_ads.append(ad)
                    existing_ids.add(ad["ad_id"])
                if len(final_ads) >= total_ads:
                    break
        return final_ads[:total_ads]
    except Exception as exc:
        raise build_exception(exc, MODULE, "recommend_ads", "Failed to recommend ads", "RECOMMEND_ADS_ERROR")
