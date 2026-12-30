import base64
import hashlib
from pathlib import Path

import pytest

from app.ops import backup


def test_backup_runner_requires_database_url(monkeypatch):
    monkeypatch.delenv("MEDHOS_DATABASE_URL", raising=False)
    monkeypatch.setenv("MEDHOS_BACKUP_S3_BUCKET", "medhos-backups")
    with pytest.raises(RuntimeError, match="MEDHOS_DATABASE_URL"):
        backup.create_backup()


def test_backup_runner_rejects_non_postgresql_url(monkeypatch):
    monkeypatch.setenv("MEDHOS_DATABASE_URL", "mysql://user:pass@localhost/db")
    monkeypatch.setenv("MEDHOS_BACKUP_S3_BUCKET", "medhos-backups")
    with pytest.raises(RuntimeError, match="PostgreSQL"):
        backup.create_backup()


def test_backup_runner_requires_kms_key_when_selected(monkeypatch):
    monkeypatch.setenv("MEDHOS_DATABASE_URL", "postgresql://user:pass@localhost/db")
    monkeypatch.setenv("MEDHOS_BACKUP_S3_BUCKET", "medhos-backups")
    monkeypatch.setenv("MEDHOS_BACKUP_S3_ENCRYPTION", "aws:kms")
    monkeypatch.delenv("MEDHOS_BACKUP_S3_KMS_KEY_ID", raising=False)
    with pytest.raises(RuntimeError, match="KMS key ID"):
        backup.create_backup()


def test_backup_runner_uploads_and_verifies_checksum(monkeypatch, tmp_path):
    payload = b"medhos-test-database-backup"
    checksum = base64.b64encode(hashlib.sha256(payload).digest()).decode("ascii")
    calls = {}

    class FakeS3:
        def put_object(self, **kwargs):
            calls["put"] = kwargs
            assert kwargs["Body"].read() == payload

        def head_object(self, **kwargs):
            calls["head"] = kwargs
            return {"ContentLength": len(payload), "ChecksumSHA256": checksum}

    monkeypatch.setenv("MEDHOS_DATABASE_URL", "postgresql://demo:secret@db.example:5432/medhos")
    monkeypatch.setenv("MEDHOS_BACKUP_S3_BUCKET", "medhos-backups")
    monkeypatch.setenv("MEDHOS_BACKUP_S3_ENCRYPTION", "AES256")
    monkeypatch.delenv("MEDHOS_BACKUP_S3_KMS_KEY_ID", raising=False)
    monkeypatch.setattr(backup.boto3, "client", lambda *args, **kwargs: FakeS3())

    def fake_run(command, **kwargs):
        assert "secret" not in " ".join(command)
        target = Path(command[command.index("--file") + 1])
        target.write_bytes(payload)

    monkeypatch.setattr(backup.subprocess, "run", fake_run)
    result = backup.create_backup()

    assert result["status"] == "verified_upload"
    assert result["checksum_verified"] is True
    assert result["sha256"] == hashlib.sha256(payload).hexdigest()
    assert calls["put"]["ServerSideEncryption"] == "AES256"
    assert calls["head"]["ChecksumMode"] == "ENABLED"
