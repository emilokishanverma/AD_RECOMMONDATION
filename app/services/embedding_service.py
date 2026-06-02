from sentence_transformers import SentenceTransformer
from app.core.config import settings
from app.core.exceptions import build_exception
from app.core.logger import logger

MODULE = "app.services.embedding_service"

try:
    embedding_model = SentenceTransformer(settings.EMBEDDING_MODEL, device="cpu")
    EMBEDDING_DIM = embedding_model.get_sentence_embedding_dimension()
    logger.info(f"Embedding model loaded with dim={EMBEDDING_DIM}")
except Exception as exc:
    raise build_exception(exc, MODULE, "module_init", "Failed to load embedding model", "EMBEDDING_LOAD_ERROR")


def embed_text(text: str):
    try:
        if not text or not text.strip():
            raise ValueError("Cannot create embedding from empty text")
        return embedding_model.encode(text, normalize_embeddings=True).tolist()
    except Exception as exc:
        raise build_exception(exc, MODULE, "embed_text", "Failed to create text embedding", "EMBEDDING_ERROR")


def build_ad_embedding_text(ad: dict) -> str:
    try:
        return " ".join([
            str(ad.get("title", "")),
            str(ad.get("description", "")),
            str(ad.get("ai_category", "")),
            " ".join(ad.get("ai_tags", [])),
        ]).strip()
    except Exception as exc:
        raise build_exception(exc, MODULE, "build_ad_embedding_text", "Failed to build ad embedding text", "EMBEDDING_TEXT_ERROR")
