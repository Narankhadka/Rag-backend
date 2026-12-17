import asyncio
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Request
from httpx2 import HTTPError
from pydantic import BaseModel, ConfigDict, Field
from qdrant_client.http.exceptions import ApiException
from redis.asyncio import Redis
from redis.exceptions import LockError, RedisError
from sqlalchemy.exc import SQLAlchemyError

from app.services.chat import Source, State, respond

router = APIRouter()


class ChatRequest(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    message: str = Field(min_length=1, max_length=1500)
    session_id: UUID | None = None
    document_id: UUID | None = None


class ChatResponse(BaseModel):
    session_id: UUID
    answer: str
    sources: list[Source]


@router.post("/chat")
async def chat(
    body: ChatRequest,
    request: Request,
) -> ChatResponse:
    session_id = body.session_id or uuid4()
    key = f"chat:{session_id}"

    cache: Redis = request.app.state.redis

    try:
        async with (
            asyncio.timeout(200),
            cache.lock(
                key + ":lock",
                timeout=220,
                blocking_timeout=1,
            ),
        ):
            raw = await cache.get(key)

            state = State.model_validate_json(raw) if raw else State()

            if body.document_id and body.document_id != state.document_id:
                state.document_id = body.document_id
                state.history.clear()

            answer, sources = await respond(
                request.app.state.qdrant,
                state,
                body.message,
            )

            await cache.set(
                key,
                state.model_dump_json(),
                ex=3600,
            )

    except LockError as exc:
        raise HTTPException(
            status_code=409,
            detail="Another message is being processed.",
        ) from exc

    except (ValueError, KeyError, IndexError) as exc:
        raise HTTPException(
            status_code=502,
            detail="Invalid service response.",
        ) from exc

    except (
        TimeoutError,
        RedisError,
        HTTPError,
        SQLAlchemyError,
        ApiException,
        OSError,
    ) as exc:
        raise HTTPException(
            status_code=503,
            detail="Chat service unavailable.",
        ) from exc

    return ChatResponse(
        session_id=session_id,
        answer=answer,
        sources=sources,
    )
