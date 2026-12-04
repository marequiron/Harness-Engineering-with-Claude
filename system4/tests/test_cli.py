"""CLI demo tests."""

from __future__ import annotations

from shift_orchestrator import run


def _demo(tmp_path):
    return run.main(["--demo", "--out", str(tmp_path)])


def test_demo_exits_zero(tmp_path):
    assert _demo(tmp_path) == 0


def test_demo_prints_shift_c_17(tmp_path, capsys):
    _demo(tmp_path)

    assert "shift C: 17 new defects" in capsys.readouterr().out


def test_demo_writes_db_and_state(tmp_path):
    _demo(tmp_path)

    for name in (
        "defects.db",
        "hot_state.json",
        "checkpoint.json",
        "scratchpad.md",
        "manifest.json",
        "report.md",
    ):
        assert (tmp_path / name).exists()


def test_demo_writes_recovery_and_fork(tmp_path):
    _demo(tmp_path)

    recovery = tmp_path / "recovery" / "recovery.json"
    assert recovery.exists()
    assert list((tmp_path / "recovery" / "investigations").glob("*.md"))
    assert list((tmp_path / "investigations").glob("*.md"))


def test_demo_hot_state_under_limit(tmp_path):
    _demo(tmp_path)

    assert (tmp_path / "hot_state.json").stat().st_size < 5000
