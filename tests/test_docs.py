"""The committed docs agree with the code: README numbers come from measure.json, and the generated files match."""

from __future__ import annotations

import json
import re

from conftest import ROOT
from netdrift import measure, report
from netdrift.rules import all_rules

RESULTS = ROOT / "docs" / "results"
M = json.loads((RESULTS / "measure.json").read_text(encoding="utf-8"))
README = re.sub(r"\s+", " ", (ROOT / "README.md").read_text(encoding="utf-8"))


def test_measure_md_is_rendered_from_json() -> None:
    assert (RESULTS / "measure.md").read_text(encoding="utf-8") == measure.to_markdown(M)
    assert (RESULTS / "measure.png").stat().st_size > 5000


def test_rules_md_is_current() -> None:
    assert (ROOT / "docs" / "rules.md").read_text(encoding="utf-8") == report.catalogue("markdown")


def test_rule_and_vendor_counts() -> None:
    total = M["rules"]["total"]
    assert total == len(all_rules()) == 17
    assert f"**{total} rules**" in README
    assert len(M["rules"]["by_vendor"]) == 4
    assert "four vendors" in README


def test_sample_numbers_match_readme() -> None:
    s = M["samples"]
    assert s["precision"] == 1.0 and s["recall"] == 1.0
    assert s["detected"] == s["issues"] == 10 and s["false_positives"] == 0
    assert "precision 100%" in README and "recall 100%" in README
    assert f"**{s['detected']} of {s['issues']}**" in README
    assert "0 false positives" in README


def test_trap_numbers_match_readme() -> None:
    t = M["trap"]
    assert t["found"] == t["positives"] == 17 and t["false_alarms"] == 0
    assert f"recall 100% ({t['found']}/{t['positives']})" in README
    assert f"{t['negatives']} negatives" in README


def test_drift_selftest_passes() -> None:
    assert M["drift"]["ok"]


def test_machine_recorded() -> None:
    assert (RESULTS / "machine.txt").read_text(encoding="utf-8").strip()
