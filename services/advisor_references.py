"""Read local reference data as data, never as model or executable instructions."""
import json
import re
from pathlib import Path


def find_references(question):
    data=json.loads((Path(__file__).resolve().parents[1]/'data'/'advisor_reference_v1.json').read_text(encoding='utf-8'))
    words=set(re.findall(r'[a-z]+',str(question).casefold()))
    return [{'id':entry['id'],'summary':entry['summary'],'source':entry['source'],
             'source_version':entry['source_version'],'scope':entry['scope']} for entry in data['entries']
            if words.intersection(entry['keywords'])][:2]
