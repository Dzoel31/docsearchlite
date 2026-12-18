import re
from pathlib import Path

from models.document import Chunk

_HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$")
_FRONTMATTER_FIELD_RE = re.compile(r"^([A-Za-z_]+)\s*:\s*(.*?)\s*$")
_PARAGRAPH_BREAK_RE = re.compile(r"\r?\n[ \t]*\r?\n")
_SENTENCE_BREAK_RE = re.compile(r"""[.!?]["')\]]*(?:[ \t]|\r?\n)+""")


def extract_metadata(filename: str, text: str) -> tuple[str, int | None, str | None]:
    text = text.removeprefix("\ufeff")
    title = Path(filename).stem
    title_from_frontmatter = False
    year: int | None = None
    author: str | None = None

    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        closing_fence = next(
            (
                index
                for index, line in enumerate(lines[1:], start=1)
                if line.strip() == "---"
            ),
            None,
        )
        frontmatter_lines = lines[1:closing_fence] if closing_fence is not None else ()
        for line in frontmatter_lines:
            match = _FRONTMATTER_FIELD_RE.match(line)
            if match is None:
                continue
            key, value = match.groups()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
                value = value[1:-1]
            if key.casefold() == "title" and value:
                title = value
                title_from_frontmatter = True
            elif key.casefold() == "author" and value:
                author = value
            elif key.casefold() == "year":
                try:
                    year = int(value)
                except ValueError:
                    year = None

    if not title_from_frontmatter:
        first_heading: str | None = None
        first_h1: str | None = None
        inside_fence = False
        for line in lines:
            if line.lstrip().startswith("```"):
                inside_fence = not inside_fence
                continue
            if inside_fence:
                continue

            match = _HEADING_RE.match(line)
            if match is None:
                continue
            if first_heading is None:
                first_heading = match.group(1)
            marker = re.match(r"^\s{0,3}(#{1,6})\s+", line)
            if marker is not None and len(marker.group(1)) == 1:
                first_h1 = match.group(1)
                break

        title = first_h1 or first_heading or title

    return title, year, author


def parse_docs(filename: Path) -> tuple[str, int | None, str | None, str]:
    text = filename.read_text(encoding="utf-8-sig")
    title, year, author = extract_metadata(filename.name, text)
    return title, year, author, text


def _is_mid_word(text: str, pos: int) -> bool:
    return 0 < pos < len(text) and text[pos - 1].isalnum() and text[pos].isalnum()


def _snap_forward(text: str, pos: int) -> int:
    while _is_mid_word(text, pos):
        pos += 1
    return pos


def _back_to_word_boundary(text: str, minimum: int, maximum: int) -> int:
    if not _is_mid_word(text, maximum):
        return maximum
    cut = max(text.rfind(c, minimum, maximum) for c in (" ", "\n", "\t"))
    return cut + 1 if cut != -1 else maximum


def _chunk_end(text: str, start: int, maximum: int, chunk_size: int) -> int:
    if maximum == len(text):
        return maximum

    minimum_boundary = start + max(1, chunk_size // 2)
    paragraph_end = start
    for match in _PARAGRAPH_BREAK_RE.finditer(text, start + 1, maximum):
        if match.start() >= minimum_boundary:
            paragraph_end = match.end()
    if paragraph_end > start:
        return paragraph_end

    sentence_end = start
    for match in _SENTENCE_BREAK_RE.finditer(text, start, maximum):
        sentence_end = match.end()
    if sentence_end >= minimum_boundary:
        return sentence_end
    return _back_to_word_boundary(text, minimum_boundary, maximum)


def chunk_text(text: str, chunk_size: int, chunk_overlap: int) -> list[Chunk]:
    if chunk_size < 1:
        raise ValueError("chunk_size must be positive")
    if not 0 <= chunk_overlap < chunk_size:
        raise ValueError(
            "chunk_overlap must be non-negative and smaller than chunk_size"
        )
    if not text:
        return []

    chunks: list[Chunk] = []
    start = 0
    chunk_index = 0
    current_header = ""

    while start < len(text):
        maximum = min(start + chunk_size, len(text))
        end = _chunk_end(text, start, maximum, chunk_size)
        content = text[start:end]
        for line in content.splitlines():
            match = _HEADING_RE.match(line)
            if match:
                current_header = match.group(1)

        chunks.append(
            Chunk(
                chunk_index=chunk_index,
                start_offset=start,
                end_offset=end,
                header=current_header,
                content=content,
            )
        )

        if end == len(text):
            break
        start = min(_snap_forward(text, max(start + 1, end - chunk_overlap)), end)
        chunk_index += 1

    return chunks
