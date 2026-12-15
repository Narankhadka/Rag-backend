from fastapi import APIRouter, UploadFile , HTTPException, status

from pathlib import Path

router = APIRouter()

ALLOWED_EXTENSIONS = {".pdf", ".txt"}




def is_supported_file(filename: str | None) -> bool:
    return Path(filename or "").suffix.lower() in ALLOWED_EXTENSIONS

@router.post("/documents/upload")
async def upload_document(file: UploadFile) -> dict[str, str | None]:
    if not is_supported_file(file.filename):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only PDF and TXT files are supported.",
        )
    if file.size ==0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    return {
        "filename": file.filename,
        "content_type": file.content_type,
    }
