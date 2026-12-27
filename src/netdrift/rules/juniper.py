"""Compliance rules for Juniper JunOS (set-style configuration)."""

from __future__ import annotations

import re

from netdrift.model import JUNIPER, Finding, Rule, Snapshot
from netdrift.rules import rule
from netdrift.rules._util import first, has, matches, violation

_TELNET = re.compile(r"^set system services telnet\b")
_SSH = re.compile(r"^set system services ssh\b")
_SNMP_DEFAULT = re.compile(r"^set snmp community (public|private)\b", re.I)
_ROOT_AUTH = re.compile(r"^set system root-authentication\b")


@rule(
    id="NDJ001",
    title="Telnet service enabled",
    severity="critical",
    vendors=(JUNIPER,),
    rationale="`set system services telnet` exposes a cleartext management service.",
    fix="`delete system services telnet` and manage the device over SSH only.",
)
def telnet_service(meta: Rule, snap: Snapshot) -> list[Finding]:
    hit = first(snap, _TELNET)
    return [violation(meta, snap, "the telnet service is enabled", hit)] if hit else []


@rule(
    id="NDJ002",
    title="SSH service not enabled",
    severity="high",
    vendors=(JUNIPER,),
    rationale="Without `set system services ssh` there is no encrypted management path to the device.",
    fix="Enable SSH with `set system services ssh`.",
)
def no_ssh(meta: Rule, snap: Snapshot) -> list[Finding]:
    return [] if has(snap, _SSH) else [violation(meta, snap, "the SSH service is not enabled")]


@rule(
    id="NDJ003",
    title="Default SNMP community (public/private)",
    severity="critical",
    vendors=(JUNIPER,),
    rationale="Default SNMP communities are world-known and expose device data to anyone who guesses them.",
    fix="Remove the default communities and move to SNMPv3.",
)
def snmp_default(meta: Rule, snap: Snapshot) -> list[Finding]:
    return [violation(meta, snap, "a default SNMP community is set", hit) for hit in matches(snap, _SNMP_DEFAULT)]


@rule(
    id="NDJ004",
    title="No root authentication configured",
    severity="high",
    vendors=(JUNIPER,),
    rationale="A device committed without root-authentication can leave the root account without a strong secret.",
    fix="Set `set system root-authentication encrypted-password` (or ssh keys).",
)
def no_root_auth(meta: Rule, snap: Snapshot) -> list[Finding]:
    return [] if has(snap, _ROOT_AUTH) else [violation(meta, snap, "root-authentication is not configured")]
