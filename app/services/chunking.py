

SEPARATORS = ( "\n\n", "\n", " ", " ")



def fixed_size_chunking(
    text: str,
    chunk_size: int = 500,
    overlap: int = 50,
) -> list[str]:

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0.")

    if not 0 <= overlap < chunk_size:
        raise ValueError("Overlap must be between zero and chunk size.")

    chucks: list[str] = []
    step = chunk_size - overlap

    for start in range(0, len(text), step):
        end = start + chunk_size
        chunk = text[start:end]

        if chunk.strip():  # Only add non-empty chunks
            chucks.append(chunk)

        if end >= len(text):
            break
    return chucks

def _find_split_point(
    text: str,
    separators: tuple[str, ...] = SEPARATORS,

) -> int:
    if not separators:
        return len(text)

    separator = separators[0]
    index = text.rfind(separator)

    if index > 0:
        return index + len(separator)
    return _find_split_point(text, separators[1:])

def recursive_chunking(
    text: str,
    chunk_size: int = 500,
    overlap: int = 50,
) -> list[str]:
    if chunk_size <= 0:
        raise ValueError("Chunk size must be positive.")

    if not 0 <= overlap < chunk_size:
        raise ValueError("Overlap must be between zero and chunk size.")

    chunks: list[str] = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))

        if end < len(text):
            split_point = _find_split_point(text[start:end])

            if split_point > overlap:
                end = start + split_point

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = end - overlap

    return chunks
