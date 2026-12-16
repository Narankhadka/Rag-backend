from fastapi import FastAPI
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from qdrant_client import AsyncQdrantClient

from app.database import engine
from app.services.vector_store import ensure_collection

from app.api import document

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    client = AsyncQdrantClient(url="http://127.0.0.1:6333")

    try:
        await ensure_collection(client)
        app.state.qdrant = client
        yield
    finally:
        await client.close()
        await engine.dispose()


app = FastAPI(lifespan=lifespan)

app.include_router(document.router, prefix="/api")
