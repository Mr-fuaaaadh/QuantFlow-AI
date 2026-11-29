"""Bounded operator-driven, crash-recoverable local queue for signed MT5 demo files.

A dedicated private spool holds immutable snapshot copies after signed validation.
SQLite journal and atomic rename keep queue entries durable across process restarts.
No background daemon, network listener, broker access, or order submission.
Single-operator invocation only; claim leases recover after process crashes.
"""
import hashlib
import json
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.sync_package import MAX_MANIFEST_BYTES, verify_package
from app.history_store import MAX_BATCH_BYTES


def _private_spool(root: Path) -> Path:
    if root.is_symlink():
        raise ValueError("spool root cannot be a symlink")
    root = root.resolve()
    if root.exists() and root.is_symlink():
        raise ValueError("spool root cannot be a symlink")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not root.is_dir():
        raise ValueError("spool must be a directory")
    if os.name == "posix" and root.stat().st_mode & 0o077:
        raise ValueError("spool must not be accessible to group or other users")
    return root


@contextmanager
def _connect(root: Path):
    db = sqlite3.connect(root / "queue.sqlite3", timeout=10, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA busy_timeout=10000")
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=FULL")
    db.execute("""CREATE TABLE IF NOT EXISTS queue (
       digest TEXT PRIMARY KEY,
       source_id TEXT NOT NULL,
       broker_label TEXT NOT NULL,
       filename TEXT NOT NULL,
       status TEXT NOT NULL CHECK(status IN ('PENDING','PROCESSING','DONE','FAILED')),
       attempts INTEGER NOT NULL DEFAULT 0,
       not_before REAL NOT NULL,
       lease_until REAL,
       error_code TEXT,
       created_at REAL NOT NULL,
       completed_at REAL
    )""")
    try:
        yield db
    finally:
        db.close()


def _atomic_write(path: Path, content: bytes) -> None:
    temp = path.with_name("." + secrets.token_hex(12) + ".tmp")
    try:
        with temp.open("xb") as out:
            if os.name == "posix":
                os.chmod(temp, 0o600)
            out.write(content)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temp, path)
        if os.name == "posix":
            folder_fd = os.open(str(path.parent), os.O_DIRECTORY)
            try:
                os.fsync(folder_fd)
            finally:
                os.close(folder_fd)
    finally:
        temp.unlink(missing_ok=True)


def enqueue(
    root: Path, batch: Path, manifest: Path, key_file: Path, *,
    source_id: str, broker_label: str, now: datetime | None = None,
) -> dict:
    """Verify first, snapshot to private local spool, then commit SQLite receipt."""
    root = _private_spool(root)
    signed, _, digest = verify_package(
        batch, manifest, key_file,
        expected_source_id=source_id, expected_broker_label=broker_label, now=now,
    )
    if batch.stat().st_size > MAX_BATCH_BYTES or manifest.stat().st_size > MAX_MANIFEST_BYTES:
        raise ValueError("oversized input")
    current = (now or datetime.now(timezone.utc)).timestamp()
    data = batch.read_bytes()
    envelope = manifest.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("source batch changed while staging")
    # Use the exact byte sequence verified during stage. Manifest signature
    # will be checked again when processed; spool is private operator-controlled.
    target = root / digest
    target.mkdir(mode=0o700, exist_ok=True)
    if target.is_symlink():
        raise ValueError("spool job cannot be symlink")
    # Never overwrite an already queued snapshot; immutable job bytes are
    # crucial while a claim is being processed.
    with _connect(root) as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT status FROM queue WHERE digest=?", (digest,)).fetchone()
        if row is None:
            if (target / signed.filename).exists() or (target / "manifest.json").exists():
                raise ValueError("unregistered existing spool files; quarantine for manual inspection")
            _atomic_write(target / signed.filename, data)
            _atomic_write(target / "manifest.json", envelope)
            db.execute(
                """INSERT INTO queue
                 (digest,source_id,broker_label,filename,status,not_before,created_at)
                 VALUES (?,?,?,?,'PENDING',?,?)""",
                (digest, source_id, broker_label, signed.filename, current, current),
            )
            result = "PENDING"
        else:
            result = row["status"]
        db.execute("COMMIT")
    return {"digest": digest, "status": result}


def claim_next(root: Path, *, now: float | None = None, lease_seconds: int = 120,
               max_attempts: int = 3):
    """Atomic SQLite lease; expired PROCESSING jobs are eligible for recovery."""
    if lease_seconds < 1 or max_attempts < 1:
        raise ValueError("lease_seconds and max_attempts must be positive")
    root = _private_spool(root)
    now = time.time() if now is None else now
    with _connect(root) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            """UPDATE queue SET status='FAILED', lease_until=NULL,
               error_code='LEASE_RETRIES_EXHAUSTED'
               WHERE status='PROCESSING' AND attempts>=?
               AND lease_until<=?""",
            (max_attempts, now),
        )
        row = db.execute(
            """SELECT * FROM queue WHERE
                (status='PENDING' AND not_before<=? AND attempts<?)
                 OR (status='PROCESSING' AND lease_until<=? AND attempts<?)
                ORDER BY created_at ASC LIMIT 1""",
            (now, max_attempts, now, max_attempts),
        ).fetchone()
        if row is None:
            db.execute("COMMIT")
            return None
        db.execute(
            """UPDATE queue SET status='PROCESSING',attempts=attempts+1,
               lease_until=? WHERE digest=?""",
            (now+lease_seconds, row["digest"]),
        )
        db.execute("COMMIT")
        return dict(row) | {"attempts": row["attempts"]+1}


def finish(root: Path, digest: str, *, success: bool, attempts: int,
           error_code: str | None = None, now: float | None = None,
           max_attempts: int = 3) -> str:
    """Commit a bounded retry decision; never queue permanent failures forever."""
    now = time.time() if now is None else now
    if max_attempts < 1:
        raise ValueError("max_attempts must be positive")
    if success:
        state, next_at, completed = "DONE", now, now
    elif attempts >= max_attempts:
        state, next_at, completed = "FAILED", now, None
    else:
        state, next_at, completed = "PENDING", now + min(60 * (2 ** (attempts - 1)), 3600), None
    with _connect(_private_spool(root)) as db:
        db.execute("BEGIN IMMEDIATE")
        result = db.execute(
            """UPDATE queue SET status=?,not_before=?,lease_until=NULL,
               error_code=?,completed_at=? WHERE digest=? AND
               status='PROCESSING' AND attempts=?""",
            (state, next_at, error_code, completed, digest, attempts),
        )
        if result.rowcount != 1:
            db.execute("ROLLBACK")
            raise RuntimeError("Lease is no longer owned by this worker")
        db.execute("COMMIT")
    return state


def status(root: Path) -> dict:
    with _connect(_private_spool(root)) as db:
        rows = db.execute("SELECT status,COUNT(*) AS total FROM queue GROUP BY status").fetchall()
    counts = {name: 0 for name in ("PENDING", "PROCESSING", "DONE", "FAILED")}
    counts.update({row["status"]: row["total"] for row in rows})
    return {"queue": counts, "total": sum(counts.values())}
