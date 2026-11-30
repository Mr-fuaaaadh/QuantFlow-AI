"""Mandatory digest-bound, HMAC-authenticated offline approval before ANY history DB write.

Only an independent operator may provision the approval key and receipt. This
module does not create approvals. A signed transfer manifest is not approval.
"""
import hashlib
import hmac
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path


def require_import_approval(digest: str, symbol: str, timeframe: str) -> None:
    if not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("IMPORT_APPROVAL_INVALID_DIGEST")
    directory = os.environ.get("QUANTFLOW_IMPORT_APPROVAL_DIR")
    key_path = os.environ.get("QUANTFLOW_IMPORT_APPROVAL_KEY_FILE")
    if not directory or not key_path:
        raise ValueError("IMPORT_APPROVAL_MISSING_CONFIGURATION")
    root = Path(directory)
    secret = Path(key_path)
    if root.is_symlink() or not root.is_dir() or secret.is_symlink() or not secret.is_file():
        raise ValueError("IMPORT_APPROVAL_UNSAFE_STORAGE")
    receipt_path = root / (digest + ".approval.json")
    if receipt_path.is_symlink() or not receipt_path.is_file() or receipt_path.stat().st_size > 4096:
        raise ValueError("IMPORT_APPROVAL_MISSING_RECEIPT")
    if secret.stat().st_size < 32 or secret.stat().st_size > 4096:
        raise ValueError("IMPORT_APPROVAL_INVALID_KEY")
    if os.name == "posix":
        if root.stat().st_mode & 0o022 or secret.stat().st_mode & 0o077 or receipt_path.stat().st_mode & 0o022:
            raise ValueError("IMPORT_APPROVAL_INSECURE_PERMISSIONS")
    try:
        obj = json.loads(receipt_path.read_bytes())
        required = {"schema_version", "digest", "symbol", "timeframe",
                    "independent_utc_verified", "historical_dst_verified",
                    "broker_sessions_verified", "accepted_for_research",
                    "expires_at_utc", "signature"}
        if not isinstance(obj, dict) or set(obj) != required:
            raise ValueError("invalid receipt fields")
        signature = obj["signature"]
        if not isinstance(signature, str) or not re.fullmatch(r"[a-f0-9]{64}", signature):
            raise ValueError("invalid signature")
        payload = {k: v for k, v in obj.items() if k != "signature"}
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
        expected = hmac.new(secret.read_bytes(), canonical, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            raise ValueError("signature mismatch")
        if obj["schema_version"] != 1 or obj["digest"] != digest or obj["symbol"] != symbol or obj["timeframe"] != timeframe:
            raise ValueError("receipt identity mismatch")
        if any(obj[k] is not True for k in ("independent_utc_verified", "historical_dst_verified",
                                             "broker_sessions_verified", "accepted_for_research")):
            raise ValueError("missing independent approval")
        expires = datetime.fromisoformat(obj["expires_at_utc"].replace("Z", "+00:00"))
        if expires.utcoffset() is None or expires.utcoffset().total_seconds() != 0 or expires <= datetime.now(timezone.utc):
            raise ValueError("expired approval")
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        raise ValueError("IMPORT_APPROVAL_DENIED") from None
