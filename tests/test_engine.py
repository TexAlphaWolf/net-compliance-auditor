"""The engine: compliance checking, filters, drift, and the git-backed store."""

from __future__ import annotations

from pathlib import Path

from netdrift import engine, sources


def test_check_messy_vs_clean(cisco_messy: str, cisco_clean: str) -> None:
    messy = sources.from_text(cisco_messy, device="r1")
    clean = sources.from_text(cisco_clean, device="r2")
    rules_messy = {f.rule_id for f in engine.check([messy])}
    assert {"NDC001", "NDC003", "NDC010"} <= rules_messy
    assert engine.check([clean]) == []


def test_check_only_and_skip(cisco_messy: str) -> None:
    snap = sources.from_text(cisco_messy, device="r1")
    only = {f.rule_id for f in engine.check([snap], only={"NDC001"})}
    assert only == {"NDC001"}
    skipped = {f.rule_id for f in engine.check([snap], skip={"NDC001"})}
    assert "NDC001" not in skipped


def test_check_min_severity(cisco_messy: str) -> None:
    snap = sources.from_text(cisco_messy, device="r1")
    sev = {f.severity for f in engine.check([snap], min_severity="high")}
    assert sev <= {"critical", "high"}


def test_check_sorted_worst_first(cisco_messy: str) -> None:
    snap = sources.from_text(cisco_messy, device="r1")
    findings = engine.check([snap])
    from netdrift.model import severity_rank

    ranks = [severity_rank(f.severity) for f in findings]
    assert ranks == sorted(ranks)


def test_vendor_applicability() -> None:
    # a juniper config must not trigger cisco rules
    jun = sources.from_text("set system host-name j\nset system services telnet\n", device="j")
    assert all(f.rule_id.startswith("NDJ") for f in engine.check([jun]))


def test_drift_changed_and_unchanged() -> None:
    a = sources.from_text("hostname r\nntp server 10.0.0.1\n", device="r")
    b = sources.from_text("hostname r\nntp server 10.0.0.2\n", device="r")
    d = engine.drift(a, b)
    assert d.changed and d.added == 1 and d.removed == 1
    same = engine.drift(a, a)
    assert not same.changed


def test_drift_ignores_volatile() -> None:
    base = "version 15.2\nhostname r\ninterface GigabitEthernet0/0\nline vty 0 4\n"
    a = sources.from_text(f"! Last configuration change at 01:00\n{base}", device="r")
    b = sources.from_text(f"! Last configuration change at 09:00\n{base}", device="r")
    assert a.vendor == "cisco-ios"
    assert not engine.drift(a, b).changed


def test_store_backup_versions_and_drift(tmp_path: Path) -> None:
    store = engine.Store(tmp_path / "store")
    s1 = sources.from_text("hostname r\nntp server 10.0.0.1\n", device="r")
    changed = store.backup([s1])
    assert changed == ["r"]
    # no change on a second identical backup
    assert store.backup([s1]) == []
    s2 = sources.from_text("hostname r\nntp server 10.0.0.2\n", device="r")
    assert store.backup([s2], message="rotate ntp") == ["r"]

    assert store.devices() == ["r"]
    versions = store.versions("r")
    assert len(versions) == 2
    oldest = versions[-1][0]
    assert "ntp server 10.0.0.1" in store.text_at("r", oldest)
    drift = store.drift_since("r", oldest, "HEAD")
    assert drift.added == 1 and drift.removed == 1


def test_store_reopen_existing(tmp_path: Path) -> None:
    engine.Store(tmp_path / "s").backup([sources.from_text("hostname a\n", device="a")])
    reopened = engine.Store(tmp_path / "s")  # .git already exists
    assert reopened.devices() == ["a"]
