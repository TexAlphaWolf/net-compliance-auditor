"""The engine: run compliance rules over snapshots, diff two snapshots for drift, and keep a git-backed store."""

from __future__ import annotations

import difflib
import os
import subprocess
from collections.abc import Iterable
from pathlib import Path

from netdrift import sources
from netdrift.model import Drift, DriftLine, Finding, Snapshot, severity_rank
from netdrift.rules import all_rules


def check(
    snapshots: Iterable[Snapshot],
    only: set[str] | None = None,
    skip: set[str] | None = None,
    min_severity: str | None = None,
) -> list[Finding]:
    """Run every applicable rule over every snapshot and return the violations, worst-first."""
    rules = all_rules()
    gate = severity_rank(min_severity) if min_severity else 999
    findings: list[Finding] = []
    for snap in snapshots:
        for meta, detector in rules:
            if only and meta.id not in only:
                continue
            if skip and meta.id in skip:
                continue
            if snap.vendor not in meta.vendors:
                continue
            if severity_rank(meta.severity) > gate:
                continue
            findings.extend(detector(meta, snap))
    findings.sort(key=lambda f: (severity_rank(f.severity), f.device, f.rule_id))
    return findings


def drift(before: Snapshot, after: Snapshot, before_label: str = "before", after_label: str = "after") -> Drift:
    """The line-level difference between two snapshots of one device, over the normalised (volatile-free) text."""
    d = Drift(device=after.device, before=before_label, after=after_label)
    diff = difflib.unified_diff(before.lines, after.lines, lineterm="", n=0)
    for line in diff:
        if line.startswith(("+++", "---", "@@")):
            continue
        if line.startswith("+"):
            d.lines.append(DriftLine("+", line[1:]))
        elif line.startswith("-"):
            d.lines.append(DriftLine("-", line[1:]))
    return d


class Store:
    """A git-backed backup store: each run writes <device>.conf and commits, giving history and diffs for free."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.mkdir(parents=True, exist_ok=True)
        if not (self.path / ".git").exists():
            self._git("init", "-q", "-b", "main")

    def _git(self, *args: str, check: bool = True) -> str:
        # A fixed, non-personal identity so commits are reproducible and need no global git config.
        env = {
            **os.environ,
            "GIT_AUTHOR_NAME": "netdrift",
            "GIT_AUTHOR_EMAIL": "netdrift@localhost",
            "GIT_COMMITTER_NAME": "netdrift",
            "GIT_COMMITTER_EMAIL": "netdrift@localhost",
        }
        r = subprocess.run(
            ["git", "-C", str(self.path), *args],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        if check and r.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)} failed: {r.stderr.strip()}")
        return r.stdout

    def backup(self, snapshots: Iterable[Snapshot], message: str | None = None) -> list[str]:
        """Write each device's raw config and commit. Return the devices whose config changed this run."""
        snaps = list(snapshots)
        before = {s.device: self._text(s.device) for s in snaps}
        for s in snaps:
            (self.path / f"{s.device}.conf").write_text(s.raw, encoding="utf-8")
        changed = [s.device for s in snaps if s.raw != before[s.device]]
        self._git("add", "-A")
        status = self._git("status", "--porcelain")
        if status.strip():
            self._git("commit", "-q", "-m", message or f"backup {len(snaps)} device(s)")
        return changed

    def _text(self, device: str) -> str:
        f = self.path / f"{device}.conf"
        return f.read_text(encoding="utf-8") if f.exists() else ""

    def devices(self) -> list[str]:
        return sorted(p.stem for p in self.path.glob("*.conf"))

    def versions(self, device: str) -> list[tuple[str, str]]:
        """(short commit, ISO time) for each stored version of a device, newest first."""
        out = self._git("log", "--format=%h %cI", "--", f"{device}.conf")
        rows: list[tuple[str, str]] = []
        for line in out.splitlines():
            sha, _, when = line.partition(" ")
            if sha:
                rows.append((sha, when))
        return rows

    def text_at(self, device: str, ref: str) -> str:
        return self._git("show", f"{ref}:{device}.conf")

    def drift_since(self, device: str, old_ref: str, new_ref: str = "HEAD") -> Drift:
        """Drift for one device between two stored versions, comparing the normalised text."""
        before = sources.from_text(self.text_at(device, old_ref), device=device)
        after = sources.from_text(self.text_at(device, new_ref), device=device)
        return drift(before, after, before_label=old_ref, after_label=new_ref)
