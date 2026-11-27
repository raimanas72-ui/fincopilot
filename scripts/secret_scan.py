"""Report potential credentials by filename only; never print matching text."""
import argparse
import re
import sys
import zipfile
from pathlib import Path, PurePosixPath

ROOT=Path(__file__).resolve().parents[1]
# Fragments prevent scanners from mistaking their own patterns for credentials.
PATTERNS=[re.compile(x) for x in (
    r'\b'+'sk-'+r'(?:proj-)?[A-Za-z0-9_-]{20,}(?![A-Za-z0-9_-])',
    r'\b'+'AKIA'+r'[A-Z0-9]{16}\b',
    r'\b'+'ghp_'+r'[A-Za-z0-9]{30,}\b',
    r'\b'+'github_pat_'+r'[A-Za-z0-9_]{30,}\b',
    r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----')]
ASSIGN=re.compile(r'^\s*(?:export\s+)?([A-Za-z_][\w]*)\s*=\s*(.*?)\s*$',re.I)
SECRET_NAME=re.compile(r'(?:^|_)(?:API_KEY|SECRET_KEY|ACCESS_TOKEN|PASSWORD|PRIVATE_KEY|SECRET_ACCESS_KEY|ACCESS_KEY_ID|TOKEN)$',re.I)
PLACEHOLDER=re.compile(r'^(?:|none|null|false|true|<[^>]*>|\$\{[^}]+\}|your[_ -].*|replace[_ -].*|changeme|example|placeholder|dummy|test|redacted|not[_ -]set)$',re.I)
TEXT_SUFFIXES={'.py','.md','.txt','.json','.jsonl','.csv','.yml','.yaml','.toml','.ini','.cfg','.js','.ts','.html','.css','.sh','.ps1','.example','.gitignore'}
PRIVATE_EXTENSIONS={'.db','.sqlite','.sqlite3','.bak','.backup','.onnx','.gguf','.safetensors','.pt','.pth','.ckpt','.bin','.wav','.mp3','.m4a','.flac','.pem','.key','.p12','.pfx'}

def private_path(name):
    p=PurePosixPath(str(name).replace('\\','/'));lower=p.name.casefold();parts=[x.casefold() for x in p.parts]
    if any(part in ('.git','.venv','venv','__pycache__','.agents','.codex','.aws','node_modules') for part in parts):return True
    if lower=='.env' or (lower.startswith('.env.') and lower!='.env.example') or lower in ('apikey.txt','credentials','credentials.json'):return True
    if p.suffix.lower() in PRIVATE_EXTENSIONS or any(x in lower for x in ('.db-','.sqlite-','.sqlite3-')):return True
    if lower.endswith('.onnx.json') or 'backup' in lower or lower.endswith('.pyc'):return True
    return False

def findings(data):
    text=data.decode('utf-8',errors='replace')
    if any(pattern.search(text) for pattern in PATTERNS):return True
    if b'\x00' in data:return False
    for line in text.splitlines():
        match=ASSIGN.match(line)
        if not match or not SECRET_NAME.search(match.group(1)):continue
        value=match.group(2).strip().strip('"\'')
        if value and not re.search(r'[\s()\[\]{}]',value) and not PLACEHOLDER.fullmatch(value):return True
    return False

def scan_bytes(name,data):
    return not private_path(name) and findings(data)

def scan_workspace():
    found=[];skipped=0
    for path in ROOT.rglob('*'):
        rel=path.relative_to(ROOT).as_posix()
        if path.is_symlink() or not path.is_file() or private_path(rel):continue
        if path.suffix.lower()=='.zip':
            try:
                with zipfile.ZipFile(path) as archive:
                    for entry in archive.infolist():
                        if entry.is_dir():continue
                        if private_path(entry.filename):skipped+=1;continue
                        if entry.file_size>20*1024*1024:skipped+=1;continue
                        if findings(archive.read(entry)):found.append(rel+'::'+entry.filename)
            except (OSError,zipfile.BadZipFile):skipped+=1
        elif path.suffix.lower() in TEXT_SUFFIXES or path.name in ('.gitignore','Modelfile'):
            if path.stat().st_size>20*1024*1024:skipped+=1;continue
            if findings(path.read_bytes()):found.append(rel)
    return sorted(set(found)),skipped

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--archive',type=Path);args=ap.parse_args()
    if args.archive:
        found=[];private=[]
        with zipfile.ZipFile(args.archive) as archive:
            for entry in archive.infolist():
                if entry.is_dir():continue
                parts=PurePosixPath(entry.filename).parts
                if private_path(entry.filename) or 'data' in (p.casefold() for p in parts) or PurePosixPath(entry.filename).suffix.lower()=='.zip':private.append(entry.filename)
                elif findings(archive.read(entry)):found.append(entry.filename)
        print('Archive scan: potential credential files:',len(found),'private artifact files:',len(private))
        for name in sorted(found):print('POTENTIAL_CREDENTIAL',name)
        for name in sorted(private):print('PRIVATE_ARTIFACT',name)
        return 1 if found or private else 0
    found,skipped=scan_workspace()
    print('Workspace scan: potential credential files:',len(found),'skipped oversized or private archive entries:',skipped)
    for name in found:print('POTENTIAL_CREDENTIAL',name)
    return 1 if found else 0

if __name__=='__main__':sys.exit(main())
