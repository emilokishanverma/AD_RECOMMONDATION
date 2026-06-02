from collections import Counter, defaultdict
from PIL import Image
from transformers import pipeline
from app.core.config import settings
from app.db.mongo import ads_collection, users_collection
from app.core.exceptions import build_exception
from app.core.logger import logger

MODULE = "app.services.clip_service"

try:
    clip_classifier = pipeline(task="zero-shot-image-classification", model=settings.CLIP_MODEL, device=-1)
    logger.info("CLIP model loaded")
except Exception as exc:
    raise build_exception(exc, MODULE, "module_init", "Failed to load CLIP model", "CLIP_LOAD_ERROR")


def get_custom_clip_tags_from_ads(max_tags: int = 500):
    try:
        cursor = ads_collection.find({"status": "active", "budget_remaining": {"$gt": 0}, "ai_tags": {"$exists": True, "$ne": []}}, {"ai_tags": 1})
        tags = []
        for ad in cursor:
            tags.extend([str(tag).strip().lower() for tag in ad.get("ai_tags", []) if str(tag).strip()])
        unique_tags = list(dict.fromkeys(tags))[:max_tags]
        if not unique_tags:
            raise ValueError("No active ad ai_tags found. Create/enrich ads first.")
        return unique_tags
    except Exception as exc:
        raise build_exception(exc, MODULE, "get_custom_clip_tags_from_ads", "Failed to get custom CLIP tags", "CLIP_TAGS_ERROR")


def extract_user_image_tags_with_clip(image_path: str, top_k: int = 8):
    try:
        tags = get_custom_clip_tags_from_ads()
        with Image.open(image_path) as img:
            image = img.convert("RGB")
        results = clip_classifier(image, candidate_labels=tags)
        return [{"tag": item["label"], "score": float(item["score"])} for item in results[:top_k]]
    except Exception as exc:
        raise build_exception(exc, MODULE, "extract_user_image_tags_with_clip", "Failed to extract image tags with CLIP", "CLIP_EXTRACT_ERROR")


def get_tag_to_category_map():
    try:
        cursor = ads_collection.find({"ai_tags": {"$exists": True, "$ne": []}, "ai_category": {"$exists": True}}, {"ai_tags": 1, "ai_category": 1})
        tag_category_counter = defaultdict(Counter)
        for ad in cursor:
            category = ad.get("ai_category")
            for tag in ad.get("ai_tags", []):
                clean_tag = str(tag).strip().lower()
                if clean_tag and category:
                    tag_category_counter[clean_tag][category] += 1
        return {tag: counter.most_common(1)[0][0] for tag, counter in tag_category_counter.items()}
    except Exception as exc:
        raise build_exception(exc, MODULE, "get_tag_to_category_map", "Failed to build tag/category map", "CLIP_TAG_CATEGORY_ERROR")


def create_interest_from_image_tags(image_tags):
    try:
        tag_to_category = get_tag_to_category_map()
        category_scores = Counter()
        category_tags = defaultdict(list)
        for item in image_tags:
            tag = str(item["tag"]).strip().lower()
            category = tag_to_category.get(tag)
            if not category:
                continue
            category_scores[category] += float(item.get("score", 0))
            category_tags[category].append(tag)
        if not category_scores:
            return None
        category = category_scores.most_common(1)[0][0]
        return {"category": category, "tags": list(dict.fromkeys(category_tags[category])), "source": "image_upload"}
    except Exception as exc:
        raise build_exception(exc, MODULE, "create_interest_from_image_tags", "Failed to create interest from image tags", "CLIP_INTEREST_ERROR")


def update_latest_5_interests(user_id: str, new_interest):
    try:
        user = users_collection.find_one({"user_id": user_id}) or {"latest_interests": []}
        existing = user.get("latest_interests", [])
        if not new_interest:
            return existing
        filtered = [item for item in existing if item.get("category") != new_interest["category"]]
        updated = [new_interest] + filtered
        updated = updated[:settings.MAX_LATEST_INTERESTS]
        users_collection.update_one({"user_id": user_id}, {"$set": {"latest_interests": updated}}, upsert=True)
        return updated
    except Exception as exc:
        raise build_exception(exc, MODULE, "update_latest_5_interests", "Failed to update latest interests", "CLIP_UPDATE_INTEREST_ERROR")


def process_user_uploaded_images(user_id: str, image_paths: list[str]):
    try:
        all_image_results = []
        all_interests = []
        for image_path in image_paths:
            image_tags = extract_user_image_tags_with_clip(image_path)
            new_interest = create_interest_from_image_tags(image_tags)
            all_image_results.append({"image_path": image_path, "image_tags": image_tags, "new_interest": new_interest})
            if new_interest:
                all_interests.append(new_interest)
        latest_interests = []
        for interest in all_interests:
            latest_interests = update_latest_5_interests(user_id, interest)
        return {"user_id": user_id, "processed_images": len(image_paths), "image_results": all_image_results, "latest_interests": latest_interests}
    except Exception as exc:
        raise build_exception(exc, MODULE, "process_user_uploaded_images", "Failed to process uploaded images", "CLIP_PROCESS_IMAGES_ERROR")
