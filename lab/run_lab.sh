#!/usr/bin/env bash
# Inside the lab container: start the SSH "device", collect its running-config over SSH, and check it.
set -euo pipefail

RUN="${RUN:-run1}"
OUT="/out/${RUN}"
mkdir -p "$OUT"

# host keys + sshd in the foreground-less background
ssh-keygen -A >/dev/null
/usr/sbin/sshd
# wait for the port to answer
for _ in $(seq 1 20); do
    (echo > /dev/tcp/127.0.0.1/22) >/dev/null 2>&1 && break
    sleep 0.3
done

echo "== collecting the running-config over SSH (host key verified) =="
# Record the device's host key out of band, then collect with that key trusted (no blind auto-add).
ssh-keyscan -t rsa,ecdsa,ed25519 127.0.0.1 > /tmp/known_hosts 2>/dev/null
netdrift collect 127.0.0.1 --user netops --password 'LabPass123!' --known-hosts /tmp/known_hosts \
    --device edge-lab --command "show running-config" --out "$OUT/edge-lab.conf"

echo "== checking it against the policy =="
netdrift check "$OUT/edge-lab.conf" -f json -o "$OUT/findings.json" --fail-on none
netdrift check "$OUT/edge-lab.conf" --fail-on none
echo "== wrote $OUT =="
