import pymupdf

def extract_txt(content: bytes) -> str:
    """Extract text from a TXT file."""
    try:
        text = content.decode("utf-8-sig").strip()

    except UnicodeDecodeError as exc:
        raise ValueError("Invalid UTF-8 encoding in TXT file.") from exc

    if not text:
        raise ValueError("Document contains no readable text.")
    return text

def extract_pdf(content: bytes) -> str:
    """Extract text from a PDF document."""
    try:
        with pymupdf.open(stream=content, filetype="pdf") as doc:
            if not doc.is_pdf:
                raise ValueError("Invalid PDF file.")

            if doc.needs_pass:
                raise ValueError("Password-protected PDFs are not supported.")

            text = "\n".join(
                page.get_text().strip() for page in doc
            ).strip()

    except pymupdf.FileDataError as exc:
        raise ValueError("Invalid PDF file.") from exc

    if not text:
        raise ValueError("PDF contains no readable text.")

    return text
