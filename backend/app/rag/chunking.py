"""Split documents into sections ("chunks") that can be retrieved one by one.

Why sections and not whole documents: a language model answers better from a few
short, relevant passages than from whole files, and a citation can point to the
exact part ("Loan laptop coverage" of AGR-002-2026B) instead of a whole PDF.
"""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Section:
    heading: str  # e.g. "Pickup and return"
    text: str     # the body text of that section, whitespace-normalised


def _clean(lines: list[str]) -> str:
    """Join lines into one paragraph (PDF text is hard-wrapped) and collapse spaces."""
    return re.sub(r"\s+", " ", " ".join(lines)).strip()


_MD_LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")
_MD_EMPHASIS = re.compile(r"(\*\*|`)(.+?)\1")  # bold and code; single _ or * are left alone


def _plain(markdown_text: str) -> str:
    """Markdown inline syntax -> plain text: '[text](url)' -> 'text', '**Office B**' -> 'Office B'."""
    return _MD_EMPHASIS.sub(r"\2", _MD_LINK.sub(r"\1", markdown_text))


def split_guide(content_md: str, title: str) -> list[Section]:
    """Split a Markdown guide at its '## ' headings.

    Text before the first '## ' (apart from the '# Title' line) becomes a section
    named after the guide itself.
    """
    sections: list[Section] = []
    heading, lines = title, []

    def flush() -> None:
        text = _plain(_clean(lines))
        if text:
            sections.append(Section(heading, text))

    for line in content_md.splitlines():
        if line.startswith("# "):
            continue  # the document title, already known
        if line.startswith("## "):
            flush()
            heading, lines = line[3:].strip(), []
        else:
            lines.append(line)
    flush()
    return sections


# Metadata lines in the agreement PDFs look like "Support plan   Premium" (3+ spaces between).
_METADATA_LINE = re.compile(r"^(?P<key>[A-Za-z][A-Za-z ()]+?)\s{3,}(?P<value>.+)$")


def _looks_like_heading(line: str) -> bool:
    """Short line without a full stop, starting with a capital: 'Loan laptop coverage'."""
    line = line.strip()
    return (
        0 < len(line) <= 40
        and line[0].isupper()
        and not line.endswith((".", ",", ":", ";"))
        and not _METADATA_LINE.match(line)
    )


def split_agreement(pdf_text: str) -> list[Section]:
    """Split the extracted text of an agreement PDF.

    Layout of the sample PDFs: a title block, then 'Key   value' metadata lines,
    then sections that each start with a short heading line. The metadata becomes
    an 'Agreement details' section, so validity and plan can be cited as well.
    """
    lines = [l.rstrip() for l in pdf_text.splitlines() if l.strip()]
    metadata: list[str] = []
    body_start = 0
    for i, line in enumerate(lines):
        m = _METADATA_LINE.match(line.strip())
        if m:
            metadata.append(f"{m.group('key').strip()}: {m.group('value').strip()}")
            body_start = i + 1

    sections: list[Section] = []
    if metadata:
        sections.append(Section("Agreement details", "; ".join(metadata) + "."))

    heading, body = None, []
    for line in lines[body_start:]:
        if _looks_like_heading(line) and (heading is None or body):
            if heading and body:
                sections.append(Section(heading, _clean(body)))
            heading, body = line.strip(), []
        else:
            body.append(line)
    if heading and body:
        sections.append(Section(heading, _clean(body)))
    return sections
