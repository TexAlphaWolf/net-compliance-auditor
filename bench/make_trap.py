"""Generate the regression trap: for every rule a positive case that must fire it and a negative that must not.

Each case is a small but real-format config for the rule's vendor. The measurement checks each case with only that
one rule enabled, so the surrounding (deliberately imperfect) preamble does not interfere. Run from the repo root:

    python bench/make_trap.py
"""

from __future__ import annotations

import json
from pathlib import Path

CISCO = [
    "version 15.2",
    "hostname trap",
    "interface GigabitEthernet0/0",
    " ip address 10.0.0.1 255.255.255.0",
    "line vty 0 4",
    " exec-timeout 5 0",
]
ARISTA = [
    "! device: trap (EOS-4.28)",
    "hostname trap",
    "management api http-commands",
    "transceiver qsfp default-mode 4x10G",
]
JUNIPER = [
    "set version 18.4R",
    "set system host-name trap",
    "set interfaces ge-0/0/0 unit 0 family inet address 10.0.0.1/24",
]
MIKROTIK = [
    "# by RouterOS 7.11",
    "/interface bridge",
    "add name=bridge1",
    "/ip address",
    "add address=10.0.0.1/24 interface=bridge1",
]

# rule -> (preamble, positive extra lines, negative extra lines)
CASES: dict[str, tuple[list[str], list[str], list[str]]] = {
    "NDC001": (CISCO, [" transport input telnet"], [" transport input ssh"]),
    "NDC002": (CISCO, [], ["ip ssh version 2"]),
    "NDC003": (CISCO, ["snmp-server community public RO"], ["snmp-server community s3cret RO"]),
    "NDC004": (CISCO, ["snmp-server community netops RW"], ["snmp-server community netops RO"]),
    "NDC005": (CISCO, ["enable password cisco123"], ["enable secret 5 $1$ab$examplehash0"]),
    "NDC006": (CISCO, [], ["service password-encryption"]),
    "NDC007": (CISCO, [], ["aaa new-model"]),
    "NDC008": (CISCO, [], ["logging host 10.0.0.9"]),
    "NDC009": (CISCO, [], ["ntp server 10.0.0.8"]),
    "NDC010": (CISCO, ["ip http server"], ["no ip http server"]),
    "NDJ001": (JUNIPER, ["set system services telnet"], []),
    "NDJ002": (JUNIPER, [], ["set system services ssh protocol-version v2"]),
    "NDJ003": (
        JUNIPER,
        ["set snmp community public authorization read-only"],
        ["set snmp community s3cret authorization read-only"],
    ),
    "NDJ004": (JUNIPER, [], ['set system root-authentication encrypted-password "$6$examplehash0"']),
    "NDM001": (MIKROTIK, ["/ip service", "set telnet disabled=no"], ["/ip service", "set telnet disabled=yes"]),
    "NDM002": (
        MIKROTIK,
        ["/snmp community", "set [ find default=yes ] name=public"],
        ["/snmp community", "set [ find default=yes ] name=mon-ro"],
    ),
    "NDM003": (MIKROTIK, ["/ip ssh"], ["/ip ssh", "set strong-crypto=yes"]),
}


def main() -> None:
    out = Path(__file__).resolve().parent / "trap"
    out.mkdir(parents=True, exist_ok=True)
    expected: dict[str, dict[str, object]] = {}
    for rid, (preamble, pos, neg) in CASES.items():
        for suffix, extra, expect in (("pos", pos, True), ("neg", neg, False)):
            name = f"{rid.lower()}-{suffix}"
            (out / f"{name}.conf").write_text("\n".join([*preamble, *extra]) + "\n", encoding="utf-8")
            expected[name] = {"rule": rid, "expect": expect}
    (out / "expected.json").write_text(json.dumps(expected, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(CASES) * 2} trap cases for {len(CASES)} rules to {out}")


if __name__ == "__main__":
    main()
