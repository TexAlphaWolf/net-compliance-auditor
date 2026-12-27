"""The small data model shared across netdrift: a device's config snapshot, a compliance rule and a finding."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

# Vendors netdrift understands. "unknown" is used when detection fails; rules that target a vendor skip it.
CISCO_IOS = "cisco-ios"
JUNIPER = "juniper"
ARISTA_EOS = "arista-eos"
MIKROTIK = "mikrotik"
UNKNOWN = "unknown"
VENDORS = (CISCO_IOS, JUNIPER, ARISTA_EOS, MIKROTIK)

# Ordered worst-first for sorting and the --min-severity gate.
SEVERITIES = ("critical", "high", "medium", "low", "info")
_SEV_RANK = {s: i for i, s in enumerate(SEVERITIES)}


def severity_rank(severity: str) -> int:
    """A smaller number is a worse severity, so findings sort worst-first."""
    return _SEV_RANK.get(severity, len(SEVERITIES))


@dataclass(slots=True)
class Snapshot:
    """One device configuration at one point in time, with its volatile lines already normalised away."""

    device: str
    vendor: str
    text: str  # the normalised text (what diffs and the store see)
    raw: str  # the original text, exactly as collected
    path: str = ""
    taken_at: str = ""  # ISO 8601, when known

    @property
    def lines(self) -> list[str]:
        return self.text.splitlines()


@dataclass(frozen=True, slots=True)
class Rule:
    """A compliance check: metadata plus the vendors it applies to. The logic lives in a registered function."""

    id: str
    title: str
    severity: str
    vendors: tuple[str, ...]
    rationale: str
    fix: str

    def __post_init__(self) -> None:
        if self.severity not in SEVERITIES:
            raise ValueError(f"{self.id}: bad severity {self.severity!r}")
        for v in self.vendors:
            if v not in VENDORS:
                raise ValueError(f"{self.id}: unknown vendor {v!r}")


@dataclass(slots=True)
class Finding:
    """A rule that a device fails, with the evidence line that shows it (or the absence that triggered it)."""

    rule_id: str
    device: str
    vendor: str
    severity: str
    message: str
    evidence: str = ""
    line_no: int | None = None

    @property
    def key(self) -> tuple[str, str]:
        return (self.device, self.rule_id)


# A detector sees its own rule metadata and one snapshot, and yields a Finding for each violation
# (an empty list if the device is compliant with that rule).
Detector = Callable[["Rule", Snapshot], list[Finding]]


@dataclass(slots=True)
class DriftLine:
    """One line that changed between two snapshots of the same device."""

    change: str  # "+" added, "-" removed
    text: str


@dataclass(slots=True)
class Drift:
    """The difference between two snapshots of one device, over the normalised (volatile-free) text."""

    device: str
    before: str = ""  # the label/time of the older snapshot
    after: str = ""
    lines: list[DriftLine] = field(default_factory=list)

    @property
    def changed(self) -> bool:
        return bool(self.lines)

    @property
    def added(self) -> int:
        return sum(1 for ln in self.lines if ln.change == "+")

    @property
    def removed(self) -> int:
        return sum(1 for ln in self.lines if ln.change == "-")
