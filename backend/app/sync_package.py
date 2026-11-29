"""Authenticated, bounded offline transfer envelope for MT5 DEMO history.

HMAC protects a transfer against alteration if the shared key stays private.
It is NOT proof of real MT5 broker origin and does not provide session-level
anti-replay. The existing source-bound DB digest makes repeated imports idempotent.
No network or broker access occurs in this module.
"""
import hashlib
import hmac
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.history_models import utc
from app.history_store import MAX_BATCH_BYTES, load_batch_file

_SAFE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\.json$")
_SOURCE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,95}$")
_HEX = re.compile(r"^[a-f0-9]{64}$")
MAX_MANIFEST_BYTES = 4096


class SignedManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: str = Field(pattern=r"^1$")
    filename: str
    sha256: str
    size_bytes: int = Field(gt=0, le=MAX_BATCH_BYTES)
    source_id: str
    broker_label: str = Field(min_length=1, max_length=128)
    broker_symbol: str
    timeframe: str
    created_at_utc: datetime
    nonce: str
    hmac_sha256: str

    @model_validator(mode="after")
    def check_format(self):
        if not _SAFE.fullmatch(self.filename) or ".." in self.filename:
            raise ValueError("unsafe batch filename")
        if not _SOURCE.fullmatch(self.source_id):
            raise ValueError("unsafe source id")
        if not _HEX.fullmatch(self.sha256) or not _HEX.fullmatch(self.hmac_sha256):
            raise ValueError("invalid digest format")
        if not re.fullmatch(r"[a-f0-9]{32}", self.nonce):
            raise ValueError("invalid transfer nonce")
        if not utc(self.created_at_utc):
            raise ValueError("manifest time must be UTC")
        return self


def canonical_payload(data: dict) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def load_secret(key_file: Path) -> bytes:
    if not key_file.is_file() or key_file.stat().st_size > 512:
        raise ValueError("key file missing or unexpectedly large")
    key = key_file.read_bytes()
    if len(key) < 32:
        raise ValueError("shared HMAC key must contain at least 32 random bytes")
    return key


def verify_package(
    batch_path: Path, manifest_path: Path, key_file: Path,
    *, expected_source_id: str, expected_broker_label: str,
    now: datetime | None = None, max_manifest_age_hours: int = 24,
):
    """Check signature, bounded payload hash, identity and manifest freshness.

    The caller must only open a trusted, non-public private directory that
    cannot be modified by another process between verification and import.
    """
    if not manifest_path.is_file() or not 0 < manifest_path.stat().st_size <= MAX_MANIFEST_BYTES:
        raise ValueError("missing or oversized manifest")
    raw = manifest_path.read_bytes()
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("manifest must be an object")
    manifest = SignedManifest.model_validate(data)
    if batch_path.name != manifest.filename:
        raise ValueError("batch filename mismatch")
    if manifest.source_id != expected_source_id or manifest.broker_label != expected_broker_label:
        raise ValueError("manifest source identity mismatch")
    now = now or datetime.now(timezone.utc)
    if not utc(now):
        raise ValueError("clock must be UTC")
    age = now - manifest.created_at_utc
    if age < timedelta(seconds=-2) or age > timedelta(hours=max_manifest_age_hours):
        raise ValueError("expired or future signed manifest")
    authenticated = dict(data)
    signature = authenticated.pop("hmac_sha256")
    expected_mac = hmac.new(load_secret(key_file), canonical_payload(authenticated), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected_mac, signature):
        raise ValueError("invalid manifest HMAC")
    if not batch_path.is_file() or batch_path.stat().st_size != manifest.size_bytes:
        raise ValueError("missing or truncated batch")
    # Bounded to 3MB; rejects non-batch/untrusted JSON before ingestion.
    batch, digest = load_batch_file(batch_path)
    if not hmac.compare_digest(digest, manifest.sha256):
        raise ValueError("batch SHA256 mismatch")
    if batch.broker_symbol != manifest.broker_symbol or batch.timeframe != manifest.timeframe:
        raise ValueError("manifest batch metadata mismatch")
    return manifest, batch, digest
