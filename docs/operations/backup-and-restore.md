# MEDHOS PostgreSQL backup and restore operations

## Current capability

The repository includes an executable PostgreSQL backup runner at
`backend/app/ops/backup.py`. It creates a custom-format `pg_dump`, uploads it
to an S3-compatible bucket using server-side encryption, and checks the stored
object length and (when the provider returns it) SHA-256 checksum.

This is not a managed backup service. A deployment operator must provide the
PostgreSQL client binary, object storage, credentials, scheduling, alerting,
retention/lifecycle policy, and a tested restore environment. No production
backup is considered active until those are configured and observed.

## Required environment

- `MEDHOS_DATABASE_URL`: PostgreSQL connection URL. Supply through a secret manager.
- `MEDHOS_BACKUP_S3_BUCKET`: private bucket dedicated to backups.
- `MEDHOS_BACKUP_S3_REGION`: region; defaults to `us-east-1`.
- `MEDHOS_BACKUP_S3_ENDPOINT_URL`: optional S3-compatible endpoint.
- `MEDHOS_BACKUP_S3_ENCRYPTION`: `AES256` (default) or `aws:kms`.
- `MEDHOS_BACKUP_S3_KMS_KEY_ID`: required for `aws:kms`.
- `MEDHOS_BACKUP_S3_ACCESS_KEY_ID` and `MEDHOS_BACKUP_S3_SECRET_ACCESS_KEY`: optional pair. Prefer workload identity/instance roles where supported.
- `MEDHOS_PG_DUMP_BIN`: optional path to `pg_dump`; defaults to `pg_dump`.
- `MEDHOS_BACKUP_TIMEOUT_SECONDS`: optional timeout; defaults to 1800.

## Run

From the repository's `backend` directory, after installing project dependencies
and PostgreSQL client tools:

```bash
python -m app.ops.backup
```

The command prints a JSON receipt only after upload and object-size verification.
A missing checksum in the provider's HEAD response is reported as
`checksum_verified: false`; operators must not interpret that as independent
end-to-end integrity verification.

## Scheduling and alerting

Run the command from a dedicated operations runner using a scheduler such as
Kubernetes CronJob, a managed scheduler, or a protected host cron. Do not run
backup subprocesses inside the public API process. Capture the command exit
code and JSON receipt in centralized monitoring, alert on missed schedules and
non-zero exits, and alert if the latest successful backup exceeds the agreed RPO.

Use a unique, least-privilege storage identity restricted to the backup prefix.
Enable bucket versioning and an explicit lifecycle/retention policy. Deny public
access, require TLS, and use KMS-managed keys when required by the institution's
security policy. Keep backup credentials out of source control and application
logs.

## Restore drill (required before production reliance)

1. Select a backup object and verify its recorded checksum using the storage
   provider's supported checksum mechanism.
2. Restore into an isolated PostgreSQL environment using
   `pg_restore --clean --if-exists --no-owner --no-acl`.
3. Run Alembic migration status and application integrity checks.
4. Validate representative student, attendance, results, fee and audit records.
5. Record measured recovery time, data timestamp, findings and sign-off in the
   MEDHOS recovery exercise register.
6. Never test a restore against the production database.

## Known limitations

The runner currently uploads a new backup and verifies object length plus the
provider-returned SHA-256 checksum when available. It does not yet register
backup receipts in the MEDHOS database, enforce retention, schedule itself,
perform restore drills, or send alerts. Those are separate operational
integrations and must be implemented before claiming automated production DR.
