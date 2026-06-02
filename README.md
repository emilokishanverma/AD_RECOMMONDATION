# AI Ad Recommendation Modular Project

This is the modular version of the notebook system.

## Main Components

- MongoDB: source of truth for ads and users
- Qdrant: vector search index
- Redis: 24-hour clicked ad context
- Ollama/Qwen: local LLM for ad category and tags
- SentenceTransformer: text embeddings
- CLIP: image-to-tag matching

## Run

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python scripts/run_test_flow.py
```

Start required services first:

```bash
docker start mongo-ad-system
docker start redis-ad-system
docker start qdrant-ad-system
ollama run qwen2.5:3b
```

## Folder Structure

```txt
app/core          config, logging, custom exceptions
app/db            MongoDB, Redis, Qdrant connections
app/services      LLM, embedding, ad, Qdrant, CLIP, click services
app/recommendation retrieval, ranking, final recommender
app/sync          MongoDB to Qdrant sync logic
scripts           runnable test scripts
logs              app.log output
```
