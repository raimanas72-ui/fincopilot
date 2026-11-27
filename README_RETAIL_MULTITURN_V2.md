# Diverse multi-turn retail advisor dataset v2.0.0

This separate synthetic package adds ten manually specified shop situations and three language variants each. No numerical variations were generated. The ten labels below describe **ten distinct authored conversation flows**; they are not a claim of ten statistically independent task families or broad capability. All 30 conversations and their accounting advice and Hindi/Kannada text are **pending human review**.

| Situation / flow | Family | Split | Language variants |
| --- | --- | --- | ---: |
| D01: cash and reserve supplied in separate turns | Affordability | train | 3 |
| D02: ledger movement, then owner-supplied opening cash | Incomplete opening balance | validation | 3 |
| D03: allocate a recorded partial receipt to one customer's sale | Customer-specific dues | train | 3 |
| D04: choose an earlier sale and preview a partial payment | Payment allocation | test | 3 |
| D05: provide expected receipts after a missing-input question | Delayed receipts scenario | train | 3 |
| D06: supply unit cost after price and discount | Unit contribution | validation | 3 |
| D07: expense comparison followed by an evidence question | Paid expenses | test | 3 |
| D08: ask why a zero-baseline percentage is undefined | Period comparison | validation | 3 |
| D09: correct a discount rate after the initial answer | Corrected assumptions | test | 3 |
| D10: refuse another account's records, then compare own expenses | Unsupported request | train | 3 |

There are 12 train, nine validation and nine test language conversations; each split contains four, three and three underlying situations respectively. Each language has ten conversations. The separate test file has 36 supervised steps and is held out from training and model selection. The old retail export's test and the earlier 24 draft conversations are preserved, with their checksums recorded in the new manifest. For a later experiment, keep all versions and groups separate, combine only reviewed training data, select checkpoints using validation, and keep both old and new test files out of tuning.

Three scenario proposals are quarantined in `quarantine.jsonl`: persisting invoice-specific allocation, inferring a verified opening receivable from no records, and forecasting future expenses from two historical values. The new dataset previews a partial payment but does not save it; recorded receipt allocations are supplied by the owner rather than claimed as persisted. Opening cash is supplied later by the owner, and the delay scenario is not a forecast. The original app does not implement the proposed generic model response envelope; an adapter would need separate validation before any use.

The builder calls actual allowlisted tools with account-scoped in-memory fixtures and rejects SQLite connections. It compares calculations and clarification states with independent Decimal expectations, validates tool signatures and returned evidence, carries earlier ledger evidence through later calculations, and checks conversation ordering and each owner message against the authored event sequence. It verifies identical facts/tool arguments across translations and group/split assignments. Exact and number-normalized **opening questions** are compared across this version, the v1 addition, the prior contract export and the v0.2.1 source splits. This heuristic does not detect paraphrases or semantic overlap; small samples and shared financial concepts remain a significant evaluation limitation. It does not certify translations or accounting advice.

The existing [review pack](MULTITURN_REVIEW_PACK.md) links to a new [representative pack](MULTITURN_REVIEW_PACK_V2.md) covering seven train/validation situations in all three languages. The test situations are not included in that sample. The packs and all answers remain pending review by an accountant and fluent Hindi/Kannada reviewers; automated checks do not count as either approval.

Reproduce from the project root:

```powershell
$appPython = "$env:LOCALAPPDATA\fincopilot-free-venv\Scripts\python.exe"
& $appPython scripts\build_retail_diverse.py verify
& $appPython scripts\build_multiturn_advisor_dataset.py verify
& $appPython scripts\retail_training_export.py verify
& $appPython -m unittest discover -s tests -p 'test_*.py'
& $appPython FinCopilot_retail_advisor_dataset_v0.2.0\retail_advisor_dataset\check.py
```

`build` refuses to overwrite an existing version. The script does not read or write a customer database, download weights, train a model or modify Ollama.
