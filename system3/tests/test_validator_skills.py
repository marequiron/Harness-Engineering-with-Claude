"""Checks for the forked skill."""

from __future__ import annotations

from pathlib import Path

from team_config.validator import validate

from tests.support import check

MONOREPO = Path(__file__).resolve().parents[1] / "monorepo"


def test_skills_directory_present():
    assert check(validate(MONOREPO), "skills_dir_exists").passed


def test_skill_dir_name_matches_frontmatter():
    assert check(validate(MONOREPO), "skill_dir_name:incident-triage").passed


def test_skill_uses_forked_context():
    assert check(validate(MONOREPO), "skill_context_fork:incident-triage").passed


def test_skill_has_description():
    assert check(validate(MONOREPO), "skill_description:incident-triage").passed


def test_skill_name_is_kebab_case():
    assert check(validate(MONOREPO), "skill_name_format:incident-triage").passed


def test_skill_declares_agent():
    assert check(validate(MONOREPO), "skill_agent:incident-triage").passed


def test_skill_body_is_nonempty():
    assert check(validate(MONOREPO), "skill_body:incident-triage").passed
