# Local advisor development

This is an experimental, bounded advisor beside the original Finance questions route. It uses local, account-scoped, read-only tools and stores conversations in `data/advisor_conversations.db` (or next to the configured `FINANCE_DB`). It does not automatically write transactions or send reminders. The conversation store contains financial discussion and should be protected and backed up with the ledger. Log out clears the browser session; saved conversations remain available to the same account.

The advisor does not yet provide general natural-language understanding. It recognizes a limited set of requests and asks for inputs for purchase affordability, unit margin and delayed-payment scenarios. It can use the selected month or compare it with the previous month. It does not infer unknown cash, inventory cost or data completeness. Previous messages remain in their original language after a preference change; the active follow-up and subsequent replies use the new preference. Detailed evidence JSON and some reference metadata remain in English. Translations, speech pronunciation and financial advice require human review.

## Commands on Windows

From this project directory, using the Python environment that runs the app:

```powershell
$appPython = "$env:LOCALAPPDATA\fincopilot-free-venv\Scripts\python.exe"
& $appPython scripts\advisor_preflight.py
& $appPython scripts\generate_advisor_dataset.py
& $appPython scripts\validate_advisor_dataset.py
& $appPython scripts\advisor_baseline.py --model fincopilot-local --output verification\advisor_baseline.json
& $appPython scripts\evaluate_advisor_model.py --model fincopilot-local --split test --output verification\advisor_heldout_current.json
& $appPython -m unittest discover -s tests -p 'test_*.py'
& $appPython tests\advisor_ui_smoke.py
```

The baseline measures six model routing examples separately from the application's deterministic pre-router. The held-out command saves synthetic model answers for human review; it does not automatically establish financial correctness, translation quality, clarification quality or evidence accuracy. Inspect its failures and answers. Neither command reads or exports the business ledger.

The seed has 15 scenario groups and three draft language variants each. Groups are assigned to splits before language variants are generated. It is not a comprehensive or independently reviewed training corpus: translations are drafts, tool-result fixtures are abbreviated, and more genuinely independent held-out scenarios are needed. Do not use it for production training or deployment.

## Experimental training, only with locally available prerequisites

Use a separate Python 3.11 environment; first establish that a compatible CUDA GPU, enough free memory and a locally available Hugging Face-format base model are present. Ollama's installed GGUF blobs are not Hugging Face training weights. Do not download a model unless you separately choose to obtain and review it. The current preflight does not prove training will fit. The following dependency installation requires network access and is intentionally not performed by the application:

```powershell
py -3.11 -m venv C:\path\to\fincopilot-training-env
& C:\path\to\fincopilot-training-env\Scripts\python.exe -m pip install -r requirements-training.txt
& C:\path\to\fincopilot-training-env\Scripts\python.exe scripts\advisor_preflight.py
& C:\path\to\fincopilot-training-env\Scripts\python.exe scripts\train_advisor_lora.py --base-model C:\path\to\existing-hf-model --output C:\path\to\new-experiment --experimental-unreviewed --max-steps 20
```

This explicitly labels an experiment on unreviewed synthetic data. The script blocks without the flag, checks dataset hashes and context length, uses completion-only loss and a fixed seed, writes dependency versions, saves checkpoints, and accepts `--resume C:\path\to\checkpoint`. It uses local-only model loading, no cloud logging and no automatic deployment. It requires CUDA, and neither its full training path nor its dependency combination has been exercised on this machine. Run validation and specialist review before treating any adapter as a candidate. Replace the draft dataset with a properly reviewed, varied corpus first.

## Candidate evaluation, conversion and rollback

Review the [TRL SFT documentation](https://huggingface.co/docs/trl/sft_trainer), [PEFT merge documentation](https://huggingface.co/docs/peft/developer_guides/checkpoint), and [Ollama import instructions](https://docs.ollama.com/import) for the installed versions. One untested path is to merge the adapter with its identical local base, convert to GGUF with a compatible local llama.cpp checkout, quantize it with llama-quantize, and import the resulting GGUF under a new model name. The current Ollama import documentation says GGUF must be quantized before import. Verify architecture, base-model and tokenizer identity, available disk/memory and model licence first; conversion is not training. Do not overwrite `fincopilot-local`.

```powershell
& C:\path\to\fincopilot-training-env\Scripts\python.exe scripts\merge_advisor_adapter.py --base-model C:\path\to\existing-hf-model --adapter C:\path\to\new-experiment\adapter --output C:\path\to\new-merged-model
& C:\path\to\llamacpp-env\Scripts\python.exe C:\path\to\llama.cpp\convert_hf_to_gguf.py C:\path\to\new-merged-model --outfile C:\path\to\candidate-f16.gguf --outtype f16
& C:\path\to\llama-quantize.exe C:\path\to\candidate-f16.gguf C:\path\to\candidate-q4.gguf Q4_K_M
```

After checking those tools' version-specific documentation, create a new file `Modelfile.candidate` containing `FROM C:\path\to\candidate-q4.gguf`, and run `ollama create fincopilot-candidate -f Modelfile.candidate`. These steps create a separate local candidate; they have not been run here.

Only after manually creating a separately named candidate, run:

```powershell
& $appPython scripts\evaluate_advisor_model.py --model fincopilot-candidate --split test --output verification\advisor_heldout_candidate.json
```

Compare candidate and baseline by task and language, including human review of facts, clarification, evidence and safety. Candidate creation, quantization, evaluation and promotion have not been run or validated here. The app currently references `fincopilot-local`; to roll back any separately tested candidate, keep or restore that existing model name and original application configuration. Never remove the existing model until the replacement has passed review.
