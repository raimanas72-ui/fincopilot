"""Measure a maximal synthetic transaction upload in an isolated temporary DB."""
import argparse
import ctypes
from ctypes import wintypes
import io
import json
import os
import sys
import tempfile
import threading
import time
import tracemalloc
import wave
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import database
from services import auth
from services import gst_store
from services.gst_import import COLUMNS
from services.business_context import set_business
from ingestion import import_csv
from agents import gst_agent
from utils.upload_safety import MAX_CSV_BYTES,MAX_CSV_ROWS,MAX_AUDIO_BYTES,checked_audio

def resident_bytes():
    if os.name!='nt':return None
    class Counters(ctypes.Structure):
        _fields_=[('cb',ctypes.c_ulong),('PageFaultCount',ctypes.c_ulong),('PeakWorkingSetSize',ctypes.c_size_t),('WorkingSetSize',ctypes.c_size_t),('QuotaPeakPagedPoolUsage',ctypes.c_size_t),('QuotaPagedPoolUsage',ctypes.c_size_t),('QuotaPeakNonPagedPoolUsage',ctypes.c_size_t),('QuotaNonPagedPoolUsage',ctypes.c_size_t),('PagefileUsage',ctypes.c_size_t),('PeakPagefileUsage',ctypes.c_size_t)]
    c=Counters();c.cb=ctypes.sizeof(c)
    kernel=ctypes.WinDLL('kernel32',use_last_error=True);psapi=ctypes.WinDLL('psapi',use_last_error=True)
    kernel.GetCurrentProcess.restype=wintypes.HANDLE
    psapi.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(Counters),wintypes.DWORD]
    psapi.GetProcessMemoryInfo.restype=wintypes.BOOL
    ok=psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(),ctypes.byref(c),c.cb)
    return int(c.WorkingSetSize) if ok else None

def maximum_csv():
    header='date,type,party,item,quantity,amount,payment_mode,status\n'
    name='🟢'*255
    row='2026-10-01,sale,'+name+','+name+',1,10.00,cash,paid\n'
    base=(header+row*MAX_CSV_ROWS).encode('utf8')
    needed=MAX_CSV_BYTES-len(base)
    if not 0<=needed<=246*MAX_CSV_ROWS:raise ValueError('Cannot construct boundary fixture')
    rows=[]
    for _ in range(MAX_CSV_ROWS):
        extra=min(needed,246);needed-=extra
        rows.append(row.replace('2026-10-01','2026-10-01'+' '*extra,1))
    data=(header+''.join(rows)).encode('utf8')
    if len(data)!=MAX_CSV_BYTES or needed:raise ValueError('Fixture does not hit byte limit')
    return data

def maximum_invoice_csv():
    header='supplier_gstin,invoice_no,invoice_date,taxable_value,tax_amount\n'
    def row(index,wide_spaces):
        gstin='29ABCDE0001F1Z5'+chr(160)*wide_spaces+' '*(241-wide_spaces)
        invoice=f'INV{index:04d}'+chr(0x1f7e2)*249
        return gstin+','+invoice+','+'2026-10-01'+' '*246+','+'10'+' '*254+','+'1'+' '*255+'\n'
    base=(header+''.join(row(i,0) for i in range(MAX_CSV_ROWS))).encode('utf8')
    needed=MAX_CSV_BYTES-len(base)
    if not 0<=needed<=241*MAX_CSV_ROWS:raise ValueError('Cannot construct invoice boundary fixture')
    rows=[]
    for i in range(MAX_CSV_ROWS):
        extra=min(needed,241);needed-=extra;rows.append(row(i,extra))
    data=(header+''.join(rows)).encode('utf8')
    if len(data)!=MAX_CSV_BYTES or needed:raise ValueError('Invoice fixture does not hit byte limit')
    return data

def maximum_wav():
    target=io.BytesIO()
    with wave.open(target,'wb') as out:
        out.setnchannels(2);out.setsampwidth(2);out.setframerate(48000)
        out.writeframes(b'\0'*(MAX_AUDIO_BYTES-44))
    data=target.getvalue()
    if len(data)!=MAX_AUDIO_BYTES:raise ValueError('WAV fixture does not hit byte limit')
    return data

def maximum_gst_csv():
    header=','.join(COLUMNS)+'\n';shape=dict.fromkeys(COLUMNS,'')
    shape.update(direction='purchase',document_type='invoice',supplier_gstin='29ABCDE0001F1Z5',recipient_gstin='29ABCDE9999F1Z5',
      party_name=chr(0x1f7e2)*190,document_date='2026-10-05',place_of_supply='29',reverse_charge='0',invoice_total='118.00',
      line_number='1',description=chr(0x1f7e2)*190,taxable_value='100.00',gst_rate='18',cgst='9.00',sgst_utgst='9.00',igst='0',cess='0')
    def row(i,padding):
        values=dict(shape,document_number=f'INV{i:04d}'+chr(0x1f7e2)*100,hsn_sac=' '*padding)
        return ','.join(values[k] for k in COLUMNS)+'\n'
    base=(header+''.join(row(i,0) for i in range(MAX_CSV_ROWS))).encode('utf8');needed=MAX_CSV_BYTES-len(base)
    if not 0<=needed<=256*MAX_CSV_ROWS:raise ValueError('Cannot construct GST boundary fixture')
    rows=[]
    for i in range(MAX_CSV_ROWS):
        extra=min(needed,256);needed-=extra;rows.append(row(i,extra))
    data=(header+''.join(rows)).encode('utf8')
    if len(data)!=MAX_CSV_BYTES or needed:raise ValueError('GST fixture does not hit byte limit')
    return data

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path);ap.add_argument('--kind',choices=('transaction','gst','reconciliation','audio'),default='transaction');args=ap.parse_args()
    output=args.output or ROOT/'verification'/('upload_memory_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.json')
    if output.exists():raise SystemExit('Refusing to overwrite existing measurement')
    data=maximum_csv() if args.kind=='transaction' else maximum_gst_csv() if args.kind=='gst' else maximum_invoice_csv() if args.kind=='reconciliation' else maximum_wav();samples=[];stop=threading.Event()
    with tempfile.TemporaryDirectory() as folder,patch.object(database,'DB_PATH',Path(folder)/'synthetic.db'):
        database.init_db();auth.migrate();account=auth.signup('Synthetic','upload@example.test','synthetic password 123','Fictional','Retail','English');set_business(account)
        if args.kind=='gst':gst_store.initialize();gst_store.save_profile(account,'29ABCDE9999F1Z5','Fictional','29')
        baseline=resident_bytes()
        if baseline is not None:samples.append(baseline)
        def sample():
            while not stop.wait(.01):
                value=resident_bytes()
                if value is not None:samples.append(value)
        thread=threading.Thread(target=sample,daemon=True);tracemalloc.start();thread.start();start=time.perf_counter()
        try:
            if args.kind=='transaction':count=import_csv(io.BytesIO(data))
            elif args.kind=='gst':count=gst_store.save_reviewed(data,account,'synthetic.csv',True)
            elif args.kind=='reconciliation':
                summary,details=gst_agent.run(io.BytesIO(data),io.BytesIO(data));count=len(details)
            else:count=len(checked_audio(io.BytesIO(data)))
            elapsed=time.perf_counter()-start
        finally:
            value=resident_bytes()
            if value is not None:samples.append(value)
            stop.set();thread.join(timeout=2);_,peak=tracemalloc.get_traced_memory();tracemalloc.stop();set_business(None)
    scope={'transaction':'isolated fictional transaction CSV; maximum permitted bytes and rows','gst':'isolated fictional GST invoice import; maximum permitted bytes and rows','reconciliation':'isolated fictional comparison of two invoice CSVs; maximum permitted bytes and rows per file','audio':'synthetic WAV validation only; maximum permitted bytes, no speech model inference'}[args.kind]
    report={'scope':scope,'input_bytes_per_file':len(data),'input_file_count':2 if args.kind=='reconciliation' else 1,'rows':count if args.kind!='audio' else None,'validated_audio_bytes':count if args.kind=='audio' else None,'max_field_characters':256 if args.kind!='audio' else None,'elapsed_seconds':round(elapsed,3),
      'baseline_process_working_set_bytes':baseline,'sampled_peak_process_working_set_bytes':max(samples) if samples else None,
      'sampled_peak_increase_bytes':max(samples)-baseline if samples and baseline is not None else None,'python_tracemalloc_peak_bytes':peak,'sample_interval_seconds':.01,'sample_count':len(samples),
      'limitations':'Working set is sampled and may miss brief peaks; tracemalloc excludes native allocations. This is one constructed input and not a worst-case CPU or memory guarantee.'}
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('x',encoding='utf8') as f:json.dump(report,f,indent=2);f.write('\n')
    print(json.dumps(report,indent=2));print('Saved',output)

if __name__=='__main__':main()
