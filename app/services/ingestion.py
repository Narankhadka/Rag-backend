from qdrant_client import AsyncQdrantClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Document
from app.services.embeddings import embed_documents
from app.services.vector_store import upsert_chunks


async def ingest_document(
    session: AsyncSession,
    client: AsyncQdrantClient,
    *,
    filename: str,
    file_type: str,
    strategy: str,
    chunks: list[str],
) -> Document:
    vectors = await embed_documents(chunks)

    document = Document(
        filename=filename,
        file_type=file_type,
        chunking_strategy=strategy,
        chunk_count=len(chunks),
    )

    session.add(document)
    await session.flush()

    await upsert_chunks(client, document.id, chunks, vectors)

    document.status = "ready"

    return document
