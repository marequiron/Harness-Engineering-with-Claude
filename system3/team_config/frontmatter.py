"""A tiny dependency-free parser for YAML-ish frontmatter.

Only the subset Claude Code uses is supported: ``key: value`` pairs and
``key:`` followed by ``- item`` list entries. Keeping this local means the
validator runs anywhere without PyYAML.
"""

from __future__ import annotations

from typing import Any


class FrontmatterError(ValueError):
    """Raised when a frontmatter block is present but malformed."""


def _unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        return value[1:-1]
    return value


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Return ``(metadata, body)`` for a markdown document.

    A document without a leading ``---`` block simply has empty metadata and
    the original text as its body.
    """

    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text

    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        raise FrontmatterError("unterminated frontmatter block")

    meta: dict[str, Any] = {}
    current_key: str | None = None

    for raw in lines[1:end]:
        if not raw.strip():
            continue
        stripped = raw.strip()
        if stripped.startswith("- "):
            if current_key is None:
                raise FrontmatterError(f"list item without a key: {stripped!r}")
            item = _unquote(stripped[2:].strip())
            if not isinstance(meta.get(current_key), list):
                meta[current_key] = []
            meta[current_key].append(item)
            continue
        if ":" not in stripped:
            raise FrontmatterError(f"invalid frontmatter line: {stripped!r}")
        key, _, value = stripped.partition(":")
        key = key.strip()
        value = _unquote(value.strip())
        meta[key] = value if value else []
        current_key = key

    body = "\n".join(lines[end + 1 :]).lstrip("\n")
    return meta, body
