from itertools import pairwise
from pathlib import Path

import pytest

from services.chunking import chunk_text, extract_metadata, parse_docs

SAMPLE_FILES = sorted(Path("sample_md").glob("*.md"))


def assert_chunk_structure(text: str, chunks: list) -> None:
    assert chunks
    assert chunks[0].start_offset == 0
    assert chunks[-1].end_offset == len(text)

    for chunk in chunks:
        assert chunk.content == text[chunk.start_offset : chunk.end_offset]
        assert chunk.end_offset > chunk.start_offset

    for previous, following in pairwise(chunks):
        assert following.start_offset <= previous.end_offset
        assert following.start_offset > previous.start_offset


def assert_no_mid_word_boundaries(text: str, chunks: list) -> None:
    for chunk in chunks:
        for offset in (chunk.start_offset, chunk.end_offset):
            assert not (
                0 < offset < len(text)
                and text[offset - 1].isalnum()
                and text[offset].isalnum()
            )


def test_chunk_text_preserves_source_offsets_and_overlap() -> None:
    text = (
        "# Local Archive\n\n"
        "The archive stores historic river maps and field notes for researchers.\n\n"
        "The second section explains how the records are preserved."
    )

    chunks = chunk_text(text, chunk_size=55, chunk_overlap=12)

    assert len(chunks) > 1
    assert [chunk.chunk_index for chunk in chunks] == list(range(len(chunks)))
    assert chunks[0].header == "Local Archive"
    assert chunks[0].start_offset == 0
    assert chunks[-1].end_offset == len(text)
    for chunk in chunks:
        assert chunk.content == text[chunk.start_offset : chunk.end_offset]
        assert chunk.end_offset > chunk.start_offset
    for previous, following in pairwise(chunks):
        assert following.start_offset < previous.end_offset


@pytest.mark.parametrize("chunk_size, overlap", [(200, 50), (1200, 300)])
@pytest.mark.parametrize("sample_path", SAMPLE_FILES, ids=lambda path: path.name)
def test_sample_chunk_boundaries_do_not_split_words(
    sample_path: Path, chunk_size: int, overlap: int
) -> None:
    text = sample_path.read_text(encoding="utf-8")

    chunks = chunk_text(text, chunk_size=chunk_size, chunk_overlap=overlap)

    assert_no_mid_word_boundaries(text, chunks)


@pytest.mark.parametrize("chunk_size, overlap", [(200, 50), (1200, 300)])
@pytest.mark.parametrize("sample_path", SAMPLE_FILES, ids=lambda path: path.name)
def test_sample_chunks_preserve_source_structure(
    sample_path: Path, chunk_size: int, overlap: int
) -> None:
    text = sample_path.read_text(encoding="utf-8")

    chunks = chunk_text(text, chunk_size=chunk_size, chunk_overlap=overlap)

    assert_chunk_structure(text, chunks)


def test_long_paragraph_of_words_splits_on_word_boundaries() -> None:
    text = "normal " * 714 + "go"
    assert len(text) == 5000

    chunks = chunk_text(text, chunk_size=200, chunk_overlap=50)

    assert len(chunks) > 1
    assert_chunk_structure(text, chunks)
    assert_no_mid_word_boundaries(text, chunks)


def test_long_single_token_preserves_chunk_structure() -> None:
    text = "x" * 3000

    chunks = chunk_text(text, chunk_size=200, chunk_overlap=50)

    assert len(chunks) > 1
    assert_chunk_structure(text, chunks)


def test_crlf_paragraphs_preserve_chunk_invariants() -> None:
    text = "first " * 10 + "\r\n\r\n" + "second " * 10 + "\r\n\r\n" + "third " * 10

    chunks = chunk_text(text, chunk_size=60, chunk_overlap=15)

    assert_chunk_structure(text, chunks)
    assert_no_mid_word_boundaries(text, chunks)


def test_chunk_text_handles_empty_and_rejects_invalid_sizes() -> None:
    assert chunk_text("", chunk_size=20, chunk_overlap=4) == []
    assert len(chunk_text("short text", chunk_size=20, chunk_overlap=4)) == 1

    with pytest.raises(ValueError, match="chunk_size"):
        chunk_text("text", chunk_size=0, chunk_overlap=0)
    with pytest.raises(ValueError, match="chunk_overlap"):
        chunk_text("text", chunk_size=5, chunk_overlap=5)


def test_chunk_text_recognizes_windows_paragraph_breaks() -> None:
    text = (
        "First paragraph contains enough useful material for a chunk.\r\n \t\r\n"
        "Second paragraph continues with more source material."
    )

    chunks = chunk_text(text, chunk_size=80, chunk_overlap=6)

    assert text[: chunks[0].end_offset].endswith("\r\n \t\r\n")
    assert all(
        chunk.content == text[chunk.start_offset : chunk.end_offset] for chunk in chunks
    )


def test_extract_metadata_reads_frontmatter_and_markdown_heading() -> None:
    text = (
        "---\n"
        "title: Field Notes\n"
        "year: 2025\n"
        "author: Research Team\n"
        "---\n"
        "# Body heading\n"
    )

    assert extract_metadata("fallback.md", text) == (
        "Field Notes",
        2025,
        "Research Team",
    )
    assert extract_metadata("notes.md", "# Indonesian Notes\n") == (
        "Indonesian Notes",
        None,
        None,
    )


def test_parse_docs_decodes_bom_before_frontmatter_and_source_text(
    tmp_path: Path,
) -> None:
    text = "\ufeff---\ntitle: X\nyear: 2024\n---\n# H"
    path = tmp_path / "bom.md"
    path.write_text(text, encoding="utf-8")

    title, year, author, decoded_text = parse_docs(path)

    assert title == "X"
    assert year == 2024
    assert author is None
    assert decoded_text == text.removeprefix("\ufeff")


def test_frontmatter_is_ignored_without_closing_delimiter() -> None:
    text = "---\nauthor: Budi\n\n# Judul\nbody"

    assert extract_metadata("notes.md", text) == ("Judul", None, None)


def test_frontmatter_strips_surrounding_quotes() -> None:
    text = '---\ntitle: "Quoted Title"\n---\n'

    assert extract_metadata("notes.md", text) == ("Quoted Title", None, None)


def test_heading_inside_fenced_code_is_not_used_as_title() -> None:
    text = "```bash\n# install deps\n```\n# Judul"

    assert extract_metadata("notes.md", text) == ("Judul", None, None)


@pytest.mark.parametrize(
    ("text", "expected_title"),
    [
        ("## Subheading\n# Main title\n# Later H1", "Main title"),
        ("### Fallback heading\n## Later heading", "Fallback heading"),
    ],
)
def test_title_prefers_first_h1_then_falls_back_to_first_heading(
    text: str, expected_title: str
) -> None:
    assert extract_metadata("notes.md", text) == (expected_title, None, None)
