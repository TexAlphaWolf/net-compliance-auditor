# Contributing

## Setup

```bash
python -m venv .venv
. .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

## Checks

```bash
ruff check .
ruff format --check .
mypy
pytest --cov
```

All four must pass. CI runs the same on Python 3.11 to 3.14, on Linux and Windows, stands up a containerised SSH
device and collects its config over SSH to check it, runs the rule set against the labelled samples and the trap,
and runs the Docker image end to end.

## Adding a rule

1. Add a decorated detector to the right vendor module in `src/netdrift/rules/` (`cisco.py` covers Cisco IOS and
   Arista EOS, `juniper.py`, `mikrotik.py`). Give it an id, severity, the vendors it applies to, a one-line rationale
   and a fix.
2. Add a positive and a negative case to `bench/make_trap.py` and regenerate the trap: `python bench/make_trap.py`.
3. If it applies to one of the sample devices, update `bench/samples/labels.json` so the ground truth stays exact.
4. Run the checks above and regenerate the catalogue: `netdrift policy -f markdown -o docs/rules.md`.

The trap and the labelled samples will fail if a rule is added without covering it, which is intended.

## Adding a vendor

Add detection markers and volatile-line patterns to `src/netdrift/sources/__init__.py`, create a rule module, and
add sample and trap cases. See `docs/architecture.md`.
