from app.db.mongo import ads_collection
from app.sync.qdrant_sync import sync_single_ad_to_qdrant

sample_ad = ads_collection.find_one({"status": "active"})
if not sample_ad:
    print("No active ad found")
else:
    ads_collection.update_one({"_id": sample_ad["_id"]}, {"$set": {"budget_remaining": 0}})
    result = sync_single_ad_to_qdrant(ad_id=sample_ad["_id"], changed_fields={"budget_remaining"})
    print(result)
