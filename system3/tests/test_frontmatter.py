"""Frontmatter parser tests."""

from __future__ import annotations

import pytest

from team_config.frontmatter import FrontmatterError, parse_frontmatter


def test_parse_simple_key_value():
    meta, _ = parse_frontmatter("---\nname: demo\n---\nBody\n")

    assert meta["name"] == "demo"


def test_parse_list_values():
    meta, _ = parse_frontmatter(
        '---\npaths:\n  - "apps/api/**"\n  - apps/web/**\n---\nBody\n'
    )

    assert meta["paths"] == ["apps/api/**", "apps/web/**"]


def test_parse_returns_body():
    _, body = parse_frontmatter("---\nname: demo\n---\nLine one\nLine two\n")

    assert body.strip() == "Line one\nLine two"


def test_missing_frontmatter_returns_empty():
    meta, body = parse_frontmatter("# Just markdown\n")

    assert meta == {}
    assert body == "# Just markdown\n"


def test_unterminated_frontmatter_raises():
    with pytest.raises(FrontmatterError):
        parse_frontmatter("---\nname: demo\nBody without a close\n")


def test_quotes_are_stripped():
    meta, _ = parse_frontmatter('---\nname: "quoted"\n---\nBody\n')

    assert meta["name"] == "quoted"
