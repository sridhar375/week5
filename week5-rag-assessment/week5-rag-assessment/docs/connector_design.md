# Connector Design: Google Drive Sync

**Scope.** Sync a shared HR folder into the index so that policy changes reach the assistant without manual re-upload.

**Sync schedule.** A Celery beat task runs every 6 hours (`crontab(minute=0, hour="*/6")`) and can be triggered on demand through `POST /ingest`.

**last_synced_at logic.**
1. Read `last_synced_at` from the stored sync state (the maximum value across chunks, or a dedicated state record).
2. Query Drive for files with `modifiedTime > last_synced_at`.
3. Download each changed file to `data/docs/`, then run the same SHA-256 check used in ingestion. Files whose hash is unchanged are skipped even if Drive reports a modification time change.
4. Files that are trashed in Drive are removed from the manifest and their chunks are dropped.
5. Set `last_synced_at` to the start time of the sync, not its end, so that edits made during the run are picked up next time.

**Access.** Drive permissions are mapped to `allowed_roles` in `data/access.json`. A file shared only with HR is tagged `["hr"]`, so the retrieval filter excludes it for employees.

**Failure handling.** Each file is processed independently. A failed download is logged and retried on the next run; the previous version of that file remains searchable until a newer version is indexed.
