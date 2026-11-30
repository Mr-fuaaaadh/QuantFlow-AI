"""Reject known unverified timestamp-normalized trial batches before import.

A missing sidecar is NOT evidence of UTC verification. The current 1.0 batch
format cannot cryptographically attest a timestamp policy or approval; this
check is defense in depth, not a complete provenance gate.
"""
from pathlib import Path


def reject_unverified_timestamp_sidecar(file: Path) -> None:
    if file.is_symlink():
        raise ValueError("Symlinked history batch is not accepted")
    sidecar = file.with_name(file.name + ".timestamp-audit.json")
    if sidecar.exists() or sidecar.is_symlink():
        raise ValueError(
            "Unverified timestamp-normalized batch quarantined: "
            "sidecar requires independent UTC/DST and session review"
        )
