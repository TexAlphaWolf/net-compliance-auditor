"""Measure netdrift: precision/recall on labelled sample configs, recall on the trap set, and a drift self-test."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from netdrift import __version__, engine, sources
from netdrift.model import severity_rank
from netdrift.rules import all_rules

# A before/after pair for the drift self-test: one real line added, one removed, and a volatile line changed that
# must NOT show up as drift.
_DRIFT_BEFORE = """! Last configuration change at 09:00:00 UTC Mon Dec 1 2026
version 15.2
hostname edge
ntp server 10.0.0.1
logging host 10.0.0.9
"""
_DRIFT_AFTER = """! Last configuration change at 11:30:00 UTC Tue Dec 2 2026
version 15.2
hostname edge
ntp server 10.0.0.2
logging host 10.0.0.9
"""


def samples(samples_dir: Path) -> dict[str, Any]:
    """Score the policy against the labelled sample configs at the (device, rule) level."""
    labels: dict[str, list[str]] = json.loads((samples_dir / "labels.json").read_text(encoding="utf-8"))["labels"]
    snaps = sources.read_dir(samples_dir)
    fired: dict[str, set[str]] = defaultdict(set)
    for f in engine.check(snaps):
        fired[f.device].add(f.rule_id)

    tp = fp = fn = 0
    by_device = []
    for device in sorted(labels):
        labeled = set(labels[device])
        got = fired.get(device, set())
        d_tp, d_fp, d_fn = len(labeled & got), len(got - labeled), len(labeled - got)
        tp, fp, fn = tp + d_tp, fp + d_fp, fn + d_fn
        vendor = next((s.vendor for s in snaps if s.device == device), "unknown")
        by_device.append(
            {
                "device": device,
                "vendor": vendor,
                "issues": len(labeled),
                "detected": d_tp,
                "false_positives": d_fp,
                "missed": d_fn,
            }
        )
    precision = tp / (tp + fp) if (tp + fp) else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 1.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {
        "devices": len(labels),
        "issues": tp + fn,
        "detected": tp,
        "false_positives": fp,
        "missed": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "proven_rules": sorted({r for rules in fired.values() for r in rules}),
        "by_device": by_device,
    }


def trap(trap_dir: Path) -> dict[str, Any]:
    """Run each trap case with only its target rule enabled; measure recall and false alarms."""
    expected: dict[str, dict[str, Any]] = json.loads((trap_dir / "expected.json").read_text(encoding="utf-8"))
    positives = found = negatives = false_alarms = 0
    proven: set[str] = set()
    for name, info in expected.items():
        rule_id = info["rule"]
        snap = sources.load(trap_dir / f"{name}.conf")
        fired = rule_id in {f.rule_id for f in engine.check([snap], only={rule_id})}
        if info["expect"]:
            positives += 1
            if fired:
                found += 1
                proven.add(rule_id)
        else:
            negatives += 1
            if fired:
                false_alarms += 1
    return {
        "cases": len(expected),
        "positives": positives,
        "found": found,
        "recall": round(found / positives, 4) if positives else 1.0,
        "negatives": negatives,
        "false_alarms": false_alarms,
        "proven_rules": sorted(proven),
    }


def drift_selftest() -> dict[str, Any]:
    """Diff a known before/after pair and confirm the volatile line is ignored and the real change is caught."""
    before = sources.from_text(_DRIFT_BEFORE, device="edge")
    after = sources.from_text(_DRIFT_AFTER, device="edge")
    d = engine.drift(before, after)
    texts = [ln.text for ln in d.lines]
    volatile_ignored = not any("Last configuration change" in t for t in texts)
    caught = any("ntp server 10.0.0.2" in t for t in texts) and any("ntp server 10.0.0.1" in t for t in texts)
    return {
        "added": d.added,
        "removed": d.removed,
        "volatile_ignored": volatile_ignored,
        "real_change_caught": caught,
        "ok": volatile_ignored and caught and d.added == 1 and d.removed == 1,
    }


def _rule_rows() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for meta, _ in all_rules():
        rows.append({"id": meta.id, "severity": meta.severity, "vendors": list(meta.vendors)})
    rows.sort(key=lambda r: (severity_rank(r["severity"]), r["id"]))
    return rows


def measure(samples_dir: Path, trap_dir: Path) -> dict[str, Any]:
    rules = [meta for meta, _ in all_rules()]
    by_vendor: dict[str, int] = defaultdict(int)
    for r in rules:
        for v in r.vendors:
            by_vendor[v] += 1
    return {
        "netdrift": __version__,
        "rules": {"total": len(rules), "by_vendor": dict(sorted(by_vendor.items()))},
        "samples": samples(samples_dir),
        "trap": trap(trap_dir),
        "drift": drift_selftest(),
        "rule_rows": _rule_rows(),
    }


def headline(data: dict[str, Any]) -> str:
    s, t, d = data["samples"], data["trap"], data["drift"]
    return (
        f"samples: precision {s['precision'] * 100:.1f}%, recall {s['recall'] * 100:.1f}% "
        f"({s['detected']}/{s['issues']} issues, {s['false_positives']} false positives); "
        f"trap recall {t['recall'] * 100:.1f}% ({t['found']}/{t['positives']}), {t['false_alarms']} false alarms; "
        f"drift self-test {'ok' if d['ok'] else 'FAILED'}"
    )


def to_markdown(data: dict[str, Any]) -> str:
    s, t, d = data["samples"], data["trap"], data["drift"]
    proven_s, proven_t = set(s["proven_rules"]), set(t["proven_rules"])
    out = [
        "# Measurement",
        "",
        f"netdrift {data['netdrift']}. {data['rules']['total']} compliance rules across "
        f"{len(data['rules']['by_vendor'])} vendors.",
        "",
        "## Labelled sample configs (ground truth)",
        "",
        f"Real-format configs for four vendors with deliberately planted issues (and clean devices). "
        f"**Precision {s['precision'] * 100:.1f}%**, **recall {s['recall'] * 100:.1f}%** at the (device, rule) "
        f"level: {s['detected']} of {s['issues']} planted issues found, {s['false_positives']} false positives, "
        f"{s['missed']} missed.",
        "",
        "| Device | Vendor | Issues | Detected | False positives | Missed |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for r in s["by_device"]:
        out.append(
            f"| {r['device']} | {r['vendor']} | {r['issues']} | {r['detected']} | "
            f"{r['false_positives']} | {r['missed']} |"
        )
    out += [
        "",
        "## Trap set (regression)",
        "",
        f"A positive and a negative case for every rule, checked with only that rule enabled. "
        f"Recall **{t['recall'] * 100:.1f}%** ({t['found']}/{t['positives']}), **{t['false_alarms']}** false alarms "
        f"on {t['negatives']} negatives.",
        "",
        "## Drift self-test",
        "",
        f"A before/after pair where one line changes and a volatile timestamp line also changes: "
        f"{d['added']} added, {d['removed']} removed, volatile line ignored: "
        f"{'yes' if d['volatile_ignored'] else 'no'}.",
        "",
        "## Rules",
        "",
        "| Rule | Severity | Vendors | Samples | Trap |",
        "|---|---|---|:--:|:--:|",
    ]
    for r in data["rule_rows"]:
        out.append(
            f"| {r['id']} | {r['severity']} | {', '.join(r['vendors'])} | "
            f"{'✓' if r['id'] in proven_s else ''} | {'✓' if r['id'] in proven_t else ''} |"
        )
    return "\n".join(out) + "\n"


def figure(data: dict[str, Any], path: Path) -> None:
    """A two-panel summary figure: detection scores, and rule coverage by vendor."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    s, t = data["samples"], data["trap"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))

    metrics = ["sample\nprecision", "sample\nrecall", "trap\nrecall"]
    values = [s["precision"] * 100, s["recall"] * 100, t["recall"] * 100]
    bars = ax1.bar(metrics, values, color=["#2563eb", "#2563eb", "#16a34a"])
    ax1.set_ylim(0, 105)
    ax1.set_ylabel("%")
    ax1.set_title("Detection")
    for b, v in zip(bars, values, strict=True):
        ax1.text(b.get_x() + b.get_width() / 2, v + 1, f"{v:.0f}%", ha="center", va="bottom", fontsize=9)

    by_vendor = data["rules"]["by_vendor"]
    ax2.barh(list(by_vendor.keys()), list(by_vendor.values()), color="#6366f1")
    ax2.set_xlabel("rules")
    ax2.set_title("Rules by vendor")
    ax2.invert_yaxis()

    fig.suptitle(f"netdrift {data['netdrift']} — {data['rules']['total']} rules", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(path, dpi=120)
    plt.close(fig)


def write(data: dict[str, Any], out_dir: Path, make_figure: bool = True) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "measure.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    (out_dir / "measure.md").write_text(to_markdown(data), encoding="utf-8")
    if make_figure:
        figure(data, out_dir / "measure.png")
