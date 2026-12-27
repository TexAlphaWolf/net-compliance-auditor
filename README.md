# net-compliance-auditor

**netdrift** audits network device configurations against a compliance policy, and tracks how they drift over time —
for Cisco IOS, Arista EOS, Juniper JunOS and MikroTik RouterOS, in one tool.

It answers the three questions a network team asks about its running-configs:

- **Is it compliant?** Check each config against **17 rules** mapped to concrete hardening failures — telnet, SNMP
  default communities, missing `enable secret`, cleartext HTTP management, weak SSH, and more — each scoped to the
  vendors whose syntax it applies to.
- **What changed?** Diff any two snapshots at the line level, ignoring the volatile noise (timestamps, byte counts,
  commit markers) so only real changes show up as drift.
- **Where is the history?** Snapshot every device into a git-backed store, so each backup is a commit with full
  history, and any two versions are one diff apart.

It is read-only against the network (an SSH `show running-config`), needs no controller or agent, and runs the same
from the command line, a container, or CI.

## Results

From `netdrift measure` ([docs/results/measure.md](docs/results/measure.md),
[measure.json](docs/results/measure.json); reproduce with `tools/run_real.ps1`):

- **Labelled sample configs.** Real-format configs for all four vendors with deliberately planted issues (and clean
  devices that must stay silent): **precision 100%**, **recall 100%** at the (device, rule) level — **10 of 10**
  planted issues found, **0 false positives**.
- **Regression trap.** A positive and a negative case for every rule, each checked with only that rule enabled:
  **recall 100% (17/17)**, **0 false alarms** on the 17 negatives — every rule fires on what it should and stays
  silent on the look-alike.
- **Drift self-test.** A before/after pair where one real line changes and a volatile timestamp line also changes:
  the real change is caught, the volatile line is ignored.
- **Live lab.** A containerised SSH "device" serves a running-config; netdrift collects it **over real SSH** and
  flags its planted issues — the collector and the checker proven end to end.

![measurement](docs/results/measure.png)

## Quick start

```bash
pip install .

# check a directory of configs against the policy
netdrift check ./configs

# back up configs into a git-backed store, then see what changed since last time
netdrift backup ./configs --store ./backups
netdrift drift --store ./backups --device core-sw01 --from HEAD~1

# diff two files directly, ignoring volatile lines
netdrift drift old.conf new.conf

# pull a running-config over SSH (needs the 'collect' extra: pip install '.[collect]')
netdrift collect 10.0.0.1 --user netops --command "show running-config" --store ./backups

# list the rules
netdrift policy
```

`check` exits non-zero when a finding is at least as severe as `--fail-on` (default `high`), so it drops straight
into a pipeline:

```bash
netdrift check ./configs --fail-on high -f json -o compliance.json
```

### With Docker

```bash
docker build -t netdrift .
docker run --rm -v "$PWD/configs:/work:ro" netdrift check /work
```

## Rules

17 rules across four vendors, each with a severity, the vendors it applies to, why it matters and how to fix it —
see [docs/rules.md](docs/rules.md) or run `netdrift policy -f markdown`. Highlights:

| Rule | Severity | Vendors | What it catches |
|---|---|---|---|
| NDC001 / NDJ001 / NDM001 | critical | Cisco / Juniper / MikroTik | telnet or other cleartext management enabled |
| NDC003 / NDJ003 / NDM002 | critical/high | all | default SNMP community (`public`/`private`) |
| NDC004 | high | Cisco / Arista | SNMP community with write access |
| NDC005 | high | Cisco | no `enable secret` (plaintext enable password) |
| NDC010 | medium | Cisco | cleartext HTTP management server enabled |

## How it works

Each config is read, its vendor detected from characteristic lines, and its volatile lines stripped so diffs and the
store stay stable. Rules are small, declarative checks that run only on the vendors they apply to. The backup store is
an ordinary git repository, so history, diffs and blame come for free. See
[docs/architecture.md](docs/architecture.md) and [docs/method.md](docs/method.md).

CI runs the same on Python 3.11–3.14, on Linux and Windows; **stands up a containerised SSH device, collects its
config over SSH and checks it**; runs the rule set against the labelled samples and the trap; and runs the Docker
image end to end. See [CONTRIBUTING.md](CONTRIBUTING.md) to add a rule, and [docs/limitations.md](docs/limitations.md)
for scope.

## License

MIT — see [LICENSE](LICENSE).
