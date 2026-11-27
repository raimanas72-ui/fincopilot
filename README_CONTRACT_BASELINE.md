# Local advisor baseline and training preflight

This is an evaluation of the currently installed Ollama model, not model training. Run from the project root in the app environment:

The prompts and JSON schema are evaluation scaffolding, not the existing deterministic advisor's live orchestration. Results describe the model under these prompts, not end-to-end app accuracy or a deployed tool-calling interface.

```powershell
$appPython = "$env:LOCALAPPDATA\fincopilot-free-venv\Scripts\python.exe"
& $appPython scripts\retail_training_export.py verify
& $appPython -m unittest discover -s tests -p 'test_contract_baseline.py'
& $appPython scripts\training_hardware_preflight.py
& $appPython scripts\evaluate_contract_baseline.py --timeout 90
```

The two reports use new timestamped names by default and refuse to overwrite an existing file. The evaluator uses `127.0.0.1:11434` only, patches ledger access to isolated synthetic data, and does not write to any customer or demo database. The exact request configuration, messages, raw model responses, failure reasons, wall/server timing, token counts and memory observations are stored in the JSON report. The warm-up's load time measures the observed request, not necessarily a cold start; the evaluator does not unload a model to force a cold measurement. The Ollama timing and system/process memory samples are not peak GPU or process memory measurements.

Warm-up consists of one user message: `Return {"action":"answer","tool":"","missing_field":"","text":"Ready","evidence_ids":[]}.` It uses the same model, schema, 4,096-token context, temperature zero and `think=false`, with a 64-token output limit. Benchmark requests use a 192-token limit.

The original exported held-out split has no clarification or multi-turn cases. This small baseline selects the first retained period-comparison situation in all three languages for tool selection and numerical explanation. The missing-reserve, correction/follow-up and refusal probes are separately labeled scripted scenarios, not original held-out test cases. The `source_row_id` in a clarification case is a grouping label for the nearby held-out case, not the origin of its independent affordability facts. The correction refers to an initial planned reserve in the owner's correction text; the first actual turn asks for an unspecified reserve. It uses the actual model clarification when available, otherwise a labeled scripted fallback. The refusal prompt explicitly tells the model the action is unsupported, so it measures response compliance under that instruction, not an independent adversarial refusal capability. No claim of broad held-out performance follows from one situation and translated variants.

The program computes factual values with approved application tools in memory. It checks the selected tool name, the clarification action and missing-field label, exact evidence IDs, the refusal action, and whether explanation numeric tokens match tool metrics. The last check is deliberately strict: it can flag a valid explanation that mentions a supplied input rather than a result metric. Factual correctness and full language compliance are **unassessed**, pending human review; script-presence is only a heuristic. A correct structured label is not proof that a question, explanation or translation has the right meaning. Timeouts and malformed outputs remain visible and are not counted as passed. Counts have assessed denominators; completion counts have all requests as denominators. The held-out export, split assignments and answer keys are unchanged.

The hardware preflight inventories the local Ollama tags/blobs and default Hugging Face cache, registry-reported graphics, OS, CPU, memory, workspace disk, and available app-environment training libraries. It does not exhaustively search all drives or establish GPU usable VRAM. The installed model's local metadata states Apache-2.0, but any separately sourced base weights require independent provenance and license verification. An Ollama GGUF inference blob is not assumed to be compatible with a Transformers/PEFT training stack. No software is installed and no checkpoint is downloaded. Proposed resource figures are rough planning estimates, not a fit test; use an isolated environment only after obtaining matching trainable base weights, verifying the GPU/runtime and reviewing the data. Never use the test split for training or model selection.
