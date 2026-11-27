# Multi-turn synthetic advisor addition v1.0.0

`data/advisor_datasets/retail_multiturn_v1.0.0` is a separate, fictional addition to the existing contract export. It contains 24 conversations from eight authored situations, each in English, Hindi and Kannada. There are no generated numeric variations. The eight openings share four conversation structures, so the cases are closely related and do not demonstrate broad generalization. All advice and translations are **awaiting accounting and fluent-language review**. The [review pack](MULTITURN_REVIEW_PACK.md) shows the conversations and their tool results.

| Family | Train conversations | Validation conversations | Test additions | Total |
| --- | ---: | ---: | ---: | ---: |
| Missing reserve and follow-up | 3 | 3 | 0 | 6 |
| Corrected reserve assumption | 3 | 3 | 0 | 6 |
| Sales, receipts and earlier balances | 3 | 3 | 0 | 6 |
| Refusal followed by duplicate review | 3 | 3 | 0 | 6 |
| **Total** | **12** | **12** | **0** | **24** |

Each split has four fictional situations and four conversations per language. There are 45 supervised steps in each split. The original export's 228 held-out test conversations and their existing file remain unchanged; its test checksum is recorded in the new manifest. No new test examples have been created. Original train and validation files also remain unchanged. To form a later candidate corpus, keep this addition and the original files versioned and explicitly combine only their `train` and `validation` steps; never include fixture or metadata fields in model input. Human review is still required before such an experiment.

Each JSONL training step contains `prompt` and `completion`. The prompt is constructed incrementally; later owner answers appear only after the clarification or earlier answer. Tool requests use implemented `read_only_affordability`, `read_only_sales_vs_cash`, or `read_only_duplicates` with account scope provided by the application. Tool outputs are produced by the actual code on isolated fictional records. Reserve amounts are owner assumptions, and receipt attribution is explicitly owner-supplied; neither is silently represented as a verified ledger fact. Duplicate matching is only a review flag. The unsupported deletion is refused and no write tool is called.

The proposed dataset response envelope extends the earlier training contract with `{"type":"refusal","text":"..."}` alongside `tool_request`, `clarification` and `final`. This is supervision material, not a claim that the current app accepts generic model-driven tool calls. Before training or use, an adapter and validation for any new protocol would need separate implementation and review.

The checker verifies generated content and checksums, known tool names and signatures, strictly ordered conversation prefixes, required follow-up facts, cross-language arguments and synthetic records, independent Decimal arithmetic, source IDs and original dataset checksums. It checks exact and number-normalized opening questions against the earlier export and all original v0.2.1 splits. This heuristic cannot detect semantic paraphrases or establish accounting or language quality. The source dataset contains overlapping family patterns, and the tiny additions use similar financial structures across train and validation. An independently authored, unfamiliar-task test remains necessary.

Reproduce from the project root:

```powershell
$appPython = "$env:LOCALAPPDATA\fincopilot-free-venv\Scripts\python.exe"
& $appPython scripts\build_multiturn_advisor_dataset.py verify
& $appPython scripts\retail_training_export.py verify
& $appPython -m unittest discover -s tests -p 'test_multiturn_advisor_dataset.py'
& $appPython -m unittest discover -s tests -p 'test_retail_advisor_tools.py'
& $appPython -m unittest discover -s tests -p 'test_retail_dataset_integration.py'
```

`build` creates the version directory only when absent; it refuses to overwrite it. Calculations patch the ledger reader and business context to synthetic in-memory fixtures, and explicitly reject SQLite connections. No accounts or proposals are read or changed. No model download, training, deployment or Ollama modification occurred.
