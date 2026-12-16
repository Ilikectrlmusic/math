"""Recover omitted motion data in a new directory from the pinned Git revision."""
import argparse
import hashlib
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BASE = 'b083b0bb6ef666bf1288268a9d6be9997677e5c1'

def records():
    for row in Path(__file__).with_name('motion-files.tsv').read_text().splitlines():
        name, size, digest = row.split('\t')
        path=Path(name)
        if path.parts[0]!='motion' or '..' in path.parts:
            raise ValueError(name)
        stage='base' if path.parts[1]=='results' else path.parts[1]
        yield stage,name,int(size),digest

def main():
    jobs=list(records())
    stages=sorted({j[0] for j in jobs})
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('stage',choices=stages+['all','list'])
    ap.add_argument('destination',nargs='?',type=Path,help='new directory, must not exist')
    args=ap.parse_args()
    if args.stage=='list':
        for stage in stages:
            sizes=[j[2] for j in jobs if j[0]==stage]
            print(f'{stage:12} {len(sizes):4} files  {sum(sizes)/2**20:7.1f} MiB')
        return
    if not args.destination or args.destination.exists():
        ap.error('Choose a new destination directory')
    git=['git','-C',str(ROOT),'cat-file']
    if subprocess.run(git+['-e',BASE+'^{commit}'],stderr=subprocess.DEVNULL).returncode:
        raise SystemExit('Missing historical commit. In a shallow clone run: git fetch --depth=1 origin '+BASE)
    selected=[j for j in jobs if args.stage in ('all',j[0])]
    dest=args.destination
    dest.mkdir(parents=True)
    with subprocess.Popen(git+['--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        for _,name,size,digest in selected:
            proc.stdin.write(f'{BASE}:{name}\n'.encode())
            proc.stdin.flush()
            header=proc.stdout.readline().split()
            if len(header)!=3 or header[1]!=b'blob' or int(header[2])!=size:
                raise ValueError(f'Invalid source for {name}')
            data=proc.stdout.read(size)
            if proc.stdout.read(1)!=b'\n' or hashlib.sha256(data).hexdigest()!=digest:
                raise ValueError(f'Invalid content for {name}')
            output=dest/name
            output.parent.mkdir(parents=True,exist_ok=True)
            with output.open('xb') as f:
                f.write(data)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('git cat-file failed')
    print(f'Restored and checked {len(selected)} files in {dest.resolve()}')
if __name__=='__main__':
    main()
