"""Check seed checksums, split isolation, schema and deterministic answers."""
import hashlib
import json
from pathlib import Path
from generate_advisor_dataset import expected_facts

ROOT=Path(__file__).resolve().parents[1]/'data'/'advisor_seed_v1'

def main():
    manifest=json.loads((ROOT/'manifest.json').read_text(encoding='utf-8'))
    groups={}; ids=set(); count=0
    for split in ('train','validation','test'):
        path=ROOT/(split+'.jsonl'); blob=path.read_bytes()
        if hashlib.sha256(blob).hexdigest()!=manifest['sha256'][split]: raise ValueError('Checksum mismatch: '+split)
        for line in blob.decode('utf-8').splitlines():
            row=json.loads(line); count+=1
            if row['id'] in ids: raise ValueError('Duplicate id')
            ids.add(row['id'])
            if row['split']!=split: raise ValueError('Incorrect split')
            previous=groups.setdefault(row['scenario_group'],split)
            if previous!=split: raise ValueError('Scenario leakage between splits')
            if not row['shop_context']['fictional'] or 'draft' not in row['review_status']: raise ValueError('Missing provenance/review label')
            calls=row['expected_tool_calls']
            if calls and expected_facts(row['scenario_group'],row['fictional_inputs']) != row['independently_computed_tool_results']:
                raise ValueError('Arithmetic mismatch: '+row['id'])
    if count!=manifest['examples'] or len(groups)!=manifest['scenario_groups']: raise ValueError('Manifest count mismatch')
    print(f'Validated {count} examples in {len(groups)} isolated scenario groups; all translations and advice remain draft.')

if __name__=='__main__': main()
