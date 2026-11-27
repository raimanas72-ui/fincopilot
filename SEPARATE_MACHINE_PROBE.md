# Separate-machine adapter probe

**Blocked:** no separate GPU machine or SSH host is configured. The user explicitly requested no remote probe or weight download until one is available. No separate-machine GPU, usable VRAM, RAM, disk, OS, load time, memory peak or training feasibility has been measured. The current Windows app machine is not a substitute. See `ADAPTER_TRAINING_MACHINE_RECHECK.md` for its prior inventory.

When a separate machine is available:

1. Identify the machine and verify Linux x86-64, NVIDIA driver/CUDA support, at least 16 GiB physical GPU VRAM with 12 GiB free, at least 32 GiB system RAM with 12 GiB available, and 30 GiB free disk. These are conservative initial gates, not proof that an experiment will fit.
2. Create an isolated Python 3.11 virtual environment outside the working app. Start with the direct dependency pins in `ADAPTER_TRAINING_MACHINE_RECHECK.md`, add `psutil==7.0.0`, record `python -m pip freeze`, driver and wheel hashes. Those proposed pins have not been tested on the separate machine; stop and record any dependency error.
3. Copy only `scripts/separate_machine_adapter_probe.py` to the separate machine; do not copy customer data or any dataset split. Confirm the official model and tokenizer license and pinned revision from the report. The candidate revision may not be the exact source of the installed GGUF; obtain provenance or conversion evidence before claiming an exact match.
4. On the separate machine only, run `python separate_machine_adapter_probe.py --ack-separate-machine --output probe-result.json`. It refuses to overwrite the output and stops before download if the OS, CUDA, VRAM, RAM or disk gates fail. It downloads the official pinned snapshot into the isolated cache, verifies repository revision, Apache-2.0 license, checkpoint LFS hashes and Git blob IDs of tokenizer/config/license files, then checks the tokenizer and 4-bit model load. If a required identity is unavailable it stops instead of claiming verification.
5. The script performs one synthetic forward/backward pass at sequence length 512, batch one, LoRA rank 8 and alpha 16 with `q_proj`/`v_proj` adapters. It does **not** call an optimizer step, save a checkpoint, use dataset content, alter Ollama or deploy a model. Capture its JSON result and `pip freeze` for review.

The JSON records exact dependency versions, CUDA/GPU and disk/OS details, download/load/forward/backward timings, sequence length, batch, fixed synthetic seed, checked model files, load and backward peak PyTorch GPU allocated/reserved memory, and sampled device-wide GPU and system/process memory. Device-wide samples include other processes and may miss short peaks; PyTorch peaks exclude allocations outside PyTorch. Failures are retained with error details. The synthetic loss is only a load/probe diagnostic, not model quality.

A completed backward probe can show that this bounded configuration fits at that moment; it does not establish room for optimizer state, checkpointing, a full dataset, another batch size or concurrent app use. A later proposed experiment could start with the same rank, modules, sequence length and microbatch, gradient accumulation 4 and at most 20 update steps, after the source identity, independent reviews and training gates are satisfied. Learning rate, optimizer and checkpoint selection should be fixed from train/validation and technical measurements, never tuned against held-out test data. Do not train as part of this probe.

Local preparation checks, which do not load or download a model:

```powershell
$appPython = "$env:LOCALAPPDATA\fincopilot-free-venv\Scripts\python.exe"
& $appPython -m unittest discover -s tests -p 'test_separate_machine_adapter_probe.py'
& $appPython scripts\build_retail_diverse.py verify
& $appPython scripts\build_multiturn_advisor_dataset.py verify
& $appPython scripts\retail_training_export.py verify
```

The exact pending accounting and Hindi/Kannada decisions are in `DATASET_REVIEW_DECISIONS.md`.
