# Security Policy

## Scope

netdrift reads network device configurations, diffs them and checks them against a compliance policy. It is
read-only against the network: the optional SSH collector runs a `show running-config` and never modifies a device.

## Handling of secrets

Device configs contain sensitive material (password hashes, SNMP communities, keys). netdrift stores configs only
where you point it (a local git store or files you choose) and prints evidence lines in its findings. Treat the
backup store and any report output as sensitive, and keep them out of public repositories.

## Reporting a vulnerability

If you find a security issue in netdrift itself, please open a private security advisory on the GitHub repository
rather than a public issue. Include the version, how to reproduce it, and the impact. You will get an initial
response within a few days.

## Supported versions

The latest released version on the default branch is supported.
