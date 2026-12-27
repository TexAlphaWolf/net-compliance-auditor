# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses semantic versioning.

## [1.0.0] - 2026-12-27

### Added

- First stable release.
- `netdrift` CLI: `backup`, `check`, `drift`, `collect`, `policy`, `measure`.
- Vendor detection and volatile-line normalisation for Cisco IOS, Arista EOS, Juniper JunOS and MikroTik RouterOS.
- 17 compliance rules mapped to concrete hardening failures, each scoped to the vendors it applies to.
- Git-backed backup store with per-device history and version-to-version drift.
- Compliance drift that ignores volatile lines (timestamps, byte counts, commit markers).
- Optional SSH collector (`collect` extra) and a containerised SSH lab device.
- Measurement: labelled sample configs (precision/recall), a regression trap (one positive and one negative per
  rule), and a drift self-test, with a summary figure.
- Docker image, PowerShell and shell end-to-end flows, and CI across Python 3.11–3.14 on Linux and Windows.
