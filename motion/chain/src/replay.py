"""Paired physical tests. Every trajectory uses actual gain and load fixed at time 0."""
from device import Device,Q
from random import Random
from itertools import product
from pathlib import Path
import csv
import json
import gzip
import io
from contextlib import contextmanager
from time import perf_counter

@contextmanager
def text_gzip(path):
    with gzip.GzipFile(str(path),mode="wb",mtime=0,compresslevel=6) as st:
        with io.TextIOWrapper(st,encoding="utf-8",newline="") as f:yield f

def samples(D,seed,reps):
    n=D.n
    rng=Random(seed)
    def unif():return Q(rng.randrange(10**8+1),10**8)
    for group in ('uniform','corners','active','core','alternating','near','first'):
        for rep in range(reps):
            v=''.join(rng.choice("HL") for _ in range(n))
            if group=="core":
                left=''.join(rng.choice('HL') for _ in range(6))
                while 'LL' in left:left=''.join(rng.choice('HL') for _ in range(6))
                v=left+'H'+'L'*8
            if group=='alternating':v='LH'*4+'L'*7
            if group in ('core','alternating') and rng.randrange(2):v=v[::-1]
            bit=rng.randrange(2)
            Ks=[];Ys=[]
            for i,(letter,u) in enumerate(zip(v,D.probe)):
                if group=='uniform':
                    k=D.q+(1-D.q)*unif();y=2*unif()-1
                elif group=='corners':
                    k=rng.choice((D.q,Q(1)));y=rng.choice((-1,1))
                elif group=='first':
                    # Force an extremal pilot peak on a random edge; test other edges too.
                    k,y=(Q(1),Q(-1)) if i%2==bit else (D.q,Q(1))
                else:
                    if letter=='H':
                        hi=Q(1);a=D.q*u+1
                    else:
                        p=D.r
                        if group=='near':p+=Q(rng.randrange(-5000,5001),10**9)
                        hi=D.q/p;a=u*hi-1
                    if group=='near':
                        k=D.q+(hi-D.q)*unif()
                    else:
                        k=rng.choice((D.q,hi))
                    y=k*u-a
                Ks.append(k);Ys.append(y)
            yield (group,seed,rep),(Ks,Ys)

def main():
    conf=json.loads(Path('configs/replay.json').read_text())
    dev=Device()
    begin=perf_counter()
    k=0;n=0
    Path('data').mkdir(exist_ok=True)
    with text_gzip('data/parameters.csv.gz') as f,text_gzip('data/replays.csv.gz') as g:
        base=['group','seed','rep']
        raw=csv.writer(f,lineterminator='\n')
        raw.writerow(base+[f'k{i}' for i in range(15)]+[f'xi{i}' for i in range(15)])
        out=csv.writer(g,lineterminator='\n')
        for seed in conf['seeds']:
            for idx,params in samples(dev,seed,conf['reps']):
                raw.writerow(list(idx)+params[0]+params[1]);k+=1
                for mode,bits in [(s,None) for s in conf['modes']]+[('closed',b) for b in conf['grids']]:
                    z=dev.evaluate(params,mode,bits)
                    if not n:out.writerow(base+list(z))
                    out.writerow(list(idx)+list(z.values()));n+=1
            print('seed',seed,'scenarios',k,'runs',n,'seconds',round(perf_counter()-begin,2),flush=True)
    print('final scenarios',k,'runs',n)
if __name__=='__main__':main()
