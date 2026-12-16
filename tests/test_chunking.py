from app.services.chunking import fixed_size_chunking , recursive_chunking
import pytest

def test_chunking_with_overlap() -> None:
    chunks = fixed_size_chunking(
        text="ABCDEFGHIJ",
        chunk_size=5,
        overlap=2,
    )

    assert chunks == ["ABCDE", "DEFGH", "GHIJ"]

def test_chunking_without_overlap() -> None:
    chunks = fixed_size_chunking(
        text="ABCDEFGHIJ",
        chunk_size=5,
        overlap=0,
    )

    assert chunks == ["ABCDE", "FGHIJ"]

def test_short_text() -> None:
    chunks = fixed_size_chunking(
        text="Hello",
        chunk_size=10,
        overlap=2,
    )

    assert chunks == ["Hello"]

def test_empty_text() -> None:
    chunks = fixed_size_chunking(text="")

    assert chunks == []

def test_invalid_chunk_size() -> None:
    with pytest.raises(ValueError):
        fixed_size_chunking(
            text="Hello",
            chunk_size=0,
            overlap=0,
        )

def test_invalid_overlap() -> None:
    with pytest.raises(ValueError, match="Overlap"):
        fixed_size_chunking(
            text="Hello world",
            chunk_size=5,
            overlap=5,
        )
def test_recursive_sentence_boundary() -> None:
    chunks = recursive_chunking(
        text="Ram reads. Sita sings.",
        chunk_size=13,
        overlap=0,
    )

    assert chunks == ["Ram reads.", "Sita sings."]

def test_recursive_paragraph_boundary() -> None:
    chunks = recursive_chunking(
        text="Ram reads.\n\nSita sings. Hari runs.",
        chunk_size=24,
        overlap=0,
    )

    assert chunks == ["Ram reads.", "Sita sings. Hari runs."]

def test_recursive_newline_boundary() -> None:
    chunks = recursive_chunking(
        text="Heading\nRam reads. Sita sings.",
        chunk_size=22,
        overlap=0,
    )

    assert chunks == ["Heading", "Ram reads. Sita sings."]

def test_recursive_word_boundary() -> None:
    chunks = recursive_chunking(
        text="I love Python",
        chunk_size=8,
        overlap=0,
    )

    assert chunks == ["I love", "Python"]

def test_recursive_character_fallback() -> None:
    chunks = recursive_chunking(
        text="ABCDEFGHIJ",
        chunk_size=4,
        overlap=0,
    )

    assert chunks == ["ABCD", "EFGH", "IJ"]

def test_recursive_with_overlap() -> None:
    chunks = recursive_chunking(
        text="red blue green",
        chunk_size=10,
        overlap=5,
    )

    assert chunks == ["red blue", "blue green"]

def test_recursive_invalid_overlap() -> None:
    with pytest.raises(ValueError, match="Overlap"):
        recursive_chunking(
            text="Hello world",
            chunk_size=5,
            overlap=5,
        )
def test_recursive_empty_text() -> None:
    chunks = recursive_chunking(text="")

    assert chunks == []


def test_recursive_invalid_chunk_size() -> None:
    with pytest.raises(ValueError, match="Chunk size"):
        recursive_chunking(
            text="Hello world",
            chunk_size=0,
            overlap=0,
        )
def test_recursive_chunking_prioritizes_sentence_over_space() -> None:
    text = "Ram reads. Sita sings."

    chunks = recursive_chunking(text, chunk_size=16, overlap=0)

    assert chunks == ["Ram reads.", "Sita sings."]
