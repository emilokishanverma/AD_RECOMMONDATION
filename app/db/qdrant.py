from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams
from app.core.config import settings
from app.core.exceptions import build_exception
from app.core.logger import logger

MODULE = "app.db.qdrant"

try:
    qdrant_client = QdrantClient(url=settings.QDRANT_URL)
except Exception as exc:
    raise build_exception(exc, MODULE, "module_init", "Failed to initialize Qdrant", "QDRANT_INIT_ERROR")


def ensure_qdrant_collection(vector_size: int, recreate: bool = False):
    try:
        collections = qdrant_client.get_collections().collections
        names = {collection.name for collection in collections}
        if recreate and settings.QDRANT_COLLECTION in names:
            qdrant_client.delete_collection(settings.QDRANT_COLLECTION)
            names.remove(settings.QDRANT_COLLECTION)
        if settings.QDRANT_COLLECTION not in names:
            qdrant_client.create_collection(
                collection_name=settings.QDRANT_COLLECTION,
                vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
            )
            logger.info(f"Created Qdrant collection: {settings.QDRANT_COLLECTION}")
        else:
            logger.info(f"Qdrant collection exists: {settings.QDRANT_COLLECTION}")
    except Exception as exc:
        raise build_exception(exc, MODULE, "ensure_qdrant_collection", "Failed to ensure Qdrant collection", "QDRANT_COLLECTION_ERROR")
