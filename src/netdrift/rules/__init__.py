"""The compliance rule registry: @rule registers a detector with its metadata, all_rules() returns them sorted."""

from __future__ import annotations

from collections.abc import Callable

from netdrift.model import Detector, Rule

REGISTRY: dict[str, tuple[Rule, Detector]] = {}


def rule(
    id: str,
    title: str,
    severity: str,
    vendors: tuple[str, ...],
    rationale: str,
    fix: str,
) -> Callable[[Detector], Detector]:
    """Register a detector function under its rule metadata."""

    def wrap(fn: Detector) -> Detector:
        meta = Rule(id=id, title=title, severity=severity, vendors=vendors, rationale=rationale, fix=fix)
        if id in REGISTRY:
            raise ValueError(f"duplicate rule id {id}")
        REGISTRY[id] = (meta, fn)
        return fn

    return wrap


def all_rules() -> list[tuple[Rule, Detector]]:
    """Import the rule modules and return every rule, sorted by id."""
    from netdrift.rules import cisco, juniper, mikrotik  # noqa: F401 - imported for their @rule side effects

    return [REGISTRY[k] for k in sorted(REGISTRY)]
