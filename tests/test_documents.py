from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

UPLOAD_URL = "/api/documents/upload"


def test_upload_txt_file() -> None:
    response = client.post(
        UPLOAD_URL,
        files={"file": ("notes.txt", b"Hello world", "text/plain")},
    )
    assert response.json()["text_length"] == 11
    assert response.status_code == 200
    assert response.json()["filename"] == "notes.txt"


def test_unsupported_file_type() -> None:
    response = client.post(
        UPLOAD_URL,
        files={"file": ("photo.jpg", b"image data", "image/jpeg")},
    )

    assert response.status_code == 415


def test_empty_file() -> None:
    response = client.post(
        UPLOAD_URL,
        files={"file": ("empty.txt", b"", "text/plain")},
    )

    assert response.status_code == 400

def test_whitespace_only_file() -> None:
    response = client.post(
        UPLOAD_URL,
        files={"file": ("empty.txt", b"   \n  ", "text/plain")},
    )

    assert response.status_code == 400
