"""Rendering: compliance findings, a drift, and the rule catalogue, each as text, JSON or markdown."""

from __future__ import annotations

import json
from collections import Counter

from netdrift import __version__
from netdrift.model import SEVERITIES, Drift, Finding, Rule, severity_rank
from netdrift.rules import all_rules

FORMATS = ("text", "json", "markdown")


def _summary(findings: list[Finding]) -> dict[str, int]:
    by_sev = Counter(f.severity for f in findings)
    out = {"total": len(findings), "devices": len({f.device for f in findings})}
    out.update({s: by_sev.get(s, 0) for s in SEVERITIES if by_sev.get(s)})
    return out


def findings_text(findings: list[Finding]) -> str:
    if not findings:
        return "no compliance findings\n"
    lines: list[str] = []
    for f in findings:
        where = f" (line {f.line_no})" if f.line_no else ""
        lines.append(f"{f.severity.upper():<8} {f.rule_id}  {f.device} [{f.vendor}]  {f.message}{where}")
        if f.evidence:
            lines.append(f"    {f.evidence}")
    s = _summary(findings)
    tail = ", ".join(f"{s[k]} {k}" for k in SEVERITIES if s.get(k))
    lines.append(f"{s['total']} findings on {s['devices']} device(s): {tail}")
    return "\n".join(lines) + "\n"


def findings_json(findings: list[Finding]) -> str:
    payload = {
        "tool": f"netdrift {__version__}",
        "summary": _summary(findings),
        "findings": [
            {
                "rule": f.rule_id,
                "device": f.device,
                "vendor": f.vendor,
                "severity": f.severity,
                "message": f.message,
                "evidence": f.evidence,
                "line": f.line_no,
            }
            for f in findings
        ],
    }
    return json.dumps(payload, indent=2) + "\n"


def findings_markdown(findings: list[Finding]) -> str:
    if not findings:
        return "# Compliance\n\nNo findings.\n"
    out = ["# Compliance", "", "| Severity | Rule | Device | Vendor | Finding | Line |", "|---|---|---|---|---|---|"]
    for f in findings:
        out.append(f"| {f.severity} | {f.rule_id} | {f.device} | {f.vendor} | {f.message} | {f.line_no or ''} |")
    return "\n".join(out) + "\n"


def render_findings(findings: list[Finding], fmt: str) -> str:
    return {"text": findings_text, "json": findings_json, "markdown": findings_markdown}[fmt](findings)


def drift_text(drift: Drift) -> str:
    if not drift.changed:
        return f"{drift.device}: no drift between {drift.before} and {drift.after}\n"
    head = f"{drift.device}: {drift.added} added, {drift.removed} removed ({drift.before} -> {drift.after})"
    body = [f"{ln.change} {ln.text}" for ln in drift.lines]
    return head + "\n" + "\n".join(body) + "\n"


def drift_json(drift: Drift) -> str:
    return (
        json.dumps(
            {
                "device": drift.device,
                "before": drift.before,
                "after": drift.after,
                "added": drift.added,
                "removed": drift.removed,
                "changes": [{"change": ln.change, "text": ln.text} for ln in drift.lines],
            },
            indent=2,
        )
        + "\n"
    )


def render_drift(drift: Drift, fmt: str) -> str:
    if fmt == "json":
        return drift_json(drift)
    # markdown falls back to the readable text form, inside a fenced block for markdown targets
    body = drift_text(drift)
    return f"```diff\n{body}```\n" if fmt == "markdown" else body


def _rules_sorted() -> list[Rule]:
    return sorted((meta for meta, _ in all_rules()), key=lambda r: (severity_rank(r.severity), r.id))


def catalogue(fmt: str) -> str:
    """The rule catalogue (used for docs/rules.md and the `policy` command)."""
    rules = _rules_sorted()
    if fmt == "json":
        return (
            json.dumps(
                [
                    {
                        "id": r.id,
                        "title": r.title,
                        "severity": r.severity,
                        "vendors": list(r.vendors),
                        "rationale": r.rationale,
                        "fix": r.fix,
                    }
                    for r in rules
                ],
                indent=2,
            )
            + "\n"
        )
    if fmt == "markdown":
        out = [
            "# Rules",
            "",
            f"{len(rules)} compliance rules. Each runs only on the vendors it applies to.",
            "",
            "| Rule | Severity | Vendors | Title |",
            "|---|---|---|---|",
        ]
        out += [f"| {r.id} | {r.severity} | {', '.join(r.vendors)} | {r.title} |" for r in rules]
        out.append("")
        for r in rules:
            out += [
                f"## {r.id} — {r.title}",
                "",
                f"- **Severity:** {r.severity}",
                f"- **Vendors:** {', '.join(r.vendors)}",
                f"- **Why:** {r.rationale}",
                f"- **Fix:** {r.fix}",
                "",
            ]
        return "\n".join(out) + "\n"
    # text
    lines = [f"{len(rules)} rules"]
    for r in rules:
        lines.append(f"{r.severity.upper():<8} {r.id}  [{', '.join(r.vendors)}]  {r.title}")
    return "\n".join(lines) + "\n"
