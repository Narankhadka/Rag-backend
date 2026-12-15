import pymupdf
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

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


def test_upload_txt_file() -> None:
    response = client.post(
        UPLOAD_URL,
        files={"file": ("notes.txt", b"Hello world", "text/plain")},
    )

    assert response.status_code == 200
    assert response.json()["filename"] == "notes.txt"
    assert response.json()["text_length"] == 11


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


def test_upload_pdf_file() -> None:
    content = create_test_pdf("Hello PDF")

    response = client.post(
        UPLOAD_URL,
        files={"file": ("document.pdf", content, "application/pdf")},
    )

    assert response.status_code == 200
    assert response.json()["filename"] == "document.pdf"
    assert response.json()["text_length"] == 9


def test_invalid_pdf() -> None:
    response = client.post(
        UPLOAD_URL,
        files={"file": ("fake.pdf", b"not a pdf", "application/pdf")},
    )

    assert response.status_code == 400


def test_blank_pdf() -> None:
    content = create_test_pdf("")

    response = client.post(
        UPLOAD_URL,
        files={"file": ("blank.pdf", content, "application/pdf")},
    )

    assert response.status_code == 400


def test_password_protected_pdf() -> None:
    content = create_test_pdf("Secret document", protected=True)

    response = client.post(
        UPLOAD_URL,
        files={"file": ("locked.pdf", content, "application/pdf")},
    )

    assert response.status_code == 400
