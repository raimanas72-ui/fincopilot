"""Experimental local-only LoRA SFT. Never downloads a model or replaces Ollama."""
import argparse
import importlib.metadata
import json
import os
from pathlib import Path

os.environ['HF_HUB_OFFLINE']='1'
os.environ['TRANSFORMERS_OFFLINE']='1'
os.environ['WANDB_DISABLED']='true'


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--base-model',required=True,help='Existing local Hugging Face model directory')
    parser.add_argument('--output',required=True,help='New experimental checkpoint directory')
    parser.add_argument('--experimental-unreviewed',action='store_true',help='Explicitly permit the unreviewed seed dataset')
    parser.add_argument('--resume',default=None)
    parser.add_argument('--seed',type=int,default=42)
    parser.add_argument('--max-length',type=int,default=2048)
    parser.add_argument('--max-steps',type=int,default=20)
    parser.add_argument('--converted-dataset',default=None,help='Optional converted retail dataset directory; test split is never read')
    args=parser.parse_args()
    if not args.experimental_unreviewed: raise SystemExit('Seed data is unreviewed. Supply --experimental-unreviewed only for a labelled experiment.')
    base=Path(args.base_model).resolve(); output=Path(args.output).resolve()
    if not (base/'config.json').is_file(): raise SystemExit('A local Hugging Face model directory with config.json is required; an Ollama/GGUF blob is not sufficient.')
    if output==base or base in output.parents: raise SystemExit('Output must not be inside the base model directory.')
    if output.exists() and not args.resume: raise SystemExit('Output already exists; use a new directory or an explicit checkpoint to resume.')
    from datasets import Dataset
    from transformers import AutoTokenizer, AutoModelForCausalLM
    from peft import LoraConfig
    from trl import SFTConfig, SFTTrainer
    import torch
    if not torch.cuda.is_available(): raise SystemExit('This experimental configuration requires a CUDA GPU; none was detected.')
    root=Path(__file__).resolve().parents[1]; folder=Path(args.converted_dataset).resolve() if args.converted_dataset else root/'data'/'advisor_seed_v1'
    import sys; sys.path.insert(0,str(root/'scripts'))
    if args.converted_dataset:
        import hashlib
        manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
        for split in ('train','validation'):
            path=folder/(split+'.jsonl')
            if hashlib.sha256(path.read_bytes()).hexdigest()!=manifest['files'][path.name]: raise ValueError('Converted dataset checksum mismatch: '+split)
    else:
        from validate_advisor_dataset import main as validate
        validate()
    tokenizer=AutoTokenizer.from_pretrained(str(base),local_files_only=True)
    if tokenizer.pad_token is None: tokenizer.pad_token=tokenizer.eos_token
    def read(split):
        rows=[json.loads(line) for line in (folder/(split+'.jsonl')).read_text(encoding='utf-8').splitlines()]
        result=[]
        for row in rows:
            if args.converted_dataset:
                prompt=tokenizer.apply_chat_template(row['prompt'],tokenize=False,add_generation_prompt=True)
                answer=row['completion']
            else:
                prompt='Fictional shop question: '+row['user_messages'][0]+'\nVerified synthetic facts: '+json.dumps(row['independently_computed_tool_results'],ensure_ascii=False)+'\nAnswer:'
                answer=' '+row['grounded_final_explanation']
            if len(tokenizer(prompt+answer)['input_ids'])>args.max_length: raise ValueError('Context exceeds max length: '+row['id'])
            result.append({'prompt':prompt,'completion':answer})
        return Dataset.from_list(result)
    train,valid=read('train'),read('validation')
    model=AutoModelForCausalLM.from_pretrained(str(base),local_files_only=True,torch_dtype=torch.float16)
    config=SFTConfig(output_dir=str(output),max_length=args.max_length,max_steps=args.max_steps,seed=args.seed,
        per_device_train_batch_size=1,gradient_accumulation_steps=4,learning_rate=0.0001,save_strategy='steps',save_steps=10,
        logging_steps=1,report_to='none',completion_only_loss=True)
    lora=LoraConfig(r=8,lora_alpha=16,lora_dropout=0.05,target_modules=['q_proj','v_proj'],task_type='CAUSAL_LM')
    trainer=SFTTrainer(model=model,args=config,train_dataset=train,eval_dataset=valid,processing_class=tokenizer,peft_config=lora)
    output.mkdir(parents=True,exist_ok=True)
    (output/'experiment.json').write_text(json.dumps({'experimental':True,'review_status':'unreviewed draft','seed':args.seed,
        'max_steps':args.max_steps,'max_length':args.max_length,'base_model':str(base),
        'versions':{p:importlib.metadata.version(p) for p in ('torch','transformers','trl','peft','datasets')}},indent=2),encoding='utf-8')
    trainer.train(resume_from_checkpoint=args.resume)
    trainer.save_model(str(output/'adapter'))
    print(json.dumps(trainer.evaluate(),indent=2))

if __name__=='__main__': main()
