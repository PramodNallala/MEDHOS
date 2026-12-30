"""Create and verify encrypted PostgreSQL backups in S3-compatible storage.

This command is intended for a secured scheduler/operations environment. It is not
invoked by an HTTP request and never exposes database credentials in command-line args.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import subprocess
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

import boto3
from sqlalchemy.engine import make_url


def _required_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Required backup setting {name} is missing")
    return value


def create_backup() -> dict[str, object]:
    database_url = _required_env("MEDHOS_DATABASE_URL")
    bucket = _required_env("MEDHOS_BACKUP_S3_BUCKET")
    region = os.environ.get("MEDHOS_BACKUP_S3_REGION", "us-east-1")
    endpoint_url = os.environ.get("MEDHOS_BACKUP_S3_ENDPOINT_URL") or None
    encryption = os.environ.get("MEDHOS_BACKUP_S3_ENCRYPTION", "AES256").upper()
    kms_key_id = os.environ.get("MEDHOS_BACKUP_S3_KMS_KEY_ID", "").strip()

    if encryption not in {"AES256", "AWS:KMS"}:
        raise RuntimeError("MEDHOS_BACKUP_S3_ENCRYPTION must be AES256 or aws:kms")
    if encryption == "AWS:KMS" and not kms_key_id:
        raise RuntimeError("A KMS key ID is required for aws:kms encryption")

    url = make_url(database_url)
    if url.drivername not in {"postgresql", "postgresql+asyncpg", "postgresql+psycopg"}:
        raise RuntimeError("Backup runner supports PostgreSQL database URLs only")
    if not url.host or not url.database or not url.username:
        raise RuntimeError("Database URL must include host, database and username")

    timestamp = datetime.now(timezone.utc)
    backup_id = str(uuid.uuid4())
    object_key = f"medhos/postgresql/{timestamp:%Y/%m/%d}/{timestamp:%H%M%S}-{backup_id}.dump"

    client_kwargs: dict[str, object] = {"region_name": region}
    if endpoint_url:
        client_kwargs["endpoint_url"] = endpoint_url
    access_key = os.environ.get("MEDHOS_BACKUP_S3_ACCESS_KEY_ID")
    secret_key = os.environ.get("MEDHOS_BACKUP_S3_SECRET_ACCESS_KEY")
    if bool(access_key) != bool(secret_key):
        raise RuntimeError("Both S3 access key ID and secret access key must be configured together")
    if access_key and secret_key:
        client_kwargs["aws_access_key_id"] = access_key
        client_kwargs["aws_secret_access_key"] = secret_key

    pg_env = os.environ.copy()
    password = url.password
    if password:
        pg_env["PGPASSWORD"] = password
    pg_env["PGCONNECT_TIMEOUT"] = os.environ.get("MEDHOS_BACKUP_CONNECT_TIMEOUT", "15")

    with tempfile.TemporaryDirectory(prefix="medhos-backup-") as temp_dir:
        dump_path = Path(temp_dir) / "medhos.dump"
        command = [
            os.environ.get("MEDHOS_PG_DUMP_BIN", "pg_dump"),
            "--format=custom",
            "--no-owner",
            "--no-acl",
            "--host", url.host,
            "--port", str(url.port or 5432),
            "--username", url.username,
            "--dbname", url.database,
            "--file", str(dump_path),
        ]
        sslmode = (url.query or {}).get("sslmode")
        if sslmode:
            command.extend(["--sslmode", str(sslmode)])
        timeout = int(os.environ.get("MEDHOS_BACKUP_TIMEOUT_SECONDS", "1800"))
        if timeout < 30 or timeout > 86400:
            raise RuntimeError("Backup timeout must be between 30 and 86400 seconds")

        subprocess.run(command, env=pg_env, check=True, capture_output=True, text=True, timeout=timeout)
        if not dump_path.is_file() or dump_path.stat().st_size == 0:
            raise RuntimeError("pg_dump completed without producing a non-empty backup")

        digest = hashlib.sha256()
        with dump_path.open("rb") as backup_file:
            for chunk in iter(lambda: backup_file.read(1024 * 1024), b""):
                digest.update(chunk)
        sha256_hex = digest.hexdigest()
        sha256_b64 = base64.b64encode(digest.digest()).decode("ascii")
        size_bytes = dump_path.stat().st_size

        client = boto3.client("s3", **client_kwargs)
        put_args: dict[str, object] = {
            "Bucket": bucket,
            "Key": object_key,
            "Body": dump_path.open("rb"),
            "ContentLength": size_bytes,
            "ChecksumSHA256": sha256_b64,
            "ServerSideEncryption": "aws:kms" if encryption == "AWS:KMS" else "AES256",
            "Metadata": {"medhos-backup-id": backup_id, "sha256": sha256_hex},
        }
        if encryption == "AWS:KMS":
            put_args["SSEKMSKeyId"] = kms_key_id
        try:
            client.put_object(**put_args)
        finally:
            put_args["Body"].close()

        head = client.head_object(Bucket=bucket, Key=object_key, ChecksumMode="ENABLED")
        if int(head.get("ContentLength", -1)) != size_bytes:
            raise RuntimeError("Uploaded backup size verification failed")
        returned_checksum = head.get("ChecksumSHA256")
        if returned_checksum and returned_checksum != sha256_b64:
            raise RuntimeError("Uploaded backup SHA-256 verification failed")

    return {
        "status": "verified_upload" if bool(returned_checksum) else "uploaded",
        "backup_id": backup_id,
        "bucket": bucket,
        "object_key": object_key,
        "size_bytes": size_bytes,
        "sha256": sha256_hex,
        "encryption": "aws:kms" if encryption == "AWS:KMS" else "AES256",
        "checksum_verified": bool(returned_checksum),
        "created_at": timestamp.isoformat(),
    }


def main() -> int:
    result = create_backup()
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
