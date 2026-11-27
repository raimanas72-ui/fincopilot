# Adapter experiment gate — 27 November 2026

**Decision: do not start training.** The requested prerequisites are not all satisfied. No adapter candidate, training log, checkpoint, validation loss or candidate/test comparison exists. There is no candidate to accept or reject. The earlier baseline is evidence for further dataset and evaluation work, not evidence that an adapter improves the advisor.

| Prerequisite | Current finding | Smallest practical remedy |
| --- | --- | --- |
| Dataset checks | `retail_training_export.py verify` passed; both relevant focused test suites passed. The 927-case export remains draft; finance and Hindi/Kannada review has not occurred, and it has no clarification or multi-turn training examples. | Complete the required accounting and fluent-language review before a training experiment; preserve group and split assignments. |
| Compatible licensed base weights | The local `fincopilot-local:latest` is Qwen3 4B Q4_K_M GGUF for Ollama inference, with Apache-2.0 stated in local metadata. No Qwen safetensors were found in the default Hugging Face cache or project tree. This is not an exhaustive drive search, and GGUF is not proof of a Transformers/PEFT-compatible checkpoint. The revision, tokenizer identity and license of separately trainable weights are unverified. | Locate an existing matching trainable base and tokenizer, or obtain them from their verified official source; record exact identifier, immutable revision, checksums and license. Keep them outside the working app. Recheck the gate. |
| Measured hardware and isolation | Windows reports 15.72 GiB RAM, but only 875,233,280 bytes (~0.82 GiB) were available during the fresh snapshot while the model was loaded. Workspace disk has 105,585,369,088 bytes (~98.3 GiB) free. Intel Graphics is present; usable training VRAM is unverified and `nvidia-smi` was not found. Training capacity and the ability to avoid disrupting the app have not been demonstrated. | Use a separate compatible machine or a supported accelerator with measured memory headroom; alternatively establish a genuinely feasible CPU configuration after freeing sufficient RAM without interrupting the app. Verify memory with the intended isolated stack before training. |
| Separate training environment | No isolated, verified training stack was identified. The working app environment does not contain torch, transformers, peft, trl or bitsandbytes; this is an inventory observation, not a request to install them there. | Prepare a separate environment only after the other gates pass; pin and record compatible package versions, and perform a non-training compatibility/memory check. |

The present baseline is narrow: one held-out situation in three languages, controlled probes for missing information, correction and prompted refusal, four truncated outputs, and unassessed factual and language compliance. Preserve it, but do not claim it evaluates independent multi-turn held-out cases or broad family capability. Semantic accounting and fluent-language reviews, and a stronger independently authored held-out set, remain necessary for meaningful conclusions. If an experiment later proceeds, select using validation only and evaluate the frozen test once after selection; all arithmetic and data access must remain in verified application tools.

Reference integrity hashes (SHA-256; snapshots rather than filesystem access controls):

| Reference | SHA-256 |
| --- | --- |
| `data/advisor_datasets/retail_training_contract_v1.0.0/manifest.json` | `e74ebe960101909951d6604d198a0e197bc2ae0b89eb416b3132a48fa9d3805c` |
| Export train / validation / test | `71dfc436304b935cceaf7f46ed7595fe0718925fd585e7bfe0210b4d7ef98913` / `be47bb67096ea05ced948b1a7def423a5e377236cb6ec58a98c755b2052b3b85` / `681d197ef8f8a18df077e2bd313ff793263d176aaaaa0bd52a59ece4c38b05e3` |
| `scripts/evaluate_contract_baseline.py` | `cb38dfcd047cb99f711fc0e32b7208b41cf505d096b98386bc04fb3397777c4c` |
| `verification/contract_baseline_20261127.json` | `a1e5e1597b6c2c1678e6023fe0255130d49ea8eafc9230a090c88c798da90298` |

The existing bounded proposal in `TRAINING_HARDWARE_REPORT.md` is a planning estimate, not an executable or verified training configuration. No model revision, dependency versions, learning rate or other run-specific values are invented for an experiment that did not start. Baseline prompts, criteria and original results remain in `README_CONTRACT_BASELINE.md` and `verification/contract_baseline_20261127.json`; source split files and historical results were not changed.

Fresh machine-readable inventory: `verification/training_hardware_20261127_132227_256130.json`. Recheck from the project root:

```powershell
$appPython = "$env:LOCALAPPDATA\fincopilot-free-venv\Scripts\python.exe"
& $appPython scripts\retail_training_export.py verify
& $appPython -m unittest discover -s tests -p 'test_retail_training_export.py'
& $appPython -m unittest discover -s tests -p 'test_contract_baseline.py'
& $appPython scripts\training_hardware_preflight.py
```

The preflight writes a new timestamped report; it does not install dependencies, download weights, change the model or query customer data.
