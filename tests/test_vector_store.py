from uuid import uuid4

import pytest
from qdrant_client import AsyncQdrantClient

from app.services.vector_store import (
    VECTOR_SIZE,
    ensure_collection,
    search_chunks,
    upsert_chunks,
)


@pytest.mark.anyio
async def test_upsert_and_search_chunks() -> None:
    client = AsyncQdrantClient(location=":memory:")

    try:
        await ensure_collection(client)

        chunks = ["Office hours", "Annual leave"]
        vectors = [
            [-1.0] * VECTOR_SIZE,
            [1.0] * VECTOR_SIZE,
        ]

        await upsert_chunks(client, uuid4(), chunks, vectors)

        results = await search_chunks(
            client,
            vectors[1],
            top_k=1,
        )

        assert len(results) == 1
        assert results[0].payload is not None
        assert results[0].payload["text"] == "Annual leave"

    finally:
        await client.close()
