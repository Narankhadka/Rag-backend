from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile, status

from app.services.text_extraction import extract_txt

router = APIRouter()

ALLOWED_EXTENSIONS = {".pdf", ".txt"}




def is_supported_file(filename: str | None) -> bool:
    return Path(filename or "").suffix.lower() in ALLOWED_EXTENSIONS

@router.post("/documents/upload")
async def upload_document(file: UploadFile) -> dict[str, str | int | None]:
    if not is_supported_file(file.filename):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only PDF and TXT files are supported.",
        )
    if file.size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    text_length = None

    if Path(file.filename or "").suffix.lower() == ".txt":
        content = await file.read()

        try:
            text = extract_txt(content)

        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc
        text_length = len(text)

    return {
        "filename": file.filename,
        "content_type": file.content_type,
        "text_length": text_length,
    }
