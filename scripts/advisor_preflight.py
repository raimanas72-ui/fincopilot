"""Report local hardware and training prerequisites without downloading anything."""
import ctypes
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path


def main():
    info={'python':sys.version.split()[0], 'platform':platform.platform(), 'disk_free_bytes':shutil.disk_usage(Path.cwd()).free,
          'nvidia_smi':None,'torch_installed':importlib.util.find_spec('torch') is not None,
          'transformers_installed':importlib.util.find_spec('transformers') is not None}
    if os.name=='nt':
        class Memory(ctypes.Structure):
            _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong),('total',ctypes.c_ulonglong),('available',ctypes.c_ulonglong),('page_total',ctypes.c_ulonglong),('page_free',ctypes.c_ulonglong),('virtual_total',ctypes.c_ulonglong),('virtual_free',ctypes.c_ulonglong),('extended',ctypes.c_ulonglong)]
        m=Memory(); m.length=ctypes.sizeof(m)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
            info['physical_ram_total_bytes']=m.total; info['physical_ram_available_bytes']=m.available
        try:
            proc=subprocess.run(['powershell.exe','-NoProfile','-Command',
                'Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM | ConvertTo-Json -Compress'],
                capture_output=True,text=True,timeout=15,check=True)
            info['display_adapters']=json.loads(proc.stdout)
            info['display_adapter_note']='Windows-reported AdapterRAM may not represent usable dedicated GPU memory.'
        except (OSError,subprocess.SubprocessError,ValueError): info['display_adapter_note']='Display adapter could not be inspected.'
    binary=shutil.which('nvidia-smi')
    if binary:
        try:
            p=subprocess.run([binary,'--query-gpu=name,memory.total,memory.free','--format=csv,noheader'],capture_output=True,text=True,timeout=10,check=True)
            info['nvidia_smi']=p.stdout.strip()
        except (OSError,subprocess.SubprocessError) as e: info['nvidia_error']=type(e).__name__
    else: info['nvidia_error']='nvidia-smi unavailable; GPU model and memory unverified'
    print(json.dumps(info,indent=2))

if __name__=='__main__': main()
