"""Compliance rules for Cisco IOS and Arista EOS, whose running-configs share the same style."""

from __future__ import annotations

import re

from netdrift.model import ARISTA_EOS, CISCO_IOS, Finding, Rule, Snapshot
from netdrift.rules import rule
from netdrift.rules._util import first, has, matches, violation

IOS = (CISCO_IOS, ARISTA_EOS)

_TELNET = re.compile(r"^\s*transport input .*(telnet|all)", re.I)
_SSH_VERSION2 = re.compile(r"^ip ssh version 2\b")
_SNMP_DEFAULT = re.compile(r"^snmp-server community (public|private)\b", re.I)
_SNMP_RW = re.compile(r"^snmp-server community \S+ .*\bRW\b")
_ENABLE_SECRET = re.compile(r"^enable secret\b")
_ENABLE_PASSWORD = re.compile(r"^enable password\b")
_PW_ENCRYPTION = re.compile(r"^service password-encryption\b")
_AAA = re.compile(r"^aaa new-model\b")
_LOGGING_HOST = re.compile(r"^logging (host |\d+\.\d+\.\d+\.\d+)")
_NTP = re.compile(r"^ntp server\b")
_HTTP_SERVER = re.compile(r"^ip http server\b")


@rule(
    id="NDC001",
    title="Telnet allowed on a VTY line",
    severity="critical",
    vendors=(CISCO_IOS,),
    rationale="Telnet carries credentials and sessions in clear text; anyone on-path can read them.",
    fix="Set `transport input ssh` on every vty line and remove telnet.",
)
def telnet_enabled(meta: Rule, snap: Snapshot) -> list[Finding]:
    hit = first(snap, _TELNET)
    return [violation(meta, snap, "a vty line permits telnet", hit)] if hit else []


@rule(
    id="NDC002",
    title="SSH not pinned to version 2",
    severity="high",
    vendors=(CISCO_IOS,),
    rationale="SSHv1 has known cryptographic weaknesses; without `ip ssh version 2` the device may accept it.",
    fix="Configure `ip ssh version 2`.",
)
def ssh_not_v2(meta: Rule, snap: Snapshot) -> list[Finding]:
    return [] if has(snap, _SSH_VERSION2) else [violation(meta, snap, "SSH is not pinned to version 2")]


@rule(
    id="NDC003",
    title="Default SNMP community (public/private)",
    severity="critical",
    vendors=IOS,
    rationale="Default communities are world-known and grant SNMP read (or write) to anyone who guesses them.",
    fix="Remove the default communities; use SNMPv3 with authentication and privacy.",
)
def snmp_default_community(meta: Rule, snap: Snapshot) -> list[Finding]:
    return [
        violation(meta, snap, "a default SNMP community is configured", hit) for hit in matches(snap, _SNMP_DEFAULT)
    ]


@rule(
    id="NDC004",
    title="SNMP community with write access",
    severity="high",
    vendors=IOS,
    rationale="An SNMP RW community lets anyone who holds it reconfigure the device over UDP.",
    fix="Drop RW communities; if write is needed use SNMPv3 with auth/priv and an ACL.",
)
def snmp_write(meta: Rule, snap: Snapshot) -> list[Finding]:
    return [violation(meta, snap, "an SNMP community grants write access", hit) for hit in matches(snap, _SNMP_RW)]


@rule(
    id="NDC005",
    title="No enable secret (plaintext enable password)",
    severity="high",
    vendors=(CISCO_IOS,),
    rationale="`enable password` is reversibly encoded; `enable secret` stores a non-recoverable hash instead.",
    fix="Replace `enable password` with `enable secret`.",
)
def no_enable_secret(meta: Rule, snap: Snapshot) -> list[Finding]:
    if has(snap, _ENABLE_SECRET):
        return []
    hit = first(snap, _ENABLE_PASSWORD)
    return [violation(meta, snap, "privileged access uses a plaintext enable password", hit)] if hit else []


@rule(
    id="NDC006",
    title="Password encryption disabled",
    severity="medium",
    vendors=(CISCO_IOS,),
    rationale="Without `service password-encryption`, type-7 passwords are stored in clear in the running config.",
    fix="Enable `service password-encryption`.",
)
def no_password_encryption(meta: Rule, snap: Snapshot) -> list[Finding]:
    return [] if has(snap, _PW_ENCRYPTION) else [violation(meta, snap, "service password-encryption is off")]


@rule(
    id="NDC007",
    title="AAA not enabled",
    severity="medium",
    vendors=(CISCO_IOS,),
    rationale="Without `aaa new-model` the device falls back to local line passwords with no central accounting.",
    fix="Enable `aaa new-model` and point authentication at a RADIUS/TACACS+ server.",
)
def no_aaa(meta: Rule, snap: Snapshot) -> list[Finding]:
    return [] if has(snap, _AAA) else [violation(meta, snap, "AAA (aaa new-model) is not enabled")]


@rule(
    id="NDC008",
    title="No remote logging host",
    severity="low",
    vendors=IOS,
    rationale="Logs kept only on the device are lost on reboot or compromise; a syslog host preserves them.",
    fix="Add a `logging host <ip>` pointing at your syslog collector.",
)
def no_logging_host(meta: Rule, snap: Snapshot) -> list[Finding]:
    return [] if has(snap, _LOGGING_HOST) else [violation(meta, snap, "no remote syslog host is configured")]


@rule(
    id="NDC009",
    title="No NTP server",
    severity="low",
    vendors=IOS,
    rationale="Without synchronised time, log timestamps across devices cannot be correlated during an incident.",
    fix="Configure at least one `ntp server`.",
)
def no_ntp(meta: Rule, snap: Snapshot) -> list[Finding]:
    return [] if has(snap, _NTP) else [violation(meta, snap, "no NTP server is configured")]


@rule(
    id="NDC010",
    title="Cleartext HTTP management server enabled",
    severity="medium",
    vendors=(CISCO_IOS,),
    rationale="`ip http server` exposes device management over unencrypted HTTP.",
    fix="Disable it with `no ip http server`; use `ip http secure-server` if web management is required.",
)
def http_server(meta: Rule, snap: Snapshot) -> list[Finding]:
    hit = first(snap, _HTTP_SERVER)
    return [violation(meta, snap, "the cleartext HTTP management server is enabled", hit)] if hit else []
