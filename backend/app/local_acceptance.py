"""Read-only Phase 1.11 local MT5 DEMO history acceptance evidence.

This reports deterministic file/schema/audit/gap findings, never grants
research acceptance or verifies a broker's UTC convention automatically.
No network, database, broker connection, mutation or trading.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import json

from app.data_quality import TIMEFRAME_SECONDS, assess_batch
from app.session_context import classify_gap
from app.history_store import MAX_BATCH_BYTES, load_batch_file
from app.history_models import HistoryBatch


MAX_AUDIT_BYTES = 3_000_000


def _utc(value: str) -> datetime:
    stamp = datetime.fromisoformat(value)
    if stamp.utcoffset() != timedelta(0):
        raise ValueError("timestamp must be explicit UTC")
    return stamp


def _audit_rows(path: Path) -> list[dict]:
    if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= MAX_AUDIT_BYTES:
        raise ValueError("missing, symlinked or oversized private timestamp audit")
    obj = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(obj, dict) or obj.get("policy") != "explicit-eet-eest-wall-clock":
        raise ValueError("unexpected timestamp policy")
    if not isinstance(obj.get("records"), list):
        raise ValueError("missing timestamp audit rows")
    return obj["records"]


def inspect_local_batch(path: Path, *, now: datetime | None = None) -> dict:
    """Return redacted per-file findings, fail closed on unverifiable audit rows.

    All UTC correction records are *hypothetical* until independently
    corroborated against broker/exchange time evidence.
    """
    result = {
        "name": path.name, "schema_ok": False, "audit_ok": False,
        "quality_issues": [], "gaps": [], "records": 0,
        "candidate_for_manual_review": False,
        "independent_utc_verified": False, "accepted_for_research": False,
        "reason": "INVALID_BATCH_OR_AUDIT",
    }
    try:
        if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= MAX_BATCH_BYTES:
            raise ValueError("missing, symlinked or oversized history batch")
        batch, _ = load_batch_file(path)
        result["schema_ok"] = True
        result["symbol"] = batch.broker_symbol
        result["timeframe"] = batch.timeframe
        result["records"] = len(batch.records)
        audit_path = path.with_name(path.name + ".timestamp-audit.json")
        audit = _audit_rows(audit_path)
        if len(audit) != len(batch.records):
            raise ValueError("audit record count mismatch")
        for original, record in zip(audit, batch.records):
            if not isinstance(original, dict) or set(original) != {
                "raw_time_utc_interpretation", "normalized_time_utc", "assumed_offset_hours"
            }:
                raise ValueError("invalid audit row")
            raw = _utc(original["raw_time_utc_interpretation"])
            norm = _utc(original["normalized_time_utc"])
            if original["assumed_offset_hours"] not in (2, 3) or isinstance(original["assumed_offset_hours"], bool):
                raise ValueError("invalid broker offset")
            if raw - norm != timedelta(hours=original["assumed_offset_hours"]):
                raise ValueError("raw/normalized time mismatch")
            if norm != record.time_utc:
                raise ValueError("normalized audit and batch disagree")
            if batch.timeframe == "TICK" and abs(record.time_msc / 1000 - norm.timestamp()) > 1.001:
                raise ValueError("corrected millisecond epoch mismatch")
        result["audit_ok"] = True
        quality = assess_batch(batch, now=now)
        result["quality_issues"] = [
            {"code": issue.code, "severity": issue.severity, "index": issue.record_index}
            for issue in quality.issues
        ]
        if batch.timeframe != "TICK":
            expected_seconds = TIMEFRAME_SECONDS[batch.timeframe]
            for a, b in zip(batch.records, batch.records[1:]):
                gap_seconds = int((b.time_utc - a.time_utc).total_seconds())
                if gap_seconds > 3 * expected_seconds:
                    result["gaps"].append({
                        "start_utc": a.time_utc.isoformat(),
                        "end_utc": b.time_utc.isoformat(),
                        "duration_minutes": gap_seconds // 60,
                        "classification": "REQUIRES_BROKER_SESSION_EVIDENCE",
                        "session_context": classify_gap(batch.broker_symbol, a.time_utc, b.time_utc),
                    })
        result["candidate_for_manual_review"] = True
        result["reason"] = "PENDING_INDEPENDENT_UTC_AND_SESSION_EVIDENCE"
    except (OSError, ValueError, TypeError, KeyError, OverflowError, json.JSONDecodeError) as exc:
        # Report a generic error only; file contents / absolute paths are private.
        result["reason"] = "INVALID_BATCH_OR_AUDIT"
    return result


def inspect_local_files(paths: list[Path], *, now: datetime | None = None) -> dict:
    if not paths or len(paths) > 10:
        raise ValueError("1 to 10 local batches required")
    current = now or datetime.now(timezone.utc)
    if current.utcoffset() != timedelta(0):
        raise ValueError("now must be explicit UTC")
    results = [inspect_local_batch(path, now=current) for path in paths]
    return {
        "kind": "quantflow.phase_1_11_local_acceptance",
        "schema_version": 1, "files": results,
        "ready_for_operator_evidence_review": all(r["candidate_for_manual_review"] for r in results),
        "accepted_for_research": False,
        "database_import_authorized": False,
        "approved_for_trading": False,
        "writes_performed": False,
        "next_gate": "INDEPENDENT_BROKER_UTC_AND_HOLIDAY_SESSION_EVIDENCE",
    }
