# Architecture

netdrift is a small, layered Python package with no runtime dependency beyond PyYAML (SSH collection and the figure
are optional extras).

```
config files / SSH ──▶ sources ──▶ Snapshot ──▶ engine ──▶ rules      ──▶ Finding ──▶ report
                       (detect,                 (check)    (compliance)              (text/json/md)
                        normalise)              (drift)  ──────────────▶ Drift   ──▶ report
                                                (Store)  ──▶ git backup/history
```

## Layers

- **`sources`** — read a file or a directory, detect the vendor from characteristic lines, and strip the volatile
  lines (timestamps, byte counts, commit markers) so diffs and the store are stable. Produces a `Snapshot` holding
  both the normalised text and the original raw text.
- **`model`** — the dataclasses shared everywhere: `Snapshot`, `Rule` (metadata), `Finding`, `Drift`, plus the
  severity ordering.
- **`rules`** — one module per vendor family (`cisco` covers Cisco IOS and Arista EOS, `juniper`, `mikrotik`). A
  `@rule(...)` decorator registers each detector with its metadata; `all_rules()` returns them sorted. A detector
  receives its own rule metadata and a snapshot and returns a `Finding` per violation.
- **`engine`** — `check()` runs the applicable rules over snapshots (with `--only` / `--skip` / `--min-severity`
  filters and vendor scoping); `drift()` diffs two snapshots over their normalised text; `Store` is a git-backed
  backup directory giving history, `text_at` and `drift_since` for free.
- **`report`** — renders findings, a drift and the rule catalogue as text, JSON or markdown.
- **`collect`** (optional) — pulls a running-config over SSH with paramiko.
- **`measure`** — scores the policy against the labelled samples and the trap, runs the drift self-test, and writes
  `docs/results`.
- **`cli`** — `backup`, `check`, `drift`, `collect`, `policy`, `measure`.

## Why git for the store

A backup store is exactly what version control is for: each `netdrift backup` writes `<device>.conf` and commits, so
every device gets a full, diffable history with timestamps, and `drift --store --device d --from <ref>` is just a
`git show` plus the same normalisation the live diff uses. No database, no bespoke format.

## Adding a vendor or a rule

A new rule is a decorated function in the right vendor module; a new vendor needs detection markers and volatile-line
patterns in `sources`, plus its rule module. The trap set (`bench/make_trap.py`) and the sample labels keep both
honest. See [CONTRIBUTING.md](../CONTRIBUTING.md).
