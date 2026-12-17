import json
from typing import Literal

from httpx2 import AsyncClient
from pydantic import BaseModel

from app.database import settings


class Plan(BaseModel):
    intent: Literal["question", "booking"]
    query: str
    full_name: str
    email: str
    date: str
    time: str


class Answer(BaseModel):
    answer: str
    citations: list[int]


async def ask[T: BaseModel](
    schema: type[T],
    prompt: str,
    data: dict[str, object],
) -> T:
    output_schema = schema.model_json_schema()
    prompt += "\nReturn only JSON matching this schema:\n" + json.dumps(output_schema)

    async with AsyncClient(timeout=150) as client:
        response = await client.post(
            f"{settings.ollama_url}/api/chat",
            json={
                "model": settings.chat_model,
                "messages": [
                    {
                        "role": "system",
                        "content": prompt,
                    },
                    {
                        "role": "user",
                        "content": json.dumps(data, ensure_ascii=False),
                    },
                ],
                "format": output_schema,
                "stream": False,
                "think": False,
                "options": {
                    "temperature": 0,
                    "num_ctx": 8192,
                },
            },
        )

    response.raise_for_status()
    return schema.model_validate_json(
        response.json()["message"]["content"]
    )
