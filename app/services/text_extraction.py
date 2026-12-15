def extract_txt(content: bytes) -> str:
    """Extract text from a TXT file."""
    try:
        text = content.decode("utf-8-sig").strip()

    except UnicodeDecodeError as exc:
        raise ValueError("Invalid UTF-8 encoding in TXT file.") from exc

    if not text:
        raise ValueError("Document contains no readable text.")
    return text
