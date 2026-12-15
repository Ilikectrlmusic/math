from pathlib import Path
import gzip
import io
import csv
from contextlib import contextmanager


@contextmanager
def records(file):
    """Stream dictionaries to gzip with deterministic header."""
    file=Path(file)
    file.parent.mkdir(parents=True,exist_ok=True)
    with file.open('wb') as raw,gzip.GzipFile(fileobj=raw,mode='wb',mtime=0,filename='',compresslevel=6) as gz:
        with io.TextIOWrapper(gz,encoding='utf-8',newline='') as f:
            w=None
            def save(rec):
                nonlocal w
                if w is None:
                    w=csv.DictWriter(f,rec.keys(),lineterminator='\n')
                    w.writeheader()
                w.writerow(rec)
            yield save


def trace_row(key,i,t):
    return dict(**key,node=i,t1=t.times[1],v1=t.velocities[1],v2=t.velocities[2],
                v3=t.velocities[3],v4=t.velocities[4],u0=t.commands[0],u1=t.commands[1],
                u2=t.commands[2],u3=t.commands[3],energy=t.energy,khat=t.khat,xihat=t.xhat,
                first=t.first,fast=t.fast,sent=t.sent,received=t.received)


def input_row(key,tree,i,param):
    k,xi,n,w=param
    return dict(**key,node=i,parent=tree.parent[i],level=tree.depth[i],k=k,xi=xi,
                noise=''.join('+' if t>0 else '-' for t in n),
                residual=''.join('+' if t>0 else '-' for t in w))

