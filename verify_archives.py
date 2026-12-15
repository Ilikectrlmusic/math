"""Offline integrity check for the WSL handoff. Run from a full checkout with Python 3."""
import subprocess
from pathlib import Path
import gzip
import zipfile
from collections import Counter
import sys

def main():
    root=Path(__file__).resolve().parent
    subs=('motion','dwell') if len(sys.argv)==1 else tuple(sys.argv[1:])
    files=subprocess.check_output(['git','ls-files','-z','--',*subs],cwd=root).decode().strip('\0').split('\0')
    seen=Counter()
    errors=[]
    if not files or not files[0]:
        raise SystemExit('No tracked files in requested paths')
    for name in files:
        p=root/name
        try:
            if not p.is_file():
                raise FileNotFoundError('missing file, check sparse checkout')
            with p.open('rb') as f:
                start=f.read(65536)
                if start and not start.strip(b'\0'):
                    raise ValueError('all zeros at start')
            if p.suffix in ['.zip','.npz']:
                with zipfile.ZipFile(p) as z:
                    bad=z.testzip()
                    if bad is not None:
                        raise ValueError('CRC mismatch for '+bad)
                seen[p.suffix]+=1
            if p.suffix=='.gz':
                with gzip.open(p,'rb') as f:
                    while f.read(1024*1024):
                        pass
                seen[p.suffix]+=1
            seen['files']+=1
        except Exception as ex:
            errors.append(name)
            print('ERROR',name,str(ex),flush=True)
    print('Readability and archive checks',dict(seen),'errors',len(errors))
    if errors:
        raise SystemExit(1)

if __name__=='__main__':
    main()
