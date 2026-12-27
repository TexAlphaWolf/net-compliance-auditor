"""Vendor detection, volatile-line normalisation, and loading files/directories."""

from __future__ import annotations

from pathlib import Path

from conftest import SAMPLES
from netdrift import sources
from netdrift.model import ARISTA_EOS, CISCO_IOS, JUNIPER, MIKROTIK, UNKNOWN


def test_detect_each_vendor() -> None:
    assert sources.detect_vendor("version 15.2\ninterface GigabitEthernet0/0\nline vty 0 4\n") == CISCO_IOS
    assert sources.detect_vendor("set system host-name x\nset interfaces ge-0/0/0 unit 0\n") == JUNIPER
    assert sources.detect_vendor("# by RouterOS 7.11\n/ip address\nadd address=10.0.0.1/24\n") == MIKROTIK
    arista = "! device: x (EOS-4.28)\nmanagement api http-commands\ntransceiver qsfp default-mode 4x10G\n"
    assert sources.detect_vendor(arista) == ARISTA_EOS


def test_detect_unknown() -> None:
    assert sources.detect_vendor("hello world\nthis is not a config\n") == UNKNOWN


def test_normalize_drops_volatile_cisco() -> None:
    text = "! Last configuration change at 10:00:00\nversion 15.2\nCurrent configuration : 1234 bytes\nhostname r\n"
    out = sources.normalize(text, CISCO_IOS)
    assert "Last configuration change" not in out
    assert "Current configuration" not in out
    assert "version 15.2" in out and "hostname r" in out


def test_normalize_strips_trailing_whitespace_and_blank_tail() -> None:
    out = sources.normalize("hostname r   \n\n\n", CISCO_IOS)
    assert out == "hostname r\n"


def test_normalize_empty() -> None:
    assert sources.normalize("\n\n", CISCO_IOS) == ""


def test_from_text_keeps_raw() -> None:
    snap = sources.from_text("! Last configuration change\nversion 15.2\n", device="r")
    assert "Last configuration change" in snap.raw
    assert "Last configuration change" not in snap.text
    assert snap.lines == ["version 15.2"]


def test_load_and_read_dir() -> None:
    snap = sources.load(SAMPLES / "core-sw01.conf")
    assert snap.device == "core-sw01" and snap.vendor == CISCO_IOS
    snaps = sources.read_dir(SAMPLES)
    assert {s.device for s in snaps} == {
        "core-sw01",
        "core-sw02",
        "dist-rtr01",
        "dist-rtr02",
        "edge-fw01",
        "edge-fw02",
        "mt-rb01",
    }


def test_read_dir_ignores_non_config(tmp_path: Path) -> None:
    (tmp_path / "a.conf").write_text("version 15.2\nhostname a\n", encoding="utf-8")
    (tmp_path / "labels.json").write_text("{}", encoding="utf-8")
    (tmp_path / "notes.md").write_text("# notes", encoding="utf-8")
    snaps = sources.read_dir(tmp_path)
    assert [s.device for s in snaps] == ["a"]
