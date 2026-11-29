"""One-shot signed DEMO history upload using pinned OpenSSH host identity.

Operator runs this after exporting a NEW unique MT5 demo JSON filename.
Transfers the JSON first and the signed manifest last. No timer, daemon,
remote broker access, order API, server configuration or directory creation.
"""
import argparse
import json
from pathlib import Path

from package_demo_history import create_manifest
from sync_history_sftp import transfer


def sync_once(
    file: Path, hmac_key: Path, *, source_id: str, broker_label: str,
    host: str, user: str, ssh_key: Path, known_hosts: Path, remote_dir: str,
):
    manifest = create_manifest(
        file, hmac_key, source_id=source_id, broker_label=broker_label
    )
    path = file.with_name(file.name + ".manifest.json")
    # Prevent re-signing an existing manifest or overwriting a pending transfer.
    with path.open("x", encoding="utf-8") as stream:
        json.dump(manifest, stream, sort_keys=True, separators=(",", ":"))
    transfer(file, host, user, ssh_key, known_hosts, remote_dir)
    # Manifest arrives last. Server is expected to verify both explicitly.
    transfer(path, host, user, ssh_key, known_hosts, remote_dir)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("file", "hmac-key", "ssh-key", "known-hosts"):
        parser.add_argument("--" + flag, type=Path, required=True)
    for flag in ("source-id", "broker-label", "host", "user", "remote-dir"):
        parser.add_argument("--" + flag, required=True)
    a = parser.parse_args()
    path = sync_once(
        a.file, a.hmac_key, source_id=a.source_id, broker_label=a.broker_label,
        host=a.host, user=a.user, ssh_key=a.ssh_key,
        known_hosts=a.known_hosts, remote_dir=a.remote_dir,
    )
    print("Transfer complete; verify and import manually on private server:", path.name)


if __name__ == "__main__":
    main()
