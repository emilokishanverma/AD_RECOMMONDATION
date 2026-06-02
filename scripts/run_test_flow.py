from app.db.mongo import ping_mongo, ensure_mongo_indexes, ads_collection
from app.db.redis_client import ping_redis
from app.db.qdrant import ensure_qdrant_collection
from app.services.embedding_service import EMBEDDING_DIM
from app.services.ad_service import enrich_pending_ads
from app.services.qdrant_service import sync_active_ads_to_qdrant
from app.recommendation.recommender import recommend_ads
from app.core.logger import logger


def insert_dummy_ads():
    dummy_ads = [
        {"title": "Running Shoes", "description": "Comfortable gym and fitness running shoes", "gender": ["all"], "age_min": 18, "age_max": 40, "budget_remaining": 5000, "status": "active"},
        {"title": "Beauty Makeup Kit", "description": "Lipstick skincare beauty cosmetics products", "gender": ["female"], "age_min": 18, "age_max": 35, "budget_remaining": 6000, "status": "active"},
    ]
    result = ads_collection.insert_many(dummy_ads)
    logger.info(f"Inserted dummy ads: {result.inserted_ids}")
    return result.inserted_ids


def main():
    ping_mongo()
    ping_redis()
    ensure_mongo_indexes()
    ensure_qdrant_collection(EMBEDDING_DIM)
    insert_dummy_ads()
    enriched_count = enrich_pending_ads(limit=10)
    logger.info(f"Enriched count: {enriched_count}")
    synced_count = sync_active_ads_to_qdrant(limit=100)
    logger.info(f"Synced count: {synced_count}")
    ads = recommend_ads(user_id="user_123", user_age=23, user_gender="female", total_ads=10, max_per_category=2)
    print(ads)


if __name__ == "__main__":
    main()
