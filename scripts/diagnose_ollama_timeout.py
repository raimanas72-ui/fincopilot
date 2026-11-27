"""Measure local Ollama timings on synthetic data without reading business records."""
import argparse
import ctypes
import json
import os
import subprocess
import threading
import time
import urllib.request
from datetime import datetime
from pathlib import Path

from retail_dataset_pipeline import DERIVED, convert_row, digest, read

MODEL='fincopilot-local:latest'
URL='http://127.0.0.1:11434'


def local_json(path,payload=None,timeout=5):
    data=json.dumps(payload,ensure_ascii=False).encode('utf-8') if payload is not None else None
    req=urllib.request.Request(URL+path,data=data,headers={'Content-Type':'application/json'},method='POST' if data else 'GET')
    with urllib.request.urlopen(req,timeout=timeout) as response:return json.loads(response.read())


def physical_memory():
    if os.name!='nt':return None
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong),('total',ctypes.c_ulonglong),('available',ctypes.c_ulonglong),('page_total',ctypes.c_ulonglong),('page_free',ctypes.c_ulonglong),('virtual_total',ctypes.c_ulonglong),('virtual_free',ctypes.c_ulonglong),('extended',ctypes.c_ulonglong)]
    m=Memory();m.length=ctypes.sizeof(m)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):return None
    return {'total_bytes':m.total,'available_bytes':m.available,'load_percent':m.load}


def ollama_process_memory():
    if os.name!='nt':return None
    try:
        p=subprocess.run(['powershell.exe','-NoProfile','-Command',
          "Get-Process -Name 'ollama*','llama-server*' -ErrorAction SilentlyContinue | Select-Object ProcessName,Id,WorkingSet64,PrivateMemorySize64 | ConvertTo-Json -Compress"],
          capture_output=True,text=True,timeout=10,check=True)
        return json.loads(p.stdout) if p.stdout.strip() else []
    except (OSError,ValueError,subprocess.SubprocessError):return None


def measure(name,messages,timeout,model=MODEL,num_ctx=4096,num_predict=384,format_spec='json'):
    payload={'model':model,'messages':messages,'format':format_spec,'stream':False,'think':False,'keep_alive':'5m',
             'options':{'temperature':0,'num_ctx':num_ctx,'num_predict':num_predict}}
    raw=json.dumps(payload,ensure_ascii=False).encode('utf-8');text=''.join(m['content'] for m in messages)
    before=physical_memory();before_process=ollama_process_memory(); samples=[];done=threading.Event()
    def sample():
        while not done.wait(.5):
            m=physical_memory()
            if m:samples.append(m['available_bytes'])
    thread=threading.Thread(target=sample,daemon=True);thread.start();started=time.perf_counter()
    item={'case':name,'prompt_characters':len(text),'prompt_utf8_bytes':len(text.encode('utf-8')),'request_bytes':len(raw),
          'num_ctx':num_ctx,'num_predict':num_predict,'memory_before':before,'ollama_processes_before':before_process}
    try:
        data=local_json('/api/chat',payload,timeout=timeout)
        item.update(completed=True,done_reason=data.get('done_reason'),output_characters=len(data.get('message',{}).get('content','')),
                    prompt_tokens=data.get('prompt_eval_count'),output_tokens=data.get('eval_count'),
                    load_seconds=data.get('load_duration',0)/1e9,prompt_eval_seconds=data.get('prompt_eval_duration',0)/1e9,
                    generation_seconds=data.get('eval_duration',0)/1e9,server_total_seconds=data.get('total_duration',0)/1e9,
                    output=data.get('message',{}).get('content',''))
    except Exception as exc:item.update(completed=False,error=type(exc).__name__)
    finally:
        item['wall_seconds']=round(time.perf_counter()-started,3);done.set();thread.join(timeout=1)
    item['memory_after']=physical_memory();item['minimum_available_bytes_during_request']=min(samples) if samples else None
    item['ollama_processes_after']=ollama_process_memory()
    try:item['ollama_loaded_models']=local_json('/api/ps').get('models',[])
    except Exception as exc:item['ollama_ps_error']=type(exc).__name__
    return item


def main():
    p=argparse.ArgumentParser();p.add_argument('--timeout',type=int,default=90);p.add_argument('--output',default=None);args=p.parse_args()
    output=Path(args.output) if args.output else Path('verification')/('ollama_timeout_diagnostics_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.json')
    if output.exists():raise SystemExit('Output exists; choose a new output path to preserve earlier measurements.')
    tags=local_json('/api/tags');model=next((m for m in tags.get('models',[]) if m['name']==MODEL),None)
    if not model:raise SystemExit('The exact local model is not installed.')
    report={'model':MODEL,'model_digest':model.get('digest'),'ollama_version':local_json('/api/version'),
            'dataset_manifest_sha256':digest(DERIVED/'manifest.json'),'loaded_before':local_json('/api/ps').get('models',[]),'cases':[]}
    tests=[('warmup',[{'role':'user','content':'Return JSON: {"ready":true}.'}],64)]
    rows=read(DERIVED,'test')
    for language in ('en','hi','kn'):
        row=next(r for r in rows if r['scenario_group']=='R00004' and r['language']==language)
        messages=convert_row(row)[0]['prompt']+[{'role':'user','content':'Return a JSON object with action (answer or clarify), metrics (an object), evidence_ids (an array of record IDs), and explanation (text). Use only records already supplied. If a needed value is missing, clarify.'}]
        tests.append((row['id'],messages,384))
    output.parent.mkdir(parents=True,exist_ok=True)
    for name,messages,max_tokens in tests:
        item=measure(name,messages,args.timeout,num_predict=max_tokens);report['cases'].append(item)
        output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({k:item.get(k) for k in ('case','completed','error','wall_seconds','prompt_tokens','output_tokens','load_seconds','prompt_eval_seconds','generation_seconds','output_characters')}),flush=True)

if __name__=='__main__':main()
