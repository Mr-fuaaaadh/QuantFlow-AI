"""Read-only readiness report for an operator-managed private DEMO pipeline.

Never connects to SSH, MT5 or a database. Never prints secrets or connection
strings. Only inspects explicitly supplied local paths and a sanitized database
URL's *structure*. Fail closed on unsafe paths, missing prerequisites or
unapproved target DB naming. A passing report is NOT deployment authorization.
"""
import argparse
import json
import os
from pathlib import Path

from sqlalchemy.engine import make_url

EXPECTED_REVISION = "0001_history_baseline"
CHECKS = ("private_inbox", "private_spool", "key_file", "ssh_key", "known_hosts", "database_url")


def private_directory(path: Path, *, existing: bool = True) -> bool:
    if path.is_symlink() or not path.is_absolute():
        return False
    if existing and not path.is_dir():
        return False
    if not existing:
        return True
    if os.name == "posix" and (path.stat().st_mode & 0o077):
        return False
    return True


def private_file(path: Path, *, key: bool = False) -> bool:
    if not path.is_absolute() or path.is_symlink() or not path.is_file():
        return False
    if os.name == "posix" and (path.stat().st_mode & 0o077):
        return False
    if key and not 32 <= path.stat().st_size <= 512:
        return False
    return True


def database_target_safe(url: str | None) -> bool:
    if not url:
        return False
    try:
        parsed = make_url(url)
    except Exception:
        return False
    if parsed.get_backend_name() != "postgresql":
        return False
    # Only explicitly isolated, QuantFlow-owned DB naming is accepted.
    # This DOES NOT prove the database is empty or owned exclusively.
    if not parsed.database or not parsed.database.startswith("quantflow_"):
        return False
    if parsed.database in {"quantflow_ci", "quantflow_production"}:
        return False
    if not parsed.username or not parsed.host:
        return False
    return True


def readiness_report(*, inbox: Path, spool: Path, hmac_key: Path,
                     ssh_key: Path, known_hosts: Path,
                     database_url: str | None) -> dict:
    values = {
        "private_inbox": private_directory(inbox),
        "private_spool": private_directory(spool),
        "key_file": private_file(hmac_key, key=True),
        "ssh_key": private_file(ssh_key),
        "known_hosts": known_hosts.is_absolute() and known_hosts.is_file()
                       and not known_hosts.is_symlink()
                       and known_hosts.stat().st_size > 0,
        "database_url": database_target_safe(database_url),
    }
    if inbox.resolve() == spool.resolve() or hmac_key.resolve().is_relative_to(inbox.resolve()):
        values["private_inbox"] = False
    # No credentials, usernames, IPs, private filenames, account IDs, or key
    # material are included in output.
    return {
        "ready_for_manual_review": all(values.values()),
        "checks": {name: ("PASS" if values[name] else "FAIL") for name in CHECKS},
        "note": "No host, database, broker or SSH connectivity was attempted",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inbox", type=Path, required=True)
    parser.add_argument("--spool", type=Path, required=True)
    parser.add_argument("--hmac-key", type=Path, required=True)
    parser.add_argument("--ssh-key", type=Path, required=True)
    parser.add_argument("--known-hosts", type=Path, required=True)
    args = parser.parse_args()
    report = readiness_report(
        inbox=args.inbox, spool=args.spool,
        hmac_key=args.hmac_key, ssh_key=args.ssh_key,
        known_hosts=args.known_hosts,
        database_url=os.getenv("QUANTFLOW_HISTORY_DATABASE_URL"),
    )
    print(json.dumps(report, indent=2))
    return 0 if report["ready_for_manual_review"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
