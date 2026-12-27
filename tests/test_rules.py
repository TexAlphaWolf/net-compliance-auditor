"""Every rule, via the trap set: the positive case fires it, the negative one does not."""

from __future__ import annotations

import json

import pytest

from conftest import TRAP
from netdrift import engine, sources
from netdrift.model import CISCO_IOS, Rule
from netdrift.rules import all_rules, rule

EXPECTED = json.loads((TRAP / "expected.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_trap_case(name: str) -> None:
    info = EXPECTED[name]
    snap = sources.load(TRAP / f"{name}.conf")
    fired = info["rule"] in {f.rule_id for f in engine.check([snap], only={info["rule"]})}
    assert fired is info["expect"], (name, info)


def test_every_rule_has_both_trap_cases() -> None:
    ids = {meta.id for meta, _ in all_rules()}
    covered = {info["rule"] for info in EXPECTED.values()}
    assert ids == covered
    for rid in ids:
        kinds = {EXPECTED[n]["expect"] for n in EXPECTED if EXPECTED[n]["rule"] == rid}
        assert kinds == {True, False}, rid


def test_rule_metadata_is_valid() -> None:
    for meta, _ in all_rules():
        assert meta.severity
        assert meta.vendors
        assert meta.rationale and meta.fix


def test_bad_severity_rejected() -> None:
    with pytest.raises(ValueError, match="bad severity"):
        Rule(id="X", title="t", severity="nope", vendors=(CISCO_IOS,), rationale="r", fix="f")


def test_bad_vendor_rejected() -> None:
    with pytest.raises(ValueError, match="unknown vendor"):
        Rule(id="X", title="t", severity="high", vendors=("acme",), rationale="r", fix="f")


def test_duplicate_rule_id_rejected() -> None:
    with pytest.raises(ValueError, match="duplicate rule id"):

        @rule(id="NDC001", title="t", severity="high", vendors=(CISCO_IOS,), rationale="r", fix="f")
        def _dupe(meta: Rule, snap: object) -> list:  # type: ignore[type-arg]
            return []
