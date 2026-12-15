"""Bounded-box planner. C++ is a candidate search accelerator; no certificate uses it."""
import ctypes as ct
from itertools import product
from pathlib import Path
import subprocess
import hashlib
import tempfile
from functools import lru_cache
from time import perf_counter
from math import inf

@lru_cache(None)
def library():
    src=Path(__file__).with_name('engine.cpp')
    with tempfile.TemporaryDirectory() as path:
        so=Path(path)/'planner.so'
        subprocess.run(['g++','-std=c++17','-O3','-Wall','-fPIC','-shared',str(src),'-o',str(so)],check=True)
        lib=ct.CDLL(str(so))
    lib.propose.argtypes=[ct.c_int,ct.c_int,ct.POINTER(ct.c_double),ct.c_int,ct.POINTER(ct.c_int),ct.POINTER(ct.c_uint64),ct.c_int]
    lib.propose.restype=ct.c_int
    return lib

def key(s):
    return sum((x=='L')<<i for i,x in enumerate(s))

def decode(code,n):
    return ''.join(str((code>>(3*j))&7) for j in range(n))

@lru_cache(None)
def labels(n):
    return [''.join(s) for s in product('HL',repeat=n) if s<=s[::-1]]

def propose(params,R,words,stop=False):
    n=len(params)
    par=(ct.c_double*(6*n))(*(float(x) for xs in params for x in xs))
    seq=(ct.c_int*len(words))(*(key(s) for s in words))
    out=(ct.c_uint64*len(words))()
    nfail=library().propose(n,R,par,len(words),seq,out,int(stop))
    assert nfail>=0
    if stop and nfail:
        return {},[words[next(i for i,v in enumerate(out) if v==0)]]
    return ({s:decode(code,n) for s,code in zip(words,out) if code},
            [s for s,code in zip(words,out) if not code])

def secants(w,d,extra,scale,limits):
    """F_i shifted up by extra. The L wing includes a full quadratic on each box."""
    q=1/(1+w*w);r=(w-1)/(w*w+w-1);B=1/(w-1);D=q/(1-q)
    Z=(w-1)**2/(w*w+2*w-1)
    E=D*(2/r-1)
    result=[]
    for x,(l,h) in zip(d,limits):
        z=Z-scale*x
        assert z>0 and l<h
        g=scale/(4*D*z)
        result.append((q,extra-q*x, 1/r+g*(h+l+2*E*x),
                        extra+B*x/r+g*(E*E*x*x-l*h),l,h))
    return result

def box_probe():
    library()
    w=2.1
    n=15
    d=[5**abs(i-7) for i in range(n)]
    for shape in ['flat','radial','sqrt']:
        prev=None
        for e in range(10,33,4):
            size=2.**e
            radii=dict(radial=lambda x:size*x/d[0],sqrt=lambda x:size*(x/d[0])**.5,flat=lambda x:size)
            params=secants(w,d,.01,0,[(-radii[shape](x),radii[shape](x)) for x in d])
            t0=perf_counter()
            orders,bad=propose(params,3,labels(n) if prev is None else prev)
            print('probe',shape,e,len(bad),*bad[:3],round(perf_counter()-t0,2),flush=True)
            prev=bad
            if not bad:break
if __name__=='__main__':box_probe()
