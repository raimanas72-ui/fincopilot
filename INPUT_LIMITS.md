# Upload, import and export limits

Application code enforces these limits for transaction CSVs, GST invoice CSVs, both GSTR-2B comparison CSVs and microphone transcription. Streamlit's server upload ceiling is additionally configured at 8 MiB; it is not the sole check. Existing stored ledger entries are not modified by this change.

| Input | Application limit |
| --- | --- |
| Each CSV | 2 MiB, 1,000 data rows, 256 Unicode characters per field; UTF-8 or UTF-8 with BOM |
| Each recording | 8 MiB and 60 seconds; valid PCM WAV, 8–48 kHz, mono or stereo |
| GSTR-2B fuzzy matching | At most 50,000 costly fuzzy comparisons; narrow the files or turn fuzzy matching off if exceeded |

CSV parsing checks the complete file before a business-data write. It rejects duplicate, missing or unexpected headers, malformed CSV and encoding, wrong field counts, oversize fields and row limits. Transaction and reconciliation dates must be exact `YYYY-MM-DD` calendar dates. Transaction amounts must be positive with at most two decimal places; reconciliation amounts are non-negative with at most two decimal places. Amounts above ₹1 trillion and quantities above one billion are rejected. GST invoice validation also retains its existing explicit tax and date rules. CSV record errors identify their physical source row, including records containing embedded newlines.

Transactions and a shop-scoped fingerprint are committed together under a SQLite write lock. The fingerprint is of validated ordered records, so common newline, BOM and number-format differences do not cause an identical ordered batch to import twice. The GSTR-2B result and its shop-scoped fingerprint are likewise committed together; its fingerprint uses both original files and the matching options. GST invoice imports use the existing shop-scoped batch hash and invoice uniqueness constraints. Duplicate and concurrent tests use separate synthetic accounts. If a write fails, the batch and fingerprint roll back together. A rejected attempt may still produce a failure audit entry. The fingerprints do not cover imports made before this feature, changed row order, or every semantically equivalent re-export; identical-looking transactions within a single file may be legitimate and are not silently removed.

Exception-report CSV downloads escape text beginning with spreadsheet formula characters, including leading whitespace and tabs. Escaping is applied to a copy for export; database values and on-screen results remain unchanged. The application checks WAV metadata and complete frames before loading the speech model. These checks are not malware scanning or a guarantee against every malformed-media decoder issue.

## Measured synthetic boundary inputs

Measurements used temporary SQLite databases, the application Python environment and constructed data at the maximum size and row count. The original input was already in memory when sampling began; working-set sampling can miss brief peaks, and Python `tracemalloc` does not include all native allocations. These are observations for particular inputs, not worst-case guarantees:

| Operation | Input | Sampled working-set increase | Python allocation peak | Result file |
| --- | --- | ---: | ---: | --- |
| Transaction import | 2 MiB, 1,000 rows | 10,543,104 bytes | 10,510,667 bytes | [measurement](verification/upload_memory_20261127_v3.json) |
| GST invoice import | 2 MiB, 1,000 rows | 14,114,816 bytes | 10,510,579 bytes | [measurement](verification/upload_gst_memory_20261127.json) |
| GSTR-2B comparison | Two 2 MiB files, 1,000 rows each | 8,990,720 bytes | 14,555,674 bytes | [measurement](verification/upload_reconciliation_memory_20261127.json) |
| WAV validation | 8 MiB, under 60 seconds | 102,400 bytes in two samples | 8,391,405 bytes | [measurement](verification/upload_audio_memory_20261127_v2.json) |

The audio measurement covers validation only, not the speech model's inference memory. The reconciliation measurement uses matching rows and does not establish worst-case fuzzy-match CPU time; the separate comparison cap bounds similarity calls. Hindi and Kannada messages have automated coverage but should still receive fluent-speaker review.

Reproduce checks from the project root:

```powershell
$appPython = "$env:LOCALAPPDATA\fincopilot-free-venv\Scripts\python.exe"
& $appPython -m unittest discover -s tests -p 'test_upload_safety.py'
& $appPython -m unittest discover -s tests -p 'test_*.py'
& $appPython scripts\measure_upload_memory.py --kind transaction
& $appPython scripts\measure_upload_memory.py --kind gst
& $appPython scripts\measure_upload_memory.py --kind reconciliation
& $appPython scripts\measure_upload_memory.py --kind audio
```

Each measurement creates a new timestamped report and uses a temporary fictional database. A running Streamlit process should be restarted when convenient to load the server configuration and the updated imported modules; no restart or deployment was performed by this work.
