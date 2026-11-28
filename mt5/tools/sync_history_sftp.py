"""Operator-initiated SSH transfer of one prevalidated history batch.

Requires Windows OpenSSH scp client, previously provisioned SSH key and a
pinned known_hosts file. This utility does NOT create accounts, open ports,
manage remote directories, schedule uploads or run trades.

  python mt5/tools/sync_history_sftp.py --file C:\\quantflow\\xau_m5.json --host server.example --user quantflow --key C:\\Users\\me\\.ssh\\id_ed25519 --known-hosts C:\\Users\\me\\.ssh\\known_hosts --remote-dir /home/quantflow/private-history
"""
import argparse
import re
import subprocess
from pathlib import Path


def transfer(file: Path, host: str, user: str, key: Path, known_hosts: Path, remote_dir: str) -> None:
    if not file.is_file() or file.stat().st_size == 0 or file.stat().st_size > 3_000_000:
        raise ValueError("local history batch missing or too large")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+[.]json", file.name):
        raise ValueError("history filename must contain safe characters and end in .json")
    if not key.is_file() or not known_hosts.is_file():
        raise ValueError("SSH identity and pinned known_hosts must already exist")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", host) or not re.fullmatch(r"[a-z_][a-z0-9_-]*", user):
        raise ValueError("invalid SSH host/user")
    if not re.fullmatch(r"/[A-Za-z0-9_./-]+", remote_dir) or ".." in remote_dir.split("/"):
        raise ValueError("remote destination must be absolute, literal and safe")
    # In strict host-key mode, unknown hosts are rejected, never auto-accepted.
    subprocess.run([
        "scp", "-B", "-o", "BatchMode=yes",
        "-o", "StrictHostKeyChecking=yes",
        "-o", "UserKnownHostsFile=" + str(known_hosts),
        "-i", str(key), str(file),
        f"{user}@{host}:{remote_dir.rstrip('/')}/{file.name}",
    ], check=True)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    for flag in ("host", "user", "remote-dir"):
        p.add_argument("--" + flag, required=True)
    for flag in ("file", "key", "known-hosts"):
        p.add_argument("--" + flag, type=Path, required=True)
    a = p.parse_args()
    transfer(a.file, a.host, a.user, a.key, a.known_hosts, a.remote_dir)
    print("Encrypted history transfer completed. Import on server separately.")


if __name__ == "__main__":
    main()
