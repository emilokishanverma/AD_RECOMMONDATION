import json
import requests
from app.core.config import settings
from app.core.exceptions import build_exception
from app.core.logger import logger

MODULE = "app.services.llm_service"


def extract_json_from_text(text: str) -> dict:
    try:
        text = text.strip().replace("```json", "").replace("```", "").strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1:
            raise ValueError(f"No JSON found in LLM response: {text}")
        return json.loads(text[start:end + 1])
    except Exception as exc:
        raise build_exception(exc, MODULE, "extract_json_from_text", "Failed to parse LLM JSON", "LLM_JSON_PARSE_ERROR")


def generate_tags_with_llm(ad_description: str, ad_title: str = "") -> dict:
    try:
        prompt = f'''
You are an ad understanding system.

Task:
Generate ad category and custom tags from the ad.

Rules:
- Return valid JSON only.
- Do not include markdown.
- Do not decide age or gender.
- Generate one category.
- Generate useful custom tags for ad recommendation.
- Tags must be lowercase.
- Maximum 12 tags.

Ad title:
{ad_title}

Ad description:
{ad_description}

Return exactly:
{{
  "category": "string",
  "tags": ["tag1", "tag2"]
}}
'''
        response = requests.post(
            settings.OLLAMA_URL,
            json={
                "model": settings.OLLAMA_MODEL,
                "messages": [
                    {"role": "system", "content": "You are an ad understanding system. Return valid JSON only."},
                    {"role": "user", "content": prompt},
                ],
                "stream": False,
                "options": {"temperature": 0},
            },
            timeout=120,
        )
        response.raise_for_status()
        content = response.json()["message"]["content"]
        data = extract_json_from_text(content)
        category = str(data.get("category", "general")).strip().lower()
        tags = data.get("tags", [])
        if not isinstance(tags, list):
            tags = []
        tags = [str(tag).strip().lower() for tag in tags if str(tag).strip()]
        tags = list(dict.fromkeys(tags))[:12]
        if not tags:
            tags = [category]
        logger.info(f"LLM generated category={category}, tags={tags}")
        return {"category": category, "tags": tags}
    except Exception as exc:
        raise build_exception(exc, MODULE, "generate_tags_with_llm", "Failed to generate ad tags", "LLM_TAG_ERROR")
