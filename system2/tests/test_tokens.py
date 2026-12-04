"""Token counter tests."""

from __future__ import annotations

from retail_context.tokens import count_tokens, tokenize, truncate_to_tokens


def test_count_tokens_empty():
    assert count_tokens("") == 0


def test_count_tokens_words_and_punctuation():
    assert count_tokens("Hello, world!") == 4


def test_tokenize_splits_words_and_symbols():
    assert tokenize("A-1042 $89.99") == ["A", "-", "1042", "$", "89", ".", "99"]


def test_truncate_to_tokens_prefers_whole_lines():
    assert truncate_to_tokens("one two\nthree four", 3) == "one two"
