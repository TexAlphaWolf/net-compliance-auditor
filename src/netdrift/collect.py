"""Pull a running-config over SSH. Optional: needs the `collect` extra (paramiko). Exercised by the live lab."""

from __future__ import annotations


def fetch(
    host: str,
    username: str,
    *,
    password: str | None = None,
    key_filename: str | None = None,
    port: int = 22,
    command: str = "show running-config",
    timeout: float = 15.0,
) -> str:
    """Connect over SSH, run `command`, and return its stdout as the device's configuration text."""
    try:
        import paramiko
    except ImportError as e:  # pragma: no cover - guarded import
        raise RuntimeError("the 'collect' extra is required for SSH: pip install 'netdrift[collect]'") from e

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(
            hostname=host,
            port=port,
            username=username,
            password=password,
            key_filename=key_filename,
            timeout=timeout,
            allow_agent=False,
            look_for_keys=False,
        )
        _stdin, stdout, _stderr = client.exec_command(command, timeout=timeout)
        output: bytes = stdout.read()
        return output.decode("utf-8", errors="replace")
    finally:
        client.close()
