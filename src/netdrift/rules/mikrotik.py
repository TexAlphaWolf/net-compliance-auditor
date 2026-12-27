"""Compliance rules for MikroTik RouterOS (export-style configuration)."""

from __future__ import annotations

import re

from netdrift.model import MIKROTIK, Finding, Rule, Snapshot
from netdrift.rules import rule
from netdrift.rules._util import first, has, matches, violation

# `/ip service` lines like: set telnet disabled=no  /  set www disabled=no
_INSECURE_SERVICE = re.compile(r"^\s*set\s+(telnet|ftp|www)\s+.*disabled=no", re.I)
_SNMP_DEFAULT = re.compile(r'name="?public"?', re.I)
_SNMP_SECTION = re.compile(r"^/snmp community")
_STRONG_CRYPTO = re.compile(r"strong-crypto=yes", re.I)
_SSH_SECTION = re.compile(r"^/ip ssh")


@rule(
    id="NDM001",
    title="Insecure management service enabled (telnet/ftp/www)",
    severity="critical",
    vendors=(MIKROTIK,),
    rationale="telnet, ftp and plain www carry credentials in clear text; leaving them enabled exposes the router.",
    fix="`/ip service` → set telnet/ftp/www disabled=yes; keep ssh and winbox only.",
)
def insecure_service(meta: Rule, snap: Snapshot) -> list[Finding]:
    return [
        violation(meta, snap, "an insecure management service is enabled", hit)
        for hit in matches(snap, _INSECURE_SERVICE)
    ]


@rule(
    id="NDM002",
    title="Default SNMP community (public)",
    severity="high",
    vendors=(MIKROTIK,),
    rationale="The default `public` community exposes router data over SNMP to anyone who queries it.",
    fix="Rename the community and restrict it with addresses, or disable SNMP.",
)
def snmp_default(meta: Rule, snap: Snapshot) -> list[Finding]:
    in_snmp = False
    for i, line in enumerate(snap.lines, 1):
        if _SNMP_SECTION.search(line):
            in_snmp = True
        elif line.startswith("/"):
            in_snmp = False
        if in_snmp and _SNMP_DEFAULT.search(line):
            return [violation(meta, snap, "the default SNMP community 'public' is present", (i, line))]
    return []


@rule(
    id="NDM003",
    title="SSH strong-crypto disabled",
    severity="medium",
    vendors=(MIKROTIK,),
    rationale="Without `strong-crypto=yes` the SSH service offers weaker ciphers and MACs.",
    fix="`/ip ssh set strong-crypto=yes`.",
)
def ssh_weak_crypto(meta: Rule, snap: Snapshot) -> list[Finding]:
    if not has(snap, _SSH_SECTION):
        return []
    if has(snap, _STRONG_CRYPTO):
        return []
    hit = first(snap, _SSH_SECTION)
    return [violation(meta, snap, "SSH strong-crypto is not enabled", hit)]
