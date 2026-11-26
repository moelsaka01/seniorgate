# SEC-215

Fixed in this change (applied in the next maintenance window): backups (14 days), not publicly accessible,
Multi-AZ, deletion protection, final snapshot, `prevent_destroy`.

**Encryption at rest is NOT flipped in place.** Setting `storage_encrypted = true` on an existing RDS instance
forces Terraform to destroy and recreate it (2 TB of live data). Plan instead:
1. Take a snapshot and copy it with a KMS key (encrypted snapshot copy).
2. Restore a new encrypted instance from it; keep it in sync (logical replication / DMS).
3. Cut over in a maintenance window, then retire the old instance.
