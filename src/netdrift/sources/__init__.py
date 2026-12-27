"""Reading device configs: detect the vendor, strip the volatile lines, and load a file or a directory."""

from __future__ import annotations

import re
from pathlib import Path

from netdrift.model import ARISTA_EOS, CISCO_IOS, JUNIPER, MIKROTIK, UNKNOWN, Snapshot

CONFIG_SUFFIXES = (".conf", ".cfg", ".txt", ".config", ".rsc")

# Markers that point at a vendor. Each hit adds to that vendor's score; the highest score wins.
_MARKERS: dict[str, tuple[re.Pattern[str], ...]] = {
    MIKROTIK: (
        re.compile(r"^/(interface|ip|system|routing|firewall|user)\b", re.M),
        re.compile(r"^\s*(add|set) .*=", re.M),
        re.compile(r"by RouterOS", re.M),
    ),
    JUNIPER: (
        re.compile(r"^set \S+ ", re.M),
        re.compile(r"^system \{", re.M),
        re.compile(r"^## Last commit:", re.M),
        re.compile(r";\s*$", re.M),
    ),
    ARISTA_EOS: (
        re.compile(r"^management api http-commands", re.M),
        re.compile(r"^! device:", re.M),
        re.compile(r"\bEOS\b"),
        re.compile(r"^daemon TerminAttr", re.M),
        re.compile(r"^transceiver qsfp", re.M),
    ),
    CISCO_IOS: (
        re.compile(r"^version \d", re.M),
        re.compile(r"^service password-encryption", re.M),
        re.compile(r"^interface (GigabitEthernet|FastEthernet|Loopback)", re.M),
        re.compile(r"^line vty \d", re.M),
        re.compile(r"^enable secret\b", re.M),
    ),
}

# Lines that change on their own (timestamps, byte counts, commit markers) and must not show up as drift.
_VOLATILE: dict[str, tuple[re.Pattern[str], ...]] = {
    CISCO_IOS: (
        re.compile(r"^! Last configuration change"),
        re.compile(r"^! NVRAM config last updated"),
        re.compile(r"^Current configuration : \d+ bytes"),
        re.compile(r"^Building configuration"),
        re.compile(r"^ntp clock-period "),
        re.compile(r"^! Time:"),
    ),
    ARISTA_EOS: (
        re.compile(r"^! Last configuration change"),
        re.compile(r"^! device:"),
        re.compile(r"^! boot system "),
    ),
    JUNIPER: (
        re.compile(r"^## Last commit:"),
        re.compile(r"^## Image name:"),
    ),
    MIKROTIK: (
        re.compile(r"^# \S.* by RouterOS"),
        re.compile(r"^# software id = "),
        re.compile(r"^# model = "),
        re.compile(r"^# serial number = "),
    ),
}
# Cisco and Arista share the comment style; apply both their volatile sets to each.
_VOLATILE[ARISTA_EOS] = _VOLATILE[ARISTA_EOS] + _VOLATILE[CISCO_IOS]


def detect_vendor(text: str) -> str:
    """Guess the vendor from characteristic lines; return UNKNOWN when nothing matches."""
    scores = {vendor: sum(len(p.findall(text)) for p in pats) for vendor, pats in _MARKERS.items()}
    best = max(scores, key=lambda v: scores[v])
    return best if scores[best] else UNKNOWN


def normalize(text: str, vendor: str) -> str:
    """Drop the volatile lines for this vendor and strip trailing whitespace, so diffs show real changes only."""
    volatile = _VOLATILE.get(vendor, ())
    out: list[str] = []
    for line in text.splitlines():
        line = line.rstrip()
        if any(p.search(line) for p in volatile):
            continue
        out.append(line)
    # collapse a trailing run of blank lines
    while out and not out[-1]:
        out.pop()
    return "\n".join(out) + "\n" if out else ""


def from_text(text: str, device: str, path: str = "", taken_at: str = "") -> Snapshot:
    vendor = detect_vendor(text)
    return Snapshot(device=device, vendor=vendor, text=normalize(text, vendor), raw=text, path=path, taken_at=taken_at)


def load(path: str | Path) -> Snapshot:
    """Load one config file into a Snapshot; the device name is the file stem."""
    p = Path(path)
    return from_text(p.read_text(encoding="utf-8", errors="replace"), device=p.stem, path=str(p))


def read_dir(path: str | Path) -> list[Snapshot]:
    """Load every config file under a directory (recursively), sorted by device name."""
    root = Path(path)
    files = sorted(f for f in root.rglob("*") if f.is_file() and f.suffix.lower() in CONFIG_SUFFIXES)
    return [load(f) for f in files]
