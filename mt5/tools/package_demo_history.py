"""Create an HMAC-signed manifest for one private, read-only MT5 DEMO export.

Run on Windows after export_demo_history.py. Use a locally provisioned 32+ byte
random shared secret key file, held privately on both computers. Do not commit
it, print it or send it over SCP alongside data. No broker/order calls.
"""
import argparse
import hashlib
import hmac
import json
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path

MAX_BATCH_BYTES = 3_000_000
SAFE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\.json$")
SOURCE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,95}$")


def canonical(data: dict) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def create_manifest(
    file: Path, key_file: Path, *, source_id: str,
    broker_label: str, now: datetime | None = None,
) -> dict:
    if not SAFE.fullmatch(file.name) or ".." in file.name:
        raise ValueError("unsafe batch filename")
    if not SOURCE.fullmatch(source_id):
        raise ValueError("invalid source_id")
    if not broker_label or not broker_label.strip() or len(broker_label) > 128:
        raise ValueError("invalid broker label")
    if not file.is_file() or not 0 < file.stat().st_size <= MAX_BATCH_BYTES:
        raise ValueError("batch missing or larger than 3 MB")
    if not key_file.is_file() or key_file.stat().st_size > 512:
        raise ValueError("missing or oversized private HMAC key file")
    key = key_file.read_bytes()
    if len(key) < 32:
        raise ValueError("HMAC key must contain at least 32 random bytes")
    data = file.read_bytes()
    # The receiving side enforces full Pydantic & quality validation.
    batch = json.loads(data)
    if not isinstance(batch, dict) or batch.get("source") != "mt5-demo" or batch.get("schema_version") != "1.0":
        raise ValueError("only MT5 demo history schema 1.0 is supported")
    symbol = batch.get("broker_symbol")
    timeframe = batch.get("timeframe")
    if not isinstance(symbol, str) or not symbol or not isinstance(timeframe, str) or timeframe not in {"M1", "M5", "M15", "H1", "H4", "D1", "TICK"}:
        raise ValueError("invalid history batch metadata")
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset().total_seconds() != 0:
        raise ValueError("manifest timestamp must be UTC")
    manifest = {
        "version": "1",
        "filename": file.name,
        "sha256": hashlib.sha256(data).hexdigest(),
        "size_bytes": len(data),
        "source_id": source_id,
        "broker_label": broker_label,
        "broker_symbol": symbol,
        "timeframe": timeframe,
        "created_at_utc": current.isoformat(),
        "nonce": secrets.token_hex(16),
    }
    manifest["hmac_sha256"] = hmac.new(key, canonical(manifest), hashlib.sha256).hexdigest()
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, required=True)
    parser.add_argument("--key-file", type=Path, required=True)
    parser.add_argument("--source-id", required=True)
    parser.add_argument("--broker-label", required=True)
    args = parser.parse_args()
    manifest = create_manifest(
        args.file, args.key_file, source_id=args.source_id,
        broker_label=args.broker_label,
    )
    target = args.file.with_name(args.file.name + ".manifest.json")
    if target.exists():
        raise FileExistsError("manifest already exists; use a new export filename")
    # Exclusive create prevents inadvertently overwriting a pending manifest.
    with target.open("x", encoding="utf-8") as output:
        json.dump(manifest, output, sort_keys=True, separators=(",", ":"))
    print("Created private manifest:", target.name)


if __name__ == "__main__":
    main()
