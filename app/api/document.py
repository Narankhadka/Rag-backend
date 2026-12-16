from pathlib import Path

from fastapi import Request

from app.database import session_factory

from app.services.ingestion import ingest_document

from typing import Annotated, Literal

from fastapi import APIRouter,Form, HTTPException, UploadFile, status

from app.services.text_extraction import extract_txt , extract_pdf
from app.services.chunking import fixed_size_chunking , recursive_chunking

from anyio import to_process, to_thread


router = APIRouter()

ALLOWED_EXTENSIONS = {".pdf", ".txt"}




def is_supported_file(filename: str | None) -> bool:
    return Path(filename or "").suffix.lower() in ALLOWED_EXTENSIONS

@router.post("/documents/upload")
async def upload_document(
    request: Request,
    file: UploadFile,
    strategy: Annotated[Literal["fixed", "recursive"], Form()] = "fixed",
)-> dict[str, str | int | None]:

    extension = Path(file.filename or "").suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only PDF and TXT files are supported.",
        )
    if file.size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    content = await file.read()

    try:
        if extension == ".pdf":
            text = await to_process.run_sync(extract_pdf, content)
        else:
            text = extract_txt(content)

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if strategy == "fixed":
        chunks = await to_thread.run_sync(fixed_size_chunking, text)
    else:
        chunks = await to_thread.run_sync(recursive_chunking, text)

    async with session_factory.begin() as session:
        document = await ingest_document(
            session=session,
            client=request.app.state.qdrant,
            filename=file.filename or "",
            file_type=extension,
            strategy=strategy,
            chunks=chunks,
        )

    return {
        "filename": file.filename,
        "content_type": file.content_type,
        "text_length": len(text),
        "strategy": strategy,
        "chunk_count": len(chunks),
        "document_id": str(document.id),
        "status": document.status,
    }
