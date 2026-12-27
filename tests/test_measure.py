"""The measurement: labelled samples, the trap set, the drift self-test, and the rendered outputs."""

from __future__ import annotations

from pathlib import Path

from conftest import SAMPLES, TRAP
from netdrift import measure


def test_samples_perfect() -> None:
    s = measure.samples(SAMPLES)
    assert s["precision"] == 1.0 and s["recall"] == 1.0
    assert s["false_positives"] == 0 and s["missed"] == 0
    assert s["issues"] == s["detected"] == 10
    assert s["devices"] == 7


def test_trap_perfect() -> None:
    t = measure.trap(TRAP)
    assert t["recall"] == 1.0 and t["false_alarms"] == 0
    assert t["found"] == t["positives"] == 17
    assert t["negatives"] == 17


def test_drift_selftest_ok() -> None:
    d = measure.drift_selftest()
    assert d["ok"] and d["volatile_ignored"] and d["real_change_caught"]
    assert d["added"] == 1 and d["removed"] == 1


def test_measure_and_renders(tmp_path: Path) -> None:
    data = measure.measure(SAMPLES, TRAP)
    assert data["netdrift"] == "1.0.0"
    assert data["rules"]["total"] == 17
    assert set(data["rules"]["by_vendor"]) == {"cisco-ios", "arista-eos", "juniper", "mikrotik"}
    head = measure.headline(data)
    assert "precision" in head and "trap recall" in head and "drift self-test ok" in head
    md = measure.to_markdown(data)
    assert "# Measurement" in md and "Labelled sample configs" in md
    # full write, including the matplotlib figure
    measure.write(data, tmp_path)
    assert (tmp_path / "measure.json").exists()
    assert (tmp_path / "measure.md").exists()
    assert (tmp_path / "measure.png").stat().st_size > 5000


def test_write_without_figure(tmp_path: Path) -> None:
    data = measure.measure(SAMPLES, TRAP)
    measure.write(data, tmp_path, make_figure=False)
    assert not (tmp_path / "measure.png").exists()
