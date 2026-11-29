"""Phase 1.8 dry-run gating; no external connections or production secrets."""
import os

from tools.integration_readiness import database_target_safe, readiness_report


def prepare(tmp_path):
    inbox = tmp_path / "inbox"
    spool = tmp_path / "spool"
    inbox.mkdir(mode=0o700)
    spool.mkdir(mode=0o700)
    hmac_key = tmp_path / "secret.hmac"
    ssh_key = tmp_path / "identity"
    known_hosts = tmp_path / "known_hosts"
    hmac_key.write_bytes(b"k" * 40)
    ssh_key.write_text("dummy identity for offline validation")
    known_hosts.write_text("pinned-host-key-placeholder")
    if os.name == "posix":
        for path in (hmac_key, ssh_key, known_hosts):
            path.chmod(0o600)
    return inbox, spool, hmac_key, ssh_key, known_hosts


def report(tmp_path, *, url="postgresql+psycopg://operator:dummy@localhost/quantflow_demo_isolated"):
    inbox, spool, hmac_key, ssh_key, hosts = prepare(tmp_path)
    return readiness_report(
        inbox=inbox, spool=spool, hmac_key=hmac_key,
        ssh_key=ssh_key, known_hosts=hosts, database_url=url,
    )


def test_offline_structure_can_pass_without_connecting(tmp_path):
    response = report(tmp_path)
    assert response["ready_for_manual_review"]
    assert all(value == "PASS" for value in response["checks"].values())
    assert "dummy" not in str(response)
    assert "localhost" not in str(response)


def test_refuse_non_quantflow_and_ci_targets():
    assert not database_target_safe("postgresql+psycopg://x:y@localhost/vcareweb")
    assert not database_target_safe("postgresql+psycopg://x:y@localhost/quantflow_ci")
    assert not database_target_safe("sqlite:////tmp/quantflow_demo.db")
    assert not database_target_safe("postgresql+psycopg://x:y@localhost/quantflow_production")
    assert not database_target_safe("invalid://secret")
    assert not database_target_safe(None)


def test_refuse_public_private_paths(tmp_path):
    inbox, spool, key, ssh, known_hosts = prepare(tmp_path)
    if os.name == "posix":
        inbox.chmod(0o755)
        key.chmod(0o644)
    response = readiness_report(
        inbox=inbox, spool=spool, hmac_key=key, ssh_key=ssh,
        known_hosts=known_hosts,
        database_url="postgresql+psycopg://u:p@localhost/quantflow_demo_isolated",
    )
    if os.name == "posix":
        assert not response["ready_for_manual_review"]
        assert response["checks"]["private_inbox"] == "FAIL"
        assert response["checks"]["key_file"] == "FAIL"


def test_refuse_symlink_private_key(tmp_path):
    inbox, spool, key, ssh, known_hosts = prepare(tmp_path)
    fake = tmp_path / "key-link"
    fake.symlink_to(key)
    response = readiness_report(
        inbox=inbox, spool=spool, hmac_key=fake, ssh_key=ssh,
        known_hosts=known_hosts,
        database_url="postgresql+psycopg://u:p@localhost/quantflow_demo_isolated",
    )
    assert response["checks"]["key_file"] == "FAIL"


def test_refuse_same_spool_and_inbox(tmp_path):
    inbox, spool, key, ssh, known_hosts = prepare(tmp_path)
    response = readiness_report(
        inbox=inbox, spool=inbox, hmac_key=key, ssh_key=ssh,
        known_hosts=known_hosts,
        database_url="postgresql+psycopg://u:p@localhost/quantflow_demo_isolated",
    )
    assert not response["ready_for_manual_review"]


def test_missing_host_file_fails_without_echoing_secret(tmp_path):
    inbox, spool, key, ssh, known_hosts = prepare(tmp_path)
    known_hosts.unlink()
    response = readiness_report(
        inbox=inbox, spool=spool, hmac_key=key, ssh_key=ssh,
        known_hosts=known_hosts, database_url=None,
    )
    assert response["checks"]["known_hosts"] == "FAIL"
    assert response["checks"]["database_url"] == "FAIL"
