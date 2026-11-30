"""Compatibility fixture for legacy synthetic storage tests only.

These tests validate storage semantics, not the new approval gate. The new
test_import_approval.py exercises the REAL gate without mocking it.
"""
import pytest


@pytest.fixture
def legacy_synthetic_import(monkeypatch):
    monkeypatch.setattr("app.history_store.verify_digest_binding",
                        lambda batch, digest, raw_bytes: None)
    monkeypatch.setattr("app.history_store.require_import_approval",
                        lambda digest, symbol, timeframe: None)
