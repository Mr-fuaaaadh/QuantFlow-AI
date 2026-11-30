"""Offline operator evidence inventory. Hashing is not independent verification.

No broker connection, import, signature generation, automatic acceptance or DB use.
Never print original evidence contents, filenames, private paths or source IDs.
"""
from __future__ import annotations

from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path

from app.mt5_evidence_review import build_evidence_review

MAX_MANIFEST_BYTES = 128_000
MAX_EVIDENCE_BYTES = 10_000_000
CATEGORIES = frozenset({
    "BROKER_EPOCH_CONVENTION", "HISTORICAL_DST",
    "HISTORICAL_SYMBOL_SESSIONS", "GAP_BOUNDARY_CORROBORATION",
})
SYMBOLS = frozenset({"EURUSD", "XAUUSD"})


def _utc(value: object) -> datetime:
    if not isinstance(value, str):
        raise ValueError("UTC timestamp string required")
    try:
        dt = datetime.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("invalid timestamp") from exc
    if dt.tzinfo is None or dt.utcoffset() != timedelta(0):
        raise ValueError("explicit UTC offset required")
    return dt


def _file_bytes(path: Path, limit: int) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError("regular non-symlink file required")
    size = path.stat().st_size
    if size <= 0 or size > limit:
        raise ValueError("missing, empty or oversized file")
    with path.open("rb") as handle:
        data = handle.read(limit + 1)
    if len(data) != size or len(data) > limit:
        raise ValueError("file changed or exceeds size limit")
    return data


def inventory_evidence(manifest: Path) -> dict:
    """Inspect operator-supplied references; never evaluate their truth.

    JSON schema: {"schema_version":1,"items":[{"category":str,
    "symbol":str,"observed_at_utc":ISO-UTC,"source_type":str,
    "evidence_file":relative_path,"claimed_sha256":64-char lowercase hex}]}.
    """
    raw = _file_bytes(manifest, MAX_MANIFEST_BYTES)
    try:
        payload = json.loads(raw)
    except (ValueError, UnicodeDecodeError) as exc:
        raise ValueError("invalid manifest JSON") from exc
    if not isinstance(payload, dict) or set(payload) != {"schema_version", "items"} or type(payload["schema_version"]) is not int or payload["schema_version"] != 1:
        raise ValueError("invalid manifest schema")
    items = payload["items"]
    if not isinstance(items, list) or not 1 <= len(items) <= 20:
        raise ValueError("manifest must contain 1 to 20 items")
    results = []
    root = manifest.parent.resolve()
    for item in items:
        required = {"category", "symbol", "observed_at_utc", "source_type", "evidence_file", "claimed_sha256"}
        if not isinstance(item, dict) or set(item) != required:
            raise ValueError("invalid evidence item fields")
        if item["category"] not in CATEGORIES or item["symbol"] not in SYMBOLS:
            raise ValueError("unsupported evidence category or symbol")
        _utc(item["observed_at_utc"])
        if item["source_type"] not in ("BROKER_DOCUMENT", "INDEPENDENT_REFERENCE", "OPERATOR_OBSERVATION"):
            raise ValueError("invalid source type")
        relative = item["evidence_file"]
        if not isinstance(relative, str) or not relative or "\\" in relative:
            raise ValueError("invalid evidence path")
        p = Path(relative)
        if p.is_absolute() or any(part in ("..", ".") for part in p.parts):
            raise ValueError("evidence must use a relative non-traversing path")
        evidence_path = root / p
        if evidence_path.resolve().is_relative_to(root) is False:
            raise ValueError("evidence escapes private directory")
        # Disallow symlinks in any path component, not just the final file.
        current = root
        for part in p.parts:
            current = current / part
            if current.is_symlink():
                raise ValueError("symlink evidence path rejected")
        digest = hashlib.sha256(_file_bytes(evidence_path, MAX_EVIDENCE_BYTES)).hexdigest()
        claimed = item["claimed_sha256"]
        if not isinstance(claimed, str) or len(claimed) != 64 or any(c not in "0123456789abcdef" for c in claimed):
            raise ValueError("invalid claimed digest")
        results.append({
            "category": item["category"], "symbol": item["symbol"],
            "digest_matches_claim": digest == claimed,
            "status": "UNVERIFIED_SOURCE_AND_CONTENT" if digest == claimed else "DIGEST_MISMATCH",
        })
    return {
        "kind": "quantflow.phase_1_19_independent_evidence_inventory",
        "schema_version": 1,
        "items": results,
        "prior_gap_review": build_evidence_review(),
        "independent_utc_verified": False,
        "historical_dst_policy_verified": False,
        "broker_session_schedule_verified": False,
        "accepted_for_research": False,
        "database_import_authorized": False,
        "approved_for_trading": False,
        "writes_performed": False,
    }
