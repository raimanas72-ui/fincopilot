"""Merge a local PEFT adapter into its matching local base; no downloads."""
import argparse
import os
from pathlib import Path
os.environ['HF_HUB_OFFLINE']='1'
os.environ['TRANSFORMERS_OFFLINE']='1'


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--base-model',required=True)
    p.add_argument('--adapter',required=True)
    p.add_argument('--output',required=True)
    args=p.parse_args()
    base=Path(args.base_model).resolve(); adapter=Path(args.adapter).resolve(); out=Path(args.output).resolve()
    if not (base/'config.json').is_file() or not (adapter/'adapter_config.json').is_file():
        raise SystemExit('Existing local base and PEFT adapter files are required.')
    if out.exists() or out==base or base in out.parents or adapter in out.parents:
        raise SystemExit('Choose a new output directory outside the base and adapter directories.')
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from peft import PeftModel
    model=AutoModelForCausalLM.from_pretrained(str(base),local_files_only=True)
    merged=PeftModel.from_pretrained(model,str(adapter),local_files_only=True).merge_and_unload()
    merged.save_pretrained(str(out),safe_serialization=True)
    AutoTokenizer.from_pretrained(str(base),local_files_only=True).save_pretrained(str(out))
    print('Merged local adapter into a new directory; validate before deployment.')

if __name__=='__main__': main()
