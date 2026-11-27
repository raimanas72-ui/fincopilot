"""Create a conservative source sample ZIP, excluding local data and secrets."""
import argparse
import os
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from secret_scan import findings, private_path

ROOT_FILES={'app.py','branding.py','database.py','evaluation.py','ingestion.py','landing.py','setup_demo.py','ui.py',
            'requirements.txt','requirements-speech.txt','requirements-training.txt','.env.example','.gitignore','README.md',
            'README_LOCALISATION.md','README_ADVISOR.md','README_RETAIL_DATASET.md','README_MULTITURN_DATASET.md','README_RETAIL_MULTITURN_V2.md'}
CODE_DIRS={'agents','services','utils','scripts','tests'}
NOTICE=('This is a source-only sample. It excludes all local data directories, databases, backups, '
        'synthetic dataset packages, voice model files, existing archives and environment files other than '
        '.env.example. Some dataset tests and sample-data instructions require separately supplied files. '
        'Install dependencies and local models separately. Never overwrite an existing database.\n')

def selected(root):
    for name in sorted(ROOT_FILES):
        path=root/name
        if path.is_file() and not path.is_symlink():yield path
    for dirname in sorted(CODE_DIRS):
        folder=root/dirname
        if not folder.exists():continue
        for path in sorted(folder.rglob('*.py')):
            rel=path.relative_to(root).as_posix()
            if path.is_file() and not path.is_symlink() and not private_path(rel):yield path
    branding=root/'assets'/'branding'
    for name in ('favicon.png','favicon.svg','horizontal.png','horizontal.svg','icon.png','icon.svg','login.png','login.svg'):
        path=branding/name
        if path.is_file() and not path.is_symlink():yield path

def create(root,output):
    output=output.resolve();root=root.resolve()
    if output.exists():raise FileExistsError('Output exists; choose a new filename')
    if not output.parent.is_dir():raise ValueError('Output directory does not exist')
    files=list(selected(root));found=[]
    for path in files:
        rel=path.relative_to(root).as_posix()
        if private_path(rel) or root not in path.resolve().parents:raise ValueError('Unsafe input path')
        if findings(path.read_bytes()):found.append(rel)
    if found:raise ValueError('Potential credential in selected files: '+', '.join(found))
    # Write in the destination directory and only publish after rechecking it.
    fd,temp_name=tempfile.mkstemp(prefix='.fincopilot-sample-',suffix='.tmp',dir=output.parent);os.close(fd)
    try:
        with zipfile.ZipFile(temp_name,'w',compression=zipfile.ZIP_DEFLATED) as archive:
            for path in files:archive.write(path,path.relative_to(root).as_posix())
            archive.writestr('SAMPLE_ARCHIVE_README.txt',NOTICE)
        with zipfile.ZipFile(temp_name) as archive:
            expected={p.relative_to(root).as_posix() for p in files}|{'SAMPLE_ARCHIVE_README.txt'}
            if set(archive.namelist())!=expected:raise ValueError('Unexpected archive members')
            for entry in archive.infolist():
                if private_path(entry.filename) or Path(entry.filename).suffix.lower()=='.zip' or findings(archive.read(entry)):raise ValueError('Archive contains a prohibited file or potential credential: '+entry.filename)
        os.rename(temp_name,output)
    finally:
        if os.path.exists(temp_name):os.unlink(temp_name)
    return len(files)

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    count=create(ROOT,args.output);print('Created checked source sample ZIP:',args.output,'files:',count)
    print('Sample excludes local databases, backups, model files, archives, environment files and data directories.')

if __name__=='__main__':main()
