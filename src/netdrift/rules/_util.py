"""Small helpers shared by the rule modules: searching a snapshot's lines and building a Finding."""

from __future__ import annotations

import re

from netdrift.model import Finding, Rule, Snapshot


def matches(snap: Snapshot, pattern: re.Pattern[str]) -> list[tuple[int, str]]:
    """Every (1-based line number, line) in the snapshot whose line matches the pattern."""
    return [(i, line) for i, line in enumerate(snap.lines, 1) if pattern.search(line)]


def first(snap: Snapshot, pattern: re.Pattern[str]) -> tuple[int, str] | None:
    for i, line in enumerate(snap.lines, 1):
        if pattern.search(line):
            return (i, line)
    return None


def has(snap: Snapshot, pattern: re.Pattern[str]) -> bool:
    return any(pattern.search(line) for line in snap.lines)


def violation(meta: Rule, snap: Snapshot, message: str, hit: tuple[int, str] | None = None) -> Finding:
    """Build a Finding for `snap` failing `meta`, carrying the evidence line when there is one."""
    line_no, evidence = (hit[0], hit[1].strip()) if hit else (None, "")
    return Finding(
        rule_id=meta.id,
        device=snap.device,
        vendor=snap.vendor,
        severity=meta.severity,
        message=message,
        evidence=evidence,
        line_no=line_no,
    )
