from httpx2 import AsyncClient

EMBEDDING_URL = "http://localhost:11434/api/embed"
EMBEDDING_MODEL = "nomic-embed-text"


async def _embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []

    async with AsyncClient(timeout=60.0) as client:
        response = await client.post(
            EMBEDDING_URL,
            json={
                "model": EMBEDDING_MODEL,
                "input": texts,
                "truncate": False,
            },
        )

    response.raise_for_status()
    return response.json()["embeddings"]

async def embed_documents(chunks: list[str]) -> list[list[float]]:
    texts = [f"search_document: {chunk}" for chunk in chunks]
    return await _embed_texts(texts)


async def embed_query(question: str) -> list[float]:
    vectors = await _embed_texts([f"search_query: {question}"])
    return vectors[0]
