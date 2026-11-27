"""Synthetic QLoRA memory probe. Never calls optimizer.step or opens FinCopilot data.

Run only on an explicitly identified separate Linux NVIDIA host with the
isolated dependencies listed in SEPARATE_MACHINE_PROBE.md. Network downloads
are restricted to the official pinned Hugging Face snapshot.
"""
import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import threading
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

REPO='Qwen/Qwen3-4B-Thinking-2507'
REVISION='768f209d9ea81521153ed38c47d515654e938aea'

def digest(path, algorithm):
    h=hashlib.new(algorithm)
    with path.open('rb') as inp:
        for chunk in iter(lambda:inp.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def git_blob(path):
    h=hashlib.sha1();h.update(('blob %d\0'%path.stat().st_size).encode())
    with path.open('rb') as inp:
        for chunk in iter(lambda:inp.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def verify_files(folder, siblings):
    """Check checkpoint LFS SHA-256 plus Git blob IDs for tokenizer/license."""
    required={'config.json','tokenizer.json','tokenizer_config.json','LICENSE','model.safetensors.index.json'}
    listed={s.rfilename:s for s in siblings}
    weights={n for n in listed if n.endswith('.safetensors')}
    if not weights or not required<=set(listed):raise ValueError('Pinned repository lacks required weights/tokenizer/license files')
    result={}
    for name in sorted(required|weights):
        item=listed[name];path=folder/name
        if not path.is_file():raise ValueError('Missing pinned file: '+name)
        lfs=getattr(item,'lfs',None)
        lfs_sha=(lfs.get('sha256') if isinstance(lfs,dict) else getattr(lfs,'sha256',None)) if lfs else None
        blob=getattr(item,'blob_id',None)
        if lfs_sha:
            if digest(path,'sha256')!=lfs_sha:raise ValueError('LFS checksum mismatch: '+name)
            method='lfs_sha256'
        elif blob:
            if git_blob(path)!=blob:raise ValueError('Git blob mismatch: '+name)
            method='git_blob_sha1'
        else:raise ValueError('Repository supplied no verifiable file identity: '+name)
        result[name]={'bytes':path.stat().st_size,'sha256':digest(path,'sha256'),'verified_by':method}
    license_text=(folder/'LICENSE').read_text(encoding='utf8')
    if 'apache license' not in license_text.lower() or 'version 2.0' not in license_text.lower():raise ValueError('Pinned LICENSE is not recognizably Apache-2.0')
    return result

def parse_args():
    p=argparse.ArgumentParser();p.add_argument('--ack-separate-machine',action='store_true');p.add_argument('--output',required=True)
    p.add_argument('--sequence-length',type=int,default=512);p.add_argument('--batch-size',type=int,default=1)
    return p.parse_args()

def main():
    args=parse_args();path=Path(args.output)
    if not args.ack_separate_machine:raise SystemExit('Refusing: explicitly acknowledge this is the separate machine.')
    if path.exists():raise SystemExit('Refusing to overwrite a previous report.')
    if args.sequence_length!=512 or args.batch_size!=1:raise SystemExit('Frozen probe uses sequence length 512 and batch size 1.')
    report={'started_utc':datetime.now(timezone.utc).isoformat(),'status':'incomplete','model_id':REPO,'revision':REVISION,
       'scope':'Synthetic tokens only; one forward/backward memory probe; no optimizer step, checkpoint, dataset, or deployment.',
       'configuration':{'sequence_length':args.sequence_length,'batch_size':args.batch_size,'quantization':'4-bit NF4','lora_rank':8,'lora_alpha':16,'lora_dropout':0.0,'lora_target_modules':['q_proj','v_proj']},
       'hardware':{'platform':platform.platform(),'cpu':platform.processor(),'logical_cpus':os.cpu_count(),'disk':shutil.disk_usage(Path.cwd())._asdict()},'stages':{}}
    path.parent.mkdir(parents=True,exist_ok=True)
    def save():path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    save();samples=[];stop=threading.Event();thread=None
    try:
        if platform.system()!='Linux':raise RuntimeError('Probe requires the proposed separate Linux environment')
        import psutil
        import torch
        import transformers, peft, bitsandbytes, accelerate, huggingface_hub
        from huggingface_hub import HfApi,snapshot_download
        from transformers import AutoTokenizer,AutoModelForCausalLM,BitsAndBytesConfig
        from peft import LoraConfig,get_peft_model,prepare_model_for_kbit_training
        report['dependencies']={'python':sys.version,'torch':torch.__version__,'transformers':transformers.__version__,'peft':peft.__version__,'bitsandbytes':bitsandbytes.__version__,'accelerate':accelerate.__version__,'huggingface_hub':huggingface_hub.__version__,'psutil':psutil.__version__,'torch_cuda':torch.version.cuda}
        report['hardware']['system_ram']=dict(psutil.virtual_memory()._asdict())
        if not torch.cuda.is_available():raise RuntimeError('CUDA is unavailable')
        if torch.cuda.device_count()!=1:raise RuntimeError('Probe requires exactly one visible CUDA device')
        gpu=torch.cuda.get_device_properties(0);free,total=torch.cuda.mem_get_info()
        report['hardware']['gpu']={'name':gpu.name,'total_bytes':total,'free_before_bytes':free,'compute_capability':[gpu.major,gpu.minor]}
        try:
            proc=subprocess.run(['nvidia-smi','--query-gpu=name,driver_version,memory.total,memory.free,memory.used','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=10)
            report['hardware']['nvidia_smi']={'exit_code':proc.returncode,'stdout':proc.stdout.strip(),'stderr':proc.stderr.strip()}
        except (OSError,subprocess.SubprocessError) as exc:report['hardware']['nvidia_smi_error']=type(exc).__name__
        if free<12*1024**3:raise RuntimeError('Less than 12 GiB free GPU memory; stopping before download')
        if shutil.disk_usage(Path.cwd()).free<30*1024**3:raise RuntimeError('Less than 30 GiB free disk; stopping before download')
        if psutil.virtual_memory().available<12*1024**3:raise RuntimeError('Less than 12 GiB available system RAM; stopping before download')
        process=psutil.Process()
        def sample():
            next_gpu=0.0
            while not stop.wait(0.2):
                mem=psutil.virtual_memory();point={'system_used':mem.used,'system_available':mem.available,'process_rss':process.memory_info().rss}
                if time.monotonic()>=next_gpu:
                    next_gpu=time.monotonic()+1.0
                    try:
                        smi=subprocess.run(['nvidia-smi','--query-gpu=index,memory.used','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=2,check=True)
                        point['device_used_mib']={line.split(',')[0].strip():int(line.split(',')[1].strip()) for line in smi.stdout.splitlines()}
                    except (ValueError,OSError,subprocess.SubprocessError,IndexError):point['device_sample_unavailable']=True
                samples.append(point)
        thread=threading.Thread(target=sample,daemon=True);thread.start()
        started=time.perf_counter();info=HfApi().model_info(REPO,revision=REVISION,files_metadata=True)
        if info.sha!=REVISION or info.card_data is None or info.card_data.get('license')!='apache-2.0':raise ValueError('Remote revision or model-card license mismatch')
        folder=Path(snapshot_download(REPO,revision=REVISION));report['stages']['download_seconds']=round(time.perf_counter()-started,3)
        report['files']=verify_files(folder,info.siblings);report['verified_license']='Apache-2.0';save()
        torch.cuda.reset_peak_memory_stats();started=time.perf_counter()
        tokenizer=AutoTokenizer.from_pretrained(folder,local_files_only=True)
        model=AutoModelForCausalLM.from_pretrained(folder,local_files_only=True,quantization_config=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4'),device_map={'':0})
        torch.cuda.synchronize();report['stages']['load_seconds']=round(time.perf_counter()-started,3)
        report['load_gpu_memory']={'peak_allocated_bytes':torch.cuda.max_memory_allocated(),'peak_reserved_bytes':torch.cuda.max_memory_reserved(),'free_after_bytes':torch.cuda.mem_get_info()[0]}
        report['tokenizer']={'vocabulary_size':len(tokenizer),'class':type(tokenizer).__name__};report['model_type']=model.config.model_type
        model=prepare_model_for_kbit_training(model,use_gradient_checkpointing=True)
        model=get_peft_model(model,LoraConfig(r=8,lora_alpha=16,lora_dropout=0.0,target_modules=['q_proj','v_proj'],task_type='CAUSAL_LM'))
        model.train();torch.manual_seed(1729);torch.cuda.manual_seed_all(1729)
        token_ids=tokenizer('Fictional shop: What is the recorded sales total?',return_tensors='pt')['input_ids'][0]
        repeats=(args.sequence_length+len(token_ids)-1)//len(token_ids)
        tokens=token_ids.repeat(repeats)[:args.sequence_length].unsqueeze(0).to('cuda')
        torch.cuda.reset_peak_memory_stats();started=time.perf_counter()
        output=model(input_ids=tokens,attention_mask=torch.ones_like(tokens),labels=tokens,use_cache=False)
        torch.cuda.synchronize();report['stages']['forward_seconds']=round(time.perf_counter()-started,3)
        report['synthetic_loss']=float(output.loss.detach().cpu());started=time.perf_counter();output.loss.backward();torch.cuda.synchronize()
        report['stages']['backward_seconds']=round(time.perf_counter()-started,3)
        report['gpu_memory']={'peak_allocated_bytes':torch.cuda.max_memory_allocated(),'peak_reserved_bytes':torch.cuda.max_memory_reserved(),'free_after_bytes':torch.cuda.mem_get_info()[0]}
        report['trainable_parameter_count']=sum(x.numel() for x in model.parameters() if x.requires_grad)
        report['seed']=1729;report['status']='probe_completed';save()
    except Exception as exc:
        report['status']='failed';report['error']={'type':type(exc).__name__,'message':str(exc),'traceback':traceback.format_exc()}
        if 'torch' in locals() and torch.cuda.is_available():
            report['gpu_memory_on_error']={'peak_allocated_bytes':torch.cuda.max_memory_allocated(),'peak_reserved_bytes':torch.cuda.max_memory_reserved()}
        save()
    finally:
        stop.set()
        if thread:thread.join(timeout=2)
        if samples:
            gpu_samples=[x['device_used_mib'] for x in samples if 'device_used_mib' in x];gpu_ids={k for row in gpu_samples for k in row}
            report['system_memory_sampled']={'interval_seconds':0.2,'peak_system_used_bytes':max(x['system_used'] for x in samples),'minimum_system_available_bytes':min(x['system_available'] for x in samples),'peak_process_rss_bytes':max(x['process_rss'] for x in samples),'sample_count':len(samples)}
            report['gpu_device_memory_sampled']={'interval_seconds':1,'peak_used_mib_by_physical_index':{k:max(row[k] for row in gpu_samples if k in row) for k in sorted(gpu_ids)},'sample_count':len(gpu_samples),'note':'Device-wide usage includes other processes and samples can miss short peaks.'}
        report['finished_utc']=datetime.now(timezone.utc).isoformat();save()
    print('Probe status:',report['status'],'report:',path)
    return 0 if report['status']=='probe_completed' else 1

if __name__=='__main__':sys.exit(main())
