# Local data inventory and recovery

This describes the current implementation, not an assurance that a machine is secure or that a retention policy is approved. No historical records were deleted in this work.

| Data | Location and current retention | Readers and copies |
| --- | --- | --- |
| Accounts, Argon2 hashes, shop profile, login attempts, ledger, GST invoices, reconciliations, voice proposals and audit entries | `FINANCE_DB`, or `data/finance.db` by default; no automatic expiry. The configured path may differ for each running process. | The local app process and anyone with OS access to the database; app queries are scoped to the authenticated business. An OS administrator or another process with file access is outside that boundary. The database is not itself encrypted. |
| Advisor messages, questions, results and assumptions | `advisor_conversations.db` alongside the resolved ledger database; indefinite. | Account-scoped conversation queries; local OS/file readers can read the SQLite contents directly. |
| Speech transcript and extracted fields | A submitted transaction proposal persists its transcript and parsed fields in `voice_proposals`, including cancelled proposals; indefinite. Questions can remain in advisor history or the active session. | Account-scoped app access and OS/file readers. Historical audit rows may also contain transcripts or answers. New diagnostic audit entries avoid copying these fields. |
| Generated speech and uploads | Generated WAV and uploaded bytes are handled in memory; no application-created upload or speech temporary files were found. Owned speech buffers now close on success and errors. Session state and the browser can hold generated audio; Streamlit manages the upload widget and may keep its bytes until the widget/session is removed. No immediate memory erasure is guaranteed. | The active session, browser and app process. The audio cache digest includes account, language, voice and text; logout/expiry clears session state. Browser, OS, Streamlit or third-party components may cache or page memory outside app control. |
| Import previews and errors | Previews and source data may remain in the active Streamlit widget/session until cleared or the session ends. Successful imported rows and reconciliation/GST results are retained in SQLite; new failed-import audit events keep only category and optional row number. | The authenticated session, app process and OS readers. Validation errors are displayed without arbitrary exception payloads. Financial audit entries retain traceability, including transaction fields where already needed. |
| Migration backups | SQLite snapshots adjacent to the ledger, named `*_before_accounts_*`, `*_before_legacy_upgrade_*`, `*_before_gst_import_*`, `*_before_language_*` and `*_before_tour_*`, timestamped; no automatic expiry. | Same directory's OS permissions; these are independent unencrypted SQLite copies and can contain old credentials, financial data and audit history. Separate advisor DB is not included by those migrations. Sync services may replicate the directory and retain versions. |

The inspected database, advisor database and sampled backups inherit Windows ACLs; sampled ACLs did not contain a direct allow entry for Everyone, Authenticated Users or BUILTIN\\Users. This is not a complete effective-access audit: nested groups, owner, administrators, sync clients and parent permissions also matter. Encryption status could not be verified with the current process. The workspace is under OneDrive, so review account access, synchronization and version retention; volume encryption alone does not encrypt copies after an authorized sync client reads them.

Local question classification and transaction extraction can send the owner's text to the Ollama service on `localhost:11434`; the local process can read its requests and may have its own logs and retention outside this application's control. The app does not guarantee secure memory wiping, and OS paging, crash dumps, browser caches, backups and third-party logs can retain copies. Model files and environments are not the financial databases but have their own ordinary OS access controls.

## Windows protection

1. Before using real data, use an owner-controlled Windows account and a directory restricted to that account and necessary administrators. Inspect effective access to the directory, database, backup files and their parents in Windows Security properties. If using OneDrive, explicitly decide whether cloud sync and its retention are acceptable.
2. Turn on Windows Device Encryption or BitLocker for the volume holding **both** databases and backups, following [Microsoft's Device Encryption instructions](https://support.microsoft.com/en-us/windows/security/encryption/device-encryption-in-windows) and [BitLocker guidance](https://learn.microsoft.com/en-us/windows/security/operating-system-security/data-protection/bitlocker/). Verify protection and encryption completion in Windows settings or an appropriately authorized `Get-BitLockerVolume`. Store the recovery key separately in the owner's approved secure recovery location, not in this repository or next to the backups. An unlocked drive is readable by authorized local processes; this is not application-level encryption.
3. Store additional backups on an independently encrypted external volume, such as an appropriately configured BitLocker To Go drive. Verify that destination encryption is active **before** writing. Protect and test access to its recovery credentials separately. No encryption key is generated or embedded by the app.

## Backup and restore

Stop the app and other writers first, so the ledger and advisor databases represent the same point in time. The SQLite backup API snapshots each file consistently, but these two separate snapshots are not a cross-database atomic transaction. Use new unique filenames in an already protected directory; never overwrite an existing file. The script checks SQLite integrity and deletes its newly created destination if an error occurs, but it does not encrypt or change Windows ACLs. File permissions inherit from the destination directory on Windows.

```powershell
$py = "$env:LOCALAPPDATA\fincopilot-free-venv\Scripts\python.exe"
& $py scripts\sqlite_snapshot.py backup 'C:\path\finance.db' 'E:\protected\finance-YYYYMMDD.db'
& $py scripts\sqlite_snapshot.py backup 'C:\path\advisor_conversations.db' 'E:\protected\advisor-YYYYMMDD.db'
```

For a restore rehearsal, create a new protected empty directory and restore each backup to the expected names:

```powershell
& $py scripts\sqlite_snapshot.py restore 'E:\protected\finance-YYYYMMDD.db' 'C:\protected\restore-check\finance.db'
& $py scripts\sqlite_snapshot.py restore 'E:\protected\advisor-YYYYMMDD.db' 'C:\protected\restore-check\advisor_conversations.db'
```

Verify SQLite integrity, account ownership, expected counts and audit continuity in an isolated environment before any production recovery. The included automated rehearsal uses fictional accounts and does not expose or alter real records. Replacing a production database is a separate owner-approved operation: stop writers, take a fresh protected snapshot first, compare the backup's date with later business changes, and follow a reviewed recovery plan. Restoring an older snapshot can lose newer work; restoring only one file may mismatch conversations and ledger records.

## Retention proposal — not implemented

Subject to owner, accountant and legal review: clear temporary session audio and uploads at session end; consider deleting draft transcripts and cancelled proposals after 30 days, retaining linked confirmed evidence only as needed; consider a 90-day advisor conversation period with an owner export/delete workflow; keep failed-upload category and row diagnostics for 30 days without file contents; maintain encrypted daily backups for 30 days and monthly backups for 12 months, with longer financial/audit retention set by applicable obligations. Review cloud versions and recovery replicas as well. These are proposals, not legal determinations or scheduled deletion. Existing data and historical audit entries require a separate reviewable migration and backup before any deletion.

Run the focused synthetic checks with `python -m unittest discover -s tests -p test_storage_privacy.py`; run all tests with `python -m unittest discover -s tests -p "test_*.py"` in the app environment.
