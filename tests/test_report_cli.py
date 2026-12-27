"""Report renderers and the command-line interface."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from netdrift import cli, engine, report, sources
from netdrift.cli import main
from netdrift.model import Drift, DriftLine


def _findings(cisco_messy: str) -> list:
    return engine.check([sources.from_text(cisco_messy, device="r1")])


def test_findings_formats(cisco_messy: str) -> None:
    f = _findings(cisco_messy)
    text = report.render_findings(f, "text")
    assert "NDC001" in text and "findings on" in text
    data = json.loads(report.render_findings(f, "json"))
    assert data["summary"]["total"] == len(f) and data["findings"]
    md = report.render_findings(f, "markdown")
    assert md.startswith("# Compliance") and "| Severity |" in md


def test_findings_empty() -> None:
    assert "no compliance findings" in report.render_findings([], "text")
    assert "No findings" in report.render_findings([], "markdown")
    assert json.loads(report.render_findings([], "json"))["summary"]["total"] == 0


def test_drift_formats() -> None:
    d = Drift(device="r", before="a", after="b", lines=[DriftLine("+", "x"), DriftLine("-", "y")])
    assert "1 added, 1 removed" in report.render_drift(d, "text")
    assert json.loads(report.render_drift(d, "json"))["added"] == 1
    assert report.render_drift(d, "markdown").startswith("```diff")
    assert "no drift" in report.render_drift(Drift(device="r"), "text")


def test_catalogue_formats() -> None:
    assert "rules" in report.catalogue("text")
    assert json.loads(report.catalogue("json"))[0]["id"]
    assert report.catalogue("markdown").startswith("# Rules")


def test_cli_policy(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["policy"]) == 0
    assert "rules" in capsys.readouterr().out


def test_cli_check_exit_codes(tmp_path: Path, cisco_messy: str, cisco_clean: str) -> None:
    messy = tmp_path / "messy.conf"
    messy.write_text(cisco_messy, encoding="utf-8")
    clean = tmp_path / "clean.conf"
    clean.write_text(cisco_clean, encoding="utf-8")
    assert main(["check", str(messy), "--fail-on", "critical"]) == 1
    assert main(["check", str(clean), "--fail-on", "info"]) == 0
    assert main(["check", str(messy), "--fail-on", "none"]) == 0
    assert main(["check", str(tmp_path / "missing.conf")]) == 2


def test_cli_check_writes_file(tmp_path: Path, cisco_messy: str) -> None:
    conf = tmp_path / "r.conf"
    conf.write_text(cisco_messy, encoding="utf-8")
    out = tmp_path / "report.json"
    main(["check", str(conf), "-f", "json", "-o", str(out), "--fail-on", "none"])
    assert json.loads(out.read_text(encoding="utf-8"))["findings"]


def test_cli_backup_and_drift(tmp_path: Path, cisco_messy: str) -> None:
    confdir = tmp_path / "configs"
    confdir.mkdir()
    (confdir / "r.conf").write_text(cisco_messy, encoding="utf-8")
    store = tmp_path / "store"
    assert main(["backup", str(confdir), "--store", str(store)]) == 0
    assert main(["backup", str(tmp_path / "empty"), "--store", str(store)]) == 2

    # two-file drift
    before = tmp_path / "before.conf"
    after = tmp_path / "after.conf"
    before.write_text("hostname r\nntp server 10.0.0.1\n", encoding="utf-8")
    after.write_text("hostname r\nntp server 10.0.0.2\n", encoding="utf-8")
    assert main(["drift", str(before), str(after)]) == 0
    assert main(["drift", str(before), str(after), "--fail-on-drift"]) == 1
    assert main(["drift", str(before)]) == 2  # needs two files
    assert main(["drift", str(before), str(tmp_path / "nope.conf")]) == 2


def test_cli_drift_store(tmp_path: Path) -> None:
    store = engine.Store(tmp_path / "s")
    store.backup([sources.from_text("hostname r\nntp server 10.0.0.1\n", device="r")])
    store.backup([sources.from_text("hostname r\nntp server 10.0.0.2\n", device="r")])
    old = store.versions("r")[-1][0]
    assert main(["drift", "--store", str(tmp_path / "s"), "--device", "r", "--from", old]) == 0
    assert main(["drift", "--store", str(tmp_path / "s")]) == 2  # missing --device/--from


def test_cli_collect_monkeypatched(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    canned = "version 15.2\nhostname pulled\ninterface GigabitEthernet0/0\nline vty 0 4\n transport input telnet\n"
    monkeypatch.setattr("netdrift.collect.fetch", lambda *a, **k: canned)
    out = tmp_path / "pulled.conf"
    assert main(["collect", "10.0.0.1", "--user", "admin", "--out", str(out)]) == 0
    assert "pulled" in out.read_text(encoding="utf-8")
    store = tmp_path / "store"
    assert main(["collect", "10.0.0.1", "--user", "admin", "--device", "sw", "--store", str(store)]) == 0
    assert (store / "sw.conf").exists()


def test_cli_measure(tmp_path: Path) -> None:
    out = tmp_path / "res"
    assert main(["measure", "--out", str(out), "--no-figure"]) == 0
    assert (out / "measure.json").exists() and (out / "measure.md").exists()


def test_emit_stdout(capsys: pytest.CaptureFixture[str]) -> None:
    cli._emit("hello\n", None)
    assert capsys.readouterr().out == "hello\n"
