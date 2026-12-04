"""One deterministic token counter shared by raw, compressed and control text."""

from __future__ import annotations

import re

_TOKEN_RE = re.compile(r"\w+|[^\w\s]")


def tokenize(text: str) -> list[str]:
    """Split text into word and punctuation tokens.

    The same function is used everywhere so a budget comparison is meaningful.
    """

    return _TOKEN_RE.findall(text)


def count_tokens(text: str) -> int:
    return len(tokenize(text))


def truncate_to_tokens(text: str, max_tokens: int) -> str:
    """Truncate text to at most ``max_tokens`` tokens.

    Whole lines are preferred so the result still reads like a transcript.
    """

    if max_tokens <= 0:
        return ""
    lines = text.splitlines()
    kept: list[str] = []
    used = 0
    for line in lines:
        line_tokens = count_tokens(line)
        if used + line_tokens > max_tokens:
            break
        kept.append(line)
        used += line_tokens
    if kept:
        return "\n".join(kept)
    return " ".join(tokenize(text)[:max_tokens])
