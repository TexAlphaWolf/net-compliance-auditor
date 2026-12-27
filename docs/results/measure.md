# Measurement

netdrift 1.0.0. 17 compliance rules across 4 vendors.

## Labelled sample configs (ground truth)

Real-format configs for four vendors with deliberately planted issues (and clean devices). **Precision 100.0%**, **recall 100.0%** at the (device, rule) level: 10 of 10 planted issues found, 0 false positives, 0 missed.

| Device | Vendor | Issues | Detected | False positives | Missed |
|---|---|---:|---:|---:|---:|
| core-sw01 | cisco-ios | 4 | 4 | 0 | 0 |
| core-sw02 | cisco-ios | 0 | 0 | 0 | 0 |
| dist-rtr01 | arista-eos | 2 | 2 | 0 | 0 |
| dist-rtr02 | arista-eos | 0 | 0 | 0 | 0 |
| edge-fw01 | juniper | 2 | 2 | 0 | 0 |
| edge-fw02 | juniper | 0 | 0 | 0 | 0 |
| mt-rb01 | mikrotik | 2 | 2 | 0 | 0 |

## Trap set (regression)

A positive and a negative case for every rule, checked with only that rule enabled. Recall **100.0%** (17/17), **0** false alarms on 17 negatives.

## Drift self-test

A before/after pair where one line changes and a volatile timestamp line also changes: 1 added, 1 removed, volatile line ignored: yes.

## Rules

| Rule | Severity | Vendors | Samples | Trap |
|---|---|---|:--:|:--:|
| NDC001 | critical | cisco-ios | ✓ | ✓ |
| NDC003 | critical | cisco-ios, arista-eos | ✓ | ✓ |
| NDJ001 | critical | juniper | ✓ | ✓ |
| NDJ003 | critical | juniper | ✓ | ✓ |
| NDM001 | critical | mikrotik | ✓ | ✓ |
| NDC002 | high | cisco-ios | ✓ | ✓ |
| NDC004 | high | cisco-ios, arista-eos |  | ✓ |
| NDC005 | high | cisco-ios |  | ✓ |
| NDJ002 | high | juniper |  | ✓ |
| NDJ004 | high | juniper |  | ✓ |
| NDM002 | high | mikrotik | ✓ | ✓ |
| NDC006 | medium | cisco-ios |  | ✓ |
| NDC007 | medium | cisco-ios |  | ✓ |
| NDC010 | medium | cisco-ios | ✓ | ✓ |
| NDM003 | medium | mikrotik |  | ✓ |
| NDC008 | low | cisco-ios, arista-eos |  | ✓ |
| NDC009 | low | cisco-ios, arista-eos | ✓ | ✓ |
