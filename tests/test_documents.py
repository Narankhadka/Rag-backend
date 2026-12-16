import pymupdf
from fastapi.testclient import TestClient

from collections.abc import Iterator
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import pytest
from qdrant_client import AsyncQdrantClient

from app.main import app

@pytest.fixture
def client() -> Iterator[TestClient]:
    with (
        patch(
            "app.main.AsyncQdrantClient",
            return_value=AsyncQdrantClient(location=":memory:"),
        ),
        patch("app.api.document.session_factory"),
        patch(
            "app.api.document.ingest_document",
            return_value=SimpleNamespace(id=uuid4(), status="ready"),
        ),
        TestClient(app) as test_client,
    ):
        yield test_client

UPLOAD_URL = "/api/documents/upload"


def create_test_pdf(text: str, *, protected: bool = False) -> bytes:
    with pymupdf.open() as doc:
        page = doc.new_page()

        if text:
            page.insert_text((72, 72), text)

        if protected:
            return doc.tobytes(
                encryption=pymupdf.PDF_ENCRYPT_AES_256,
                owner_pw="test-owner",
                user_pw="test-user",
            )

        return doc.tobytes()


def test_upload_txt_file(client: TestClient) -> None:
    response = client.post(
        UPLOAD_URL,
        files={"file": ("notes.txt", b"Hello world", "text/plain")},
    )

    assert response.status_code == 200
    assert response.json()["filename"] == "notes.txt"
    assert response.json()["text_length"] == 11
    assert response.json()["strategy"] == "fixed"
    assert response.json()["chunk_count"] == 1


def test_unsupported_file_type(client: TestClient) -> None:
    response = client.post(
        UPLOAD_URL,
        files={"file": ("photo.jpg", b"image data", "image/jpeg")},
    )

    assert response.status_code == 415


def test_empty_file(client: TestClient) -> None:
    response = client.post(
        UPLOAD_URL,
        files={"file": ("empty.txt", b"", "text/plain")},
    )

    assert response.status_code == 400


def test_whitespace_only_file(client: TestClient) -> None:
    response = client.post(
        UPLOAD_URL,
        files={"file": ("empty.txt", b"   \n  ", "text/plain")},
    )

    assert response.status_code == 400


def test_upload_pdf_file(client: TestClient) -> None:
    content = create_test_pdf("Hello PDF")

    response = client.post(
        UPLOAD_URL,
        files={"file": ("document.pdf", content, "application/pdf")},
    )

    assert response.status_code == 200
    assert response.json()["filename"] == "document.pdf"
    assert response.json()["text_length"] == 9


def test_invalid_pdf(client: TestClient) -> None:
    response = client.post(
        UPLOAD_URL,
        files={"file": ("fake.pdf", b"not a pdf", "application/pdf")},
    )

    assert response.status_code == 400


def test_blank_pdf(client: TestClient) -> None:
    content = create_test_pdf("")

    response = client.post(
        UPLOAD_URL,
        files={"file": ("blank.pdf", content, "application/pdf")},
    )

    assert response.status_code == 400


def test_password_protected_pdf(client: TestClient) -> None:
    content = create_test_pdf("Secret document", protected=True)

    response = client.post(
        UPLOAD_URL,
        files={"file": ("locked.pdf", content, "application/pdf")},
    )

    assert response.status_code == 400


def test_upload_fixed_strategy(client: TestClient) -> None:
    content = b"A" * 300 + b"\n\n" + b"B" * 500

    response = client.post(
        UPLOAD_URL,
        files={"file": ("notes.txt", content, "text/plain")},
        data={"strategy": "fixed"},
    )

    assert response.status_code == 200
    assert response.json()["strategy"] == "fixed"
    assert response.json()["chunk_count"] == 2

def test_upload_recursive_strategy(client: TestClient) -> None:
    content = b"A" * 300 + b"\n\n" + b"B" * 500

    response = client.post(
        UPLOAD_URL,
        files={"file": ("notes.txt", content, "text/plain")},
        data={"strategy": "recursive"},
    )

    assert response.status_code == 200
    assert response.json()["strategy"] == "recursive"
    assert response.json()["chunk_count"] == 3

def test_upload_invalid_strategy(client: TestClient) -> None:
    response = client.post(
        UPLOAD_URL,
        files={"file": ("notes.txt", b"Hello world", "text/plain")},
        data={"strategy": "random"},
    )

    assert response.status_code == 422
