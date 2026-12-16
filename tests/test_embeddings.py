import asyncio
from unittest.mock import AsyncMock, Mock, patch

from app.services.embeddings import embed_documents


def test_empty_chunks() -> None:
    result = asyncio.run(embed_documents([]))
    assert result == []


def test_embed_documents() -> None:
    chunks = ["Hello world", "Learn Python"]
    vectors = [[0.1] * 768, [0.2] * 768]

    response = Mock()
    response.json.return_value = {"embeddings": vectors}

    with patch(
        "app.services.embeddings.AsyncClient.post",
        new_callable=AsyncMock,
        return_value=response,
    ) as mock_post:
        result = asyncio.run(embed_documents(chunks))

    assert result == vectors
    mock_post.assert_awaited_once()
