# Rules

17 compliance rules. Each runs only on the vendors it applies to.

| Rule | Severity | Vendors | Title |
|---|---|---|---|
| NDC001 | critical | cisco-ios | Telnet allowed on a VTY line |
| NDC003 | critical | cisco-ios, arista-eos | Default SNMP community (public/private) |
| NDJ001 | critical | juniper | Telnet service enabled |
| NDJ003 | critical | juniper | Default SNMP community (public/private) |
| NDM001 | critical | mikrotik | Insecure management service enabled (telnet/ftp/www) |
| NDC002 | high | cisco-ios | SSH not pinned to version 2 |
| NDC004 | high | cisco-ios, arista-eos | SNMP community with write access |
| NDC005 | high | cisco-ios | No enable secret (plaintext enable password) |
| NDJ002 | high | juniper | SSH service not enabled |
| NDJ004 | high | juniper | No root authentication configured |
| NDM002 | high | mikrotik | Default SNMP community (public) |
| NDC006 | medium | cisco-ios | Password encryption disabled |
| NDC007 | medium | cisco-ios | AAA not enabled |
| NDC010 | medium | cisco-ios | Cleartext HTTP management server enabled |
| NDM003 | medium | mikrotik | SSH strong-crypto disabled |
| NDC008 | low | cisco-ios, arista-eos | No remote logging host |
| NDC009 | low | cisco-ios, arista-eos | No NTP server |

## NDC001 — Telnet allowed on a VTY line

- **Severity:** critical
- **Vendors:** cisco-ios
- **Why:** Telnet carries credentials and sessions in clear text; anyone on-path can read them.
- **Fix:** Set `transport input ssh` on every vty line and remove telnet.

## NDC003 — Default SNMP community (public/private)

- **Severity:** critical
- **Vendors:** cisco-ios, arista-eos
- **Why:** Default communities are world-known and grant SNMP read (or write) to anyone who guesses them.
- **Fix:** Remove the default communities; use SNMPv3 with authentication and privacy.

## NDJ001 — Telnet service enabled

- **Severity:** critical
- **Vendors:** juniper
- **Why:** `set system services telnet` exposes a cleartext management service.
- **Fix:** `delete system services telnet` and manage the device over SSH only.

## NDJ003 — Default SNMP community (public/private)

- **Severity:** critical
- **Vendors:** juniper
- **Why:** Default SNMP communities are world-known and expose device data to anyone who guesses them.
- **Fix:** Remove the default communities and move to SNMPv3.

## NDM001 — Insecure management service enabled (telnet/ftp/www)

- **Severity:** critical
- **Vendors:** mikrotik
- **Why:** telnet, ftp and plain www carry credentials in clear text; leaving them enabled exposes the router.
- **Fix:** `/ip service` → set telnet/ftp/www disabled=yes; keep ssh and winbox only.

## NDC002 — SSH not pinned to version 2

- **Severity:** high
- **Vendors:** cisco-ios
- **Why:** SSHv1 has known cryptographic weaknesses; without `ip ssh version 2` the device may accept it.
- **Fix:** Configure `ip ssh version 2`.

## NDC004 — SNMP community with write access

- **Severity:** high
- **Vendors:** cisco-ios, arista-eos
- **Why:** An SNMP RW community lets anyone who holds it reconfigure the device over UDP.
- **Fix:** Drop RW communities; if write is needed use SNMPv3 with auth/priv and an ACL.

## NDC005 — No enable secret (plaintext enable password)

- **Severity:** high
- **Vendors:** cisco-ios
- **Why:** `enable password` is reversibly encoded; `enable secret` stores a non-recoverable hash instead.
- **Fix:** Replace `enable password` with `enable secret`.

## NDJ002 — SSH service not enabled

- **Severity:** high
- **Vendors:** juniper
- **Why:** Without `set system services ssh` there is no encrypted management path to the device.
- **Fix:** Enable SSH with `set system services ssh`.

## NDJ004 — No root authentication configured

- **Severity:** high
- **Vendors:** juniper
- **Why:** A device committed without root-authentication can leave the root account without a strong secret.
- **Fix:** Set `set system root-authentication encrypted-password` (or ssh keys).

## NDM002 — Default SNMP community (public)

- **Severity:** high
- **Vendors:** mikrotik
- **Why:** The default `public` community exposes router data over SNMP to anyone who queries it.
- **Fix:** Rename the community and restrict it with addresses, or disable SNMP.

## NDC006 — Password encryption disabled

- **Severity:** medium
- **Vendors:** cisco-ios
- **Why:** Without `service password-encryption`, type-7 passwords are stored in clear in the running config.
- **Fix:** Enable `service password-encryption`.

## NDC007 — AAA not enabled

- **Severity:** medium
- **Vendors:** cisco-ios
- **Why:** Without `aaa new-model` the device falls back to local line passwords with no central accounting.
- **Fix:** Enable `aaa new-model` and point authentication at a RADIUS/TACACS+ server.

## NDC010 — Cleartext HTTP management server enabled

- **Severity:** medium
- **Vendors:** cisco-ios
- **Why:** `ip http server` exposes device management over unencrypted HTTP.
- **Fix:** Disable it with `no ip http server`; use `ip http secure-server` if web management is required.

## NDM003 — SSH strong-crypto disabled

- **Severity:** medium
- **Vendors:** mikrotik
- **Why:** Without `strong-crypto=yes` the SSH service offers weaker ciphers and MACs.
- **Fix:** `/ip ssh set strong-crypto=yes`.

## NDC008 — No remote logging host

- **Severity:** low
- **Vendors:** cisco-ios, arista-eos
- **Why:** Logs kept only on the device are lost on reboot or compromise; a syslog host preserves them.
- **Fix:** Add a `logging host <ip>` pointing at your syslog collector.

## NDC009 — No NTP server

- **Severity:** low
- **Vendors:** cisco-ios, arista-eos
- **Why:** Without synchronised time, log timestamps across devices cannot be correlated during an incident.
- **Fix:** Configure at least one `ntp server`.

