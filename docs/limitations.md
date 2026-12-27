# Limitations and scope

netdrift is a focused tool, not a full configuration-management platform. What it deliberately does and does not do:

- **Line and pattern level, not a full semantic model.** Rules match configuration lines (with vendor-aware
  normalisation), they do not build a complete parse tree of every platform. This keeps rules small, readable and
  multi-vendor, at the cost of not reasoning about, say, which ACL is applied to which interface. It is a compliance
  and drift tool, not a config simulator.

- **Four vendors.** Cisco IOS, Arista EOS, Juniper JunOS (set-style) and MikroTik RouterOS. Vendor detection is a
  best-effort score over characteristic lines; an unrecognised config is marked `unknown` and simply has no rules run
  against it. NX-OS, IOS-XR, FortiOS and others are out of scope for now.

- **The rule set is a starting baseline, not a standard.** The 17 rules cover common, high-value hardening failures
  (cleartext management, default SNMP communities, weak credentials, missing logging/NTP). They are not a complete
  CIS benchmark; they are meant to be read, trusted and extended. Each rule says why it matters and how to fix it.

- **The sample configs are synthetic.** They are written to match each vendor's real syntax and defaults, with
  deliberately planted issues, rather than copied from a third-party corpus — which keeps the repository MIT-clean and
  the ground truth exact. Precision and recall are therefore measured against known-planted issues, which is the point
  of a labelled set; they are not a claim about hit rates on any particular production estate.

- **Collection is read-only and SSH-based.** `netdrift collect` runs a `show running-config` (or the command you
  give it) over SSH and stores the output. It never changes a device, and it is optional — the core tool works on
  config files you already have from any backup mechanism.

- **The backup store is local.** It is an ordinary git repository on disk; pushing it to a remote, access control and
  retention are left to you and your existing git tooling.
