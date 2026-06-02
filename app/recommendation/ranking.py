from typing import List, Dict, Any, Optional
from collections import Counter
from app.core.exceptions import build_exception

MODULE = "app.recommendation.ranking"


def calculate_ad_mix_counts(total_ads: int, has_clicked_context: bool, has_interests: bool) -> Dict[str, int]:
    if total_ads <= 0:
        return {"click_ads": 0, "interest_ads": 0, "baseline_ads": 0}
    if has_clicked_context and has_interests:
        click_count = round(total_ads * 0.50)
        interest_count = round(total_ads * 0.30)
        baseline_count = total_ads - click_count - interest_count
    elif has_clicked_context and not has_interests:
        click_count = round(total_ads * 0.60)
        interest_count = 0
        baseline_count = total_ads - click_count
    elif not has_clicked_context and has_interests:
        click_count = 0
        interest_count = round(total_ads * 0.70)
        baseline_count = total_ads - interest_count
    else:
        click_count = 0
        interest_count = 0
        baseline_count = total_ads
    return {"click_ads": max(click_count, 0), "interest_ads": max(interest_count, 0), "baseline_ads": max(baseline_count, 0)}


def compute_tag_overlap(user_tags: List[str], ad_tags: List[str]) -> float:
    if not user_tags or not ad_tags:
        return 0.0
    user_set = set(str(tag).strip().lower() for tag in user_tags)
    ad_set = set(str(tag).strip().lower() for tag in ad_tags)
    if not user_set or not ad_set:
        return 0.0
    return len(user_set.intersection(ad_set)) / len(user_set.union(ad_set))


def rank_ads(ads: List[Dict[str, Any]], latest_interests: List[Dict[str, Any]], clicked_context: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    try:
        interest_categories = {item.get("category") for item in latest_interests}
        interest_tags = []
        for item in latest_interests:
            interest_tags.extend(item.get("tags", []))
        clicked_category = clicked_context.get("category") if clicked_context else None
        clicked_tags = clicked_context.get("tags", []) if clicked_context else []
        ranked = []
        for ad in ads:
            final_score = 0.0
            final_score += float(ad.get("score", 0.0)) * 50
            if ad.get("source") == "clicked":
                final_score += 25
            elif ad.get("source") == "interest":
                final_score += 15
            elif ad.get("source") == "baseline":
                final_score += 5
            if ad.get("category") in interest_categories:
                final_score += 10
            if clicked_category and ad.get("category") == clicked_category:
                final_score += 10
            final_score += compute_tag_overlap(interest_tags, ad.get("tags", [])) * 20
            final_score += compute_tag_overlap(clicked_tags, ad.get("tags", [])) * 20
            final_score += min(float(ad.get("budget_remaining", 0)) / 1000, 5)
            ranked.append({**ad, "final_score": round(final_score, 4)})
        return sorted(ranked, key=lambda x: x["final_score"], reverse=True)
    except Exception as exc:
        raise build_exception(exc, MODULE, "rank_ads", "Failed to rank ads", "RANK_ADS_ERROR")


def apply_category_diversity(ranked_ads: List[Dict[str, Any]], max_per_category: int = 2) -> List[Dict[str, Any]]:
    category_count = Counter()
    final_ads = []
    for ad in ranked_ads:
        category = ad.get("category") or "unknown"
        if category_count[category] >= max_per_category:
            continue
        final_ads.append(ad)
        category_count[category] += 1
    return final_ads
