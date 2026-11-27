# Synthetic retail advisor dataset integration

## Contract-checked training candidate v1.0.0

The separate `data/advisor_datasets/retail_training_contract_v1.0.0` export contains 927 synthetic cases (two supervised steps each), with 4,617 source rows quarantined. The original package and v0.2.1 remain unchanged. It is mechanically checked development material: **accounting advice and Hindi/Kannada require human review before any training**. It contains no clarification or multi-turn examples. [The tool contract and audit](RETAIL_TRAINING_CONTRACT.md) explain the implemented tool schemas, conservative selection, actual mappings, known source defects and limitations. The export manifest reports counts and checksums, and `quarantine.jsonl` explains every excluded row.

Reproduce verification in the existing environment (from the project root):

```powershell
$appPython = "$env:LOCALAPPDATA\fincopilot-free-venv\Scripts\python.exe"
& $appPython scripts\retail_training_export.py verify
& $appPython -m unittest discover -s tests -p 'test_retail_training_export.py'
```

`build` creates the versioned directory only if absent; it refuses to overwrite it. Each JSONL step has explicit `prompt` and `completion` fields; do not feed fixture or row metadata to a model. The test file remains held out from training and model selection. The proposed response envelope is a dataset format, not a protocol the existing app currently implements. No model training or deployment was performed.

This is development material only. It contains fictional records, not customer transactions, and has not been imported into the app database. Advice and translations are drafts pending independent accounting and fluent-speaker review. The installed Ollama model has not been trained or replaced.

The supplied [v0.2.0 package](FinCopilot_retail_advisor_dataset_v0.2.0/retail_advisor_dataset/README.md) remains intact, including its generator, checker, scenario index, manifest and original splits. A separate corrected copy is in `data/advisor_datasets/retail_v0.2.1`; its [change log](data/advisor_datasets/retail_v0.2.1/CHANGELOG.md) explains the corrected customer-count wording in 114 language rows across 38 situations. Only question text and its scenario-index copy changed: financial facts, answers, IDs and split assignments were retained. The corrected wording itself is draft.

There are 5,544 rows in 1,848 fictional situations: 2,808 train, 1,368 validation and 1,368 test. There are 48 hand-written stems; the other 1,800 situations vary synthetic records and amounts derived from those stems. All 585 rows with follow-up turns are in **train**, so the supplied held-out set does not test multi-turn behavior. Similar family logic recurs across splits. These counts do not establish independent authored dialogues or broad reasoning ability.

## Conversion and tool mapping

`scripts/retail_dataset_pipeline.py` creates one prompt/completion example per assistant turn. The first prompt contains the question and only `initial_records`. A later owner-supplied record appears only after that owner's follow-up. Labels, future records, expected tool results, final answers and split metadata remain outside model prompts. Earlier assistant dialogue is included only as conversation history. The converted directory has 3,393 train examples, 1,368 validation and 1,368 test examples; language variants retain their original scenario split. Each example includes a separate expected trace and mapping status for offline checks; the training script reads only the prompt and completion.

The converted examples retain their original integration-time mapping metadata for checksum reproducibility. It is historical; use the current audit and mapping table below for the newly implemented tools.

The [derived audit](verification/retail_dataset_audit_v0.2.1.json) records counts, duplicate and normalized-question checks, split isolation, evidence IDs, arithmetic and app-tool comparisons. Normalization replaces numbers and punctuation; it is not semantic paraphrase detection. It found no arithmetic or evidence errors in the checked fields and no normalized questions crossing splits, but 5,259 rows repeat a normalized question. This is expected to be substantial because the same authored stems are reused.

All twelve dataset tool names are now present in the advisor allowlist. The current audit classifies 1,386 rows as full and 4,158 as partial, with none missing. Many remain partial because the ledger does not store invoice-specific allocations, supplier due dates, verified cash snapshots or inventory costs. Those inputs must be supplied and labelled as assumptions; an empty ledger does not establish a verified zero. Delay is a scenario rather than a prediction. [The mapping table](RETAIL_TOOL_MAPPING.md) distinguishes actual calculation coverage from unresolved schema and evidence differences. Numeric checks use the actual app tools with isolated in-memory synthetic fixtures and do not establish accounting equivalence.

## Reproduce checks

Run from the project root in the existing application environment:

```powershell
$appPython = "$env:LOCALAPPDATA\fincopilot-free-venv\Scripts\python.exe"
$package = "FinCopilot_retail_advisor_dataset_v0.2.0\retail_advisor_dataset"
& $appPython "$package\check.py"
& $appPython "$package\check.py" "data\advisor_datasets\retail_v0.2.1"
& $appPython scripts\retail_dataset_pipeline.py audit-original
& $appPython scripts\retail_dataset_pipeline.py audit-derived
& $appPython scripts\retail_dataset_pipeline.py verify-converted
& $appPython -m unittest discover -s tests -p 'test_*.py'
```

To regenerate into the versioned locations, `derive` and `convert` are available in `scripts/retail_dataset_pipeline.py`; they refuse to overwrite an existing version. Preserve or choose a new version before regenerating. The supplied package's own tests can be run from its directory with `python -m unittest -v test_dataset.py`.

The bounded local evaluation is reproducible with:

```powershell
& $appPython scripts\evaluate_retail_dataset.py --model fincopilot-local:latest --timeout 90
& $appPython scripts\diagnose_ollama_timeout.py --timeout 90
& $appPython scripts\evaluate_advisor_warm.py --timeout 90
& $appPython scripts\measure_legacy_report_calls.py
```

These use only `127.0.0.1:11434` and write new timestamped reports rather than overwrite previous results. The first command reproduces the original raw-model method with a longer timeout; it chooses two test scenarios in three languages and separately labels three train-set clarification diagnostics. The second measures warm-up and original-prompt timing. The third uses verified synthetic tool outputs and two held-out situations across three languages; its clarification and follow-up are a controlled intervention in a held-out situation, not original held-out multi-turn examples. Exact metric-key scoring is intentionally strict; action selection and copied evidence IDs do not prove explanation quality. Review raw results and translations before drawing conclusions.

On the run recorded in [retail_dataset_model_evaluation.json](verification/retail_dataset_model_evaluation.json), the exact installed model was `fincopilot-local:latest`. Of six held-out language variants, five timed out at 30 seconds. The Hindi dues case returned in 25.829 seconds with the correct action, numeric total and all initial evidence IDs, but used a different metric name and answered in English. Thus action accuracy was 1/6 including timeouts, matching numeric values were 1/6, and strict metric-name accuracy was 0/6. The two underlying situations are not six independent scenarios. All three train-set clarification diagnostics timed out, so clarification quality could not be assessed. Evidence was assessable only for the single response. Topic/language results, sample IDs and latency are in the JSON; these timeouts and the tiny sample make the run unsuitable as a general model-accuracy estimate.

The later [timeout diagnosis](verification/ollama_timeout_diagnostics_before_20261127.json) measured a 7.78-second cold load and 27.9–31.1-second warm responses to the original three language prompts on CPU. The [tool-grounded rerun](verification/retail_advisor_warm_evaluation_20261127.json) completed nine turns with mean times of 16.953 seconds in English, 19.281 in Hindi and 24.207 in Kannada. Its shorter prompts use supplied tool results and therefore are not directly comparable to the original raw-model questions. Two evidence IDs were invented and two clarifications failed a keyword check. The structured metrics were copied correctly, but that does not prove the model can compute them or explain them correctly; the Kannada follow-up omitted the shortfall. Human review remains necessary. The legacy reporting route now skips its optional second wording call and retains the computed sentence.

## Later training and unfamiliar-task evaluation

The experimental script in `README_ADVISOR.md` accepts `--converted-dataset data\advisor_datasets\retail_v0.2.1_converted` and still requires `--experimental-unreviewed`; it reads only train and validation, not test. Do not use the output for deployment without reviewed data and a separate candidate evaluation. Never upload real ledger data.

Before a meaningful experiment, recruit independent retail/accounting writers to create new cases without seeing these 48 stems. Include real-world-shaped fictional multi-entry ledgers, conflicting statements, payment allocation and incomplete records; have fluent Hindi/Kannada speakers author or independently review each language. Create a locked unfamiliar-task test set with new families, writers, shops, wording and time periods, assigned before expansion. Independently recompute answers and annotate evidence, clarification, safety and language quality. Keep scenario and translation variants together across splits and assess the locked test only after model selection.
