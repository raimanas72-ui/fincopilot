# Adapter training machine and base-model recheck

Decision: **blocked on this machine**. This is an inventory and proposed setup, not a training run or a completed model load. No running app, account, installed model or dependency was modified.

## Measured machine and processes

Fresh read-only preflight `verification/training_hardware_20261127_132610_453078.json` reports Windows 11 build 26300, Intel Core 7 150U, 12 logical CPUs, 16,876,888,064 bytes (15.72 GiB) total RAM, 4,894,720,000 bytes (4.56 GiB) available RAM, and 105,556,365,312 bytes (98.31 GiB) free on the workspace volume. The Windows registry calls the product Windows 10 Home with display version 26H2; platform APIs identify the actual build as Windows 11. These are snapshots, not reserved resources.

The graphics registry identifies Intel Graphics with a 2,147,479,552-byte memory field; that field does **not** establish dedicated VRAM or usable adapter-training memory. `nvidia-smi` was not found, so CUDA GPU and usable VRAM are unverified. The later `ollama ps` showed no loaded model; a previous snapshot with the model loaded showed about 0.82 GiB free RAM. Do not infer that merely unloading Ollama makes concurrent training safe.

At a separate process snapshot, large resident working sets included Windows Memory Compression (~1.06 GiB), a Code process (~556 MiB), ChatGPT Classic (~412 MiB), Brave (~270 MiB), and several further Code processes (~165–259 MiB each). Working sets can share pages and cannot safely be summed into unique usage. Other applications and system caches also consume memory; no process was stopped or altered.

Commands run from the project root, with the app's Python interpreter:

```powershell
$appPython = "$env:LOCALAPPDATA\fincopilot-free-venv\Scripts\python.exe"
& $appPython scripts\training_hardware_preflight.py
Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 12 ProcessName,WorkingSet64,PrivateMemorySize64
Get-Command nvidia-smi -ErrorAction SilentlyContinue
ollama ps
ollama show --verbose fincopilot-local:latest
```

`Get-CimInstance` hardware queries were denied by Windows permissions in the earlier preflight; the saved script uses Windows registry, `GlobalMemoryStatusEx` and disk APIs instead. The `nvidia-smi` probe returned `FileNotFoundError`, not proof that every possible accelerator is absent. The process details above are observations, not a recommendation to close any particular application.

## Base-model identity and revision

The locally installed `fincopilot-local:latest` identifies parent `qwen3:4b` and the Q4_K_M GGUF model layer `sha256:3e4cb14174460404e7a233e531675303b2fbf7749c02f91864fe311ab6344e4f` (2,497,280,480 bytes). The Ollama tag's manifest digest is `9bf0b3dcbb8d59707775cdc1cb73d1fdd9afb226413820398e3af3c44f3e8c74`; a tag digest is not a source-checkpoint revision. `ollama show --verbose` exposes `general.finetune=Thinking`, `general.version=2507`, Apache-2.0 license and a link to Qwen's `Qwen3-4B-Thinking-2507` license. It reports 4,022,468,096 parameters, 36 blocks, embedding 2560, FFN 9728, 32/8 attention heads and a 262144 context; the GGUF tokenizer reports `gpt2`/`qwen2` preprocessing and 151,936 tokens.

The official [Qwen model card](https://huggingface.co/Qwen/Qwen3-4B-Thinking-2507) describes Thinking 2507, 36 layers, 32/8 attention heads and 262144 context; the [official repository API](https://huggingface.co/api/models/Qwen/Qwen3-4B-Thinking-2507) reports 4,022,468,096 BF16 parameters and the trainable safetensors and tokenizer files. These independent metadata fields and the embedded license link support **Qwen/Qwen3-4B-Thinking-2507** as the likely source family, stronger evidence than the Ollama tag alone. The official repository's observed immutable revision is **`768f209d9ea81521153ed38c47d515654e938aea`**, with tokenizer files at that same revision, and its [license at that revision](https://huggingface.co/Qwen/Qwen3-4B-Thinking-2507/blob/768f209d9ea81521153ed38c47d515654e938aea/LICENSE) is Apache-2.0. The [pinned config](https://huggingface.co/Qwen/Qwen3-4B-Thinking-2507/blob/768f209d9ea81521153ed38c47d515654e938aea/config.json) and [tokenizer config](https://huggingface.co/Qwen/Qwen3-4B-Thinking-2507/blob/768f209d9ea81521153ed38c47d515654e938aea/tokenizer_config.json) identify the candidate artifacts.

**The precise upstream source commit of the installed GGUF remains unproven.** No source revision or conversion manifest tying that GGUF digest to the pinned safetensors was found. The observed revision is a reproducible candidate, not a verified conversion match. The tokenizer's token count and preprocessing label are supporting evidence, not a tokenizer-file hash match. Obtain the converter's original source revision and artifact hashes or reproduce and verify the conversion before representing the candidate as the exact original base. The model card also says this checkpoint is thinking-only; the app's Ollama template and prior `think=false` evaluation prompts are a separate behavioral detail and should not be assumed equivalent to the official tokenizer template.

## Separate-machine setup — proposed, untested

For a practical bounded QLoRA smoke test, plan for a separate Linux x86-64 machine with an NVIDIA GPU having **at least 16 GiB VRAM and 12 GiB actually free**, 32 GiB system RAM, at least 30 GiB free local disk for the base, environment, cache and checkpoints, and a supported CUDA driver. These are conservative planning targets, not guarantees or measured minimums; a different verified stack may work on less. Before any training, verify resource headroom with the exact stack and sequence length, and resolve the source-revision issue above. Never use the production app environment.

The following pins are a reproducible **proposed starting point**, not a tested compatibility claim. Execute only on the separate machine after verifying driver compatibility and the checkpoint/license. It downloads official candidate files; it does not train or create an adapter. Use a fresh dedicated directory and an account authorized to download the files:

```bash
mkdir -p ~/fincopilot-adapter-preflight
cd ~/fincopilot-adapter-preflight
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install 'pip==25.0.1'
python -m pip install 'torch==2.6.0' --index-url https://download.pytorch.org/whl/cu124
python -m pip install 'transformers==4.51.3' 'accelerate==1.6.0' 'peft==0.15.2' 'bitsandbytes==0.45.5' 'huggingface-hub==0.30.2' 'safetensors==0.5.3'
python -m pip freeze > requirements-resolved.txt
nvidia-smi
python - <<'PY'
import hashlib, json, pathlib, torch
from huggingface_hub import snapshot_download
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig

revision = '768f209d9ea81521153ed38c47d515654e938aea'
assert torch.cuda.is_available(), 'CUDA is unavailable; stop'
free, total = torch.cuda.mem_get_info()
assert free >= 12 * 1024**3, 'Less than 12 GiB free VRAM; stop'
folder = pathlib.Path(snapshot_download('Qwen/Qwen3-4B-Thinking-2507', revision=revision))
hashes = {}
for path in sorted(folder.iterdir()):
    if path.is_file():
        h = hashlib.sha256()
        with path.open('rb') as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b''): h.update(chunk)
        hashes[path.name] = h.hexdigest()
pathlib.Path('candidate-file-sha256.json').write_text(json.dumps(hashes, indent=2))
tokenizer = AutoTokenizer.from_pretrained(folder, local_files_only=True)
model = AutoModelForCausalLM.from_pretrained(folder, local_files_only=True,
    quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4'),
    device_map={'': 0})
print('candidate revision:', revision, 'vocabulary:', len(tokenizer), 'model:', model.config.model_type)
print('VRAM allocated bytes:', torch.cuda.memory_allocated())
print('Candidate loaded for inspection only; no adapter or training executed.')
PY
```

Record the GPU model, driver, `nvidia-smi` free VRAM, memory allocated, Python and resolved package versions, download hashes, and source-commit proof. A successful load alone does not prove training fits or matches the installed GGUF. The proposed direct dependency pins do not lock all transitive dependencies; preserve the resolved file and wheel hashes for a fully repeatable environment. The [official PEFT quantization guide](https://huggingface.co/docs/peft/developer_guides/quantization) and [Hub download guide](https://huggingface.co/docs/huggingface_hub/guides/download) describe the underlying interfaces.

## Dataset review gate

The 927-case export passed prior mechanical checks but remains draft. An accountant must review the financial explanations, assumptions and evidence; fluent Hindi and Kannada reviewers must review meaning and phrasing. It has only 48 authored stems in the original corpus, no retained clarification or multi-turn examples, and a small correlated held-out baseline. Expand independently authored cases and establish a separate unfamiliar-task test; preserve the current test split. No model should be claimed validated from the export alone.
