from uuid import UUID, uuid5
from qdrant_client import AsyncQdrantClient, models

COLLECTION_NAME = "document_chunks"
VECTOR_SIZE = 768


async def ensure_collection(client: AsyncQdrantClient) -> None:
    if await client.collection_exists(collection_name=COLLECTION_NAME):
        return

    await client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=models.VectorParams(
            size=VECTOR_SIZE,
            distance=models.Distance.COSINE,
        ),
    )

async def upsert_chunks(
    client: AsyncQdrantClient,
    document_id: UUID,
    chunks: list[str],
    vectors: list[list[float]],
) -> None:
    points = [
        models.PointStruct(
            id=str(uuid5(document_id, str(index))),
            vector=vector,
            payload={
                "document_id": str(document_id),
                "chunk_index": index,
                "text": chunk,
            },
        )
        for index, (chunk, vector) in enumerate(
            zip(chunks, vectors, strict=True)
        )
    ]

    if points:
        await client.upsert(
            collection_name=COLLECTION_NAME,
            points=points,
            wait=True,
        )
async def search_chunks(
    client: AsyncQdrantClient,
    query_vector: list[float],
    top_k: int = 3,
    document_ids: list[str] | None = None,
) -> list[models.ScoredPoint]:
    scope = None
    if document_ids is not None:
        if not document_ids:
            return []

        scope = models.Filter(
            must=[
                models.FieldCondition(
                    key="document_id",
                    match=models.MatchAny(any=document_ids),
                )
            ]
        )

    results = await client.query_points(
        query_filter=scope,
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=top_k,
        with_payload=True,
        with_vectors=False,
    )

    return results.points
