"""Shared test fixtures and paths."""

from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "bench" / "samples"
TRAP = ROOT / "bench" / "trap"

CISCO_MESSY = """\
version 15.2
hostname r1
interface GigabitEthernet0/0
 ip address 10.0.0.1 255.255.255.0
snmp-server community public RO
ip http server
line vty 0 4
 transport input telnet ssh
"""

CISCO_CLEAN = """\
version 15.2
service password-encryption
hostname r2
enable secret 5 $1$ab$hash
aaa new-model
ip ssh version 2
no ip http server
snmp-server group G v3 priv
logging host 10.0.0.9
ntp server 10.0.0.8
interface GigabitEthernet0/0
 ip address 10.0.0.2 255.255.255.0
line vty 0 4
 transport input ssh
"""


@pytest.fixture
def cisco_messy() -> str:
    return CISCO_MESSY


@pytest.fixture
def cisco_clean() -> str:
    return CISCO_CLEAN
