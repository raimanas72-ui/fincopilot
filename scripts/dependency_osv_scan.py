"""Query OSV for installed PyPI packages; send only names and versions."""
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

packages=json.loads(subprocess.check_output([sys.executable,'-m','pip','list','--format=json'],text=True))
queries=[{'package':{'name':p['name'],'ecosystem':'PyPI'},'version':p['version']} for p in packages]
request=urllib.request.Request('https://api.osv.dev/v1/querybatch',
    data=json.dumps({'queries':queries}).encode(),headers={'Content-Type':'application/json'},method='POST')
with urllib.request.urlopen(request,timeout=45) as response: results=json.load(response)['results']
if len(results)!=len(packages): raise RuntimeError('Incomplete vulnerability scan response')
findings=[{'package':p['name'],'version':p['version'],'advisories':sorted(v['id'] for v in result.get('vulns',[]))}
          for p,result in zip(packages,results) if result.get('vulns')]
report={'source':'https://api.osv.dev/v1/querybatch','scope':'installed PyPI package versions in this interpreter; OSV matches are advisory warnings, not confirmed exploitability','package_count':len(packages),'findings':findings}
destination=Path(__file__).resolve().parents[1]/'verification'/'dependency_osv_security_review.json'
destination.parent.mkdir(exist_ok=True); destination.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print('OSV packages checked:',len(packages),'packages with advisory matches:',len(findings))
for item in findings: print(item['package'],item['version'],','.join(item['advisories']))
