"""Markdown section extraction for context slicing."""

from __future__ import annotations

import re
from typing import Iterable


def extract_sections(markdown: str, headings: Iterable[str]) -> str:
    """Extract markdown sections whose headings match any of the given names."""
    wanted = {h.lower().strip() for h in headings}
    if not wanted:
        return ""

    pattern = re.compile(r"^(#{1,6})\s+(.+)$", re.MULTILINE)
    matches = list(pattern.finditer(markdown))
    if not matches:
        return markdown if not wanted else ""

    sections: list[str] = []
    for idx, match in enumerate(matches):
        title = match.group(2).strip()
        if title.lower() not in wanted and not any(w in title.lower() for w in wanted):
            continue
        start = match.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(markdown)
        sections.append(markdown[start:end].strip())

    return "\n\n".join(sections)


def extract_by_keywords(markdown: str, keywords: Iterable[str]) -> str:
    """Extract sections or paragraphs mentioning dependency keywords."""
    keywords_lower = [k.lower() for k in keywords if k]
    if not keywords_lower:
        return ""

    sections: list[str] = []
    for block in re.split(r"\n(?=#{1,6}\s)", markdown):
        lower = block.lower()
        if any(k in lower for k in keywords_lower):
            sections.append(block.strip())
    return "\n\n".join(sections)
