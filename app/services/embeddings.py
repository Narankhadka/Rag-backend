from httpx2 import AsyncClient

EMBEDDING_URL = "http://localhost:11434/api/embed"
EMBEDDING_MODEL = "nomic-embed-text"


async def embed_documents(chunks: list[str]) -> list[list[float]]:
    if not chunks:
        return []

    async with AsyncClient(timeout=60.0) as client:
        response = await client.post(
            EMBEDDING_URL,
            json={
                "model": EMBEDDING_MODEL,
                "input": [f"search_document: {chunk}" for chunk in chunks],
                "truncate": False,
            },
        )

    response.raise_for_status()
    return response.json()["embeddings"]
