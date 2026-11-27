"""Read-only local hardware and model inventory. No downloads or installations."""
import argparse
import ctypes
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from diagnose_ollama_timeout import local_json, physical_memory

def command(args):
    try:
        p=subprocess.run(args,capture_output=True,text=True,timeout=15)
        return {'returncode':p.returncode,'stdout':p.stdout.strip(),'stderr':p.stderr.strip()}
    except (OSError,subprocess.SubprocessError) as e:return {'error':type(e).__name__}

def registry():
    import winreg
    out={}
    for label,path,names in [('cpu',r'HARDWARE\DESCRIPTION\System\CentralProcessor\0',['ProcessorNameString']),
          ('os',r'SOFTWARE\Microsoft\Windows NT\CurrentVersion',['ProductName','DisplayVersion','CurrentBuildNumber'])]:
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,path) as key:
                out[label]={n:winreg.QueryValueEx(key,n)[0] for n in names}
        except OSError as e:out[label]={'error':type(e).__name__}
    return out

def gpu_registry():
    import winreg
    output=[];base=r'SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}'
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,base) as root:
            for i in range(winreg.QueryInfoKey(root)[0]):
                name=winreg.EnumKey(root,i)
                try:
                    with winreg.OpenKey(root,name) as key:
                        desc=winreg.QueryValueEx(key,'DriverDesc')[0]
                        entry={'name':desc}
                        for field in ('HardwareInformation.qwMemorySize','HardwareInformation.MemorySize','DriverVersion'):
                            try:
                                value=winreg.QueryValueEx(key,field)[0]
                                entry[field]=int.from_bytes(value,'little') if isinstance(value,bytes) else value
                            except OSError:pass
                        output.append(entry)
                except OSError:pass
    except OSError:return []
    return output

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output');args=ap.parse_args()
    out=Path(args.output) if args.output else ROOT/'verification'/('training_hardware_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.json')
    if out.exists():raise SystemExit('Refusing to overwrite earlier report')
    hf=Path.home()/'.cache'/'huggingface'/'hub';base_models=[p.name for p in hf.glob('models--*') if p.is_dir()]
    qwen_files=[str(p.relative_to(hf)) for p in hf.rglob('*.safetensors') if 'qwen' in str(p).lower()] if hf.exists() else []
    model_dir=Path(os.environ.get('OLLAMA_MODELS',str(Path.home()/'.ollama'/'models')))
    blobs=[{'name':p.name,'bytes':p.stat().st_size} for p in (model_dir/'blobs').glob('*') if p.is_file()]
    try:ollama={'tags':local_json('/api/tags'),'loaded':local_json('/api/ps'),'version':local_json('/api/version'),'show':local_json('/api/show',{'model':'fincopilot-local:latest'})}
    except Exception as e:ollama={'error':type(e).__name__}
    if isinstance(ollama.get('show'),dict):
        license_text=ollama['show'].get('license','');ollama['show']['license_first_line']=license_text.splitlines()[0] if license_text else None;ollama['show'].pop('license',None)
        ollama['show'].pop('modelfile',None);ollama['show'].pop('template',None)
    report={'platform':platform.platform(),'python':sys.version,'cpu_logical_count':os.cpu_count(),'registry':registry() if os.name=='nt' else {},'gpu_registry':gpu_registry() if os.name=='nt' else [],
      'ram':physical_memory(),'workspace_disk':dict(zip(('total_bytes','used_bytes','free_bytes'),shutil.disk_usage(ROOT))),
      'nvidia_smi':command(['nvidia-smi','--query-gpu=name,memory.total,memory.free','--format=csv,noheader,nounits']),
      'installed_ollama':ollama,'ollama_blob_inventory':blobs,'huggingface_cached_model_directories':base_models,'qwen_safetensors_in_default_hf_cache':qwen_files,
      'python_modules_available_in_app_environment':{x:importlib.util.find_spec(x) is not None for x in ('torch','transformers','peft','trl','bitsandbytes')},
      'assessment':{'license':'Installed Ollama model metadata and local Modelfile state Apache-2.0; independently verify the license and provenance of any separately obtained training weights.',
       'trainable_weights':'GGUF inference blobs are not assumed to be a directly compatible Transformers/PEFT training checkpoint. Matching Qwen safetensors must be located and verified before training.',
       'bounded_plan':'After data review and acquiring verified compatible base weights, use an isolated environment and a 4-bit LoRA/QLoRA smoke test on a tiny train-only subset, rank 8, sequence length 512, batch 1, gradient accumulation 4, 20 update steps, validation only; never access test during tuning.',
       'estimates':'Rough planning: 4B BF16 base ~8 GB disk, 4-bit quantized base ~2-3 GB plus metadata, adapter/checkpoints ~0.1-1 GB, isolated packages/cache ~5-10 GB; reserve at least 20-30 GB free disk. GPU memory approximately 6-10 GB or more depending on stack, sequence length and optimizer; measure on actual hardware. CPU-only training would be extremely slow and requires enough available RAM/swap; current readiness is not established.',
       'gates':'Identify a supported GPU/runtime and memory headroom, verify base checkpoint identity/licence, review data, validate dependencies in a separate environment and confirm model-independent result masking. No training performed.'}}
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print('Saved',out)

if __name__=='__main__':main()
