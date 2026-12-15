"""Rational two-hold implementation of the certified fifteen-device policy."""
from csv import DictReader
from fractions import Fraction as Q
from functools import lru_cache
from pathlib import Path
import json

from online import project,compile_plan,decide

class Device:
    def __init__(self,folder='results'):
        folder=Path(folder)
        cfg=json.loads((folder/'design.json').read_text())
        self.boxes=cfg['boxes']
        self.w=w=Q(cfg['w'])
        self.d=tuple(map(Q,cfg['d']))
        self.n=len(self.d)
        self.scale=Q(cfg['scale'])
        self.extra=Q(cfg['extra'])
        self.q=q=1/(1+w*w)
        self.r=r=(w-1)/(w*w+w-1)
        self.B=B=1/(w-1)
        self.Z=Z=(w-1)**2/(w*w+2*w-1)
        self.S=2*(1+Z)
        self.G=self.S-4*self.scale*self.extra
        self.X=2*(2*w-1)*(w*w-2)/(w*w*(w*w+2*w-1))
        self.Y=self.X-self.S/2
        self.probe=tuple(2*(Z-self.scale*x)/(1-q) for x in self.d)
        self.silent=tuple(2*Z/(1-q) for x in self.d)
        with (folder/'schedules.csv').open() as f:
            self.table={row['label']:(tuple(map(int,row['order'])),row['box']) for row in DictReader(f)}
        self.plan=lru_cache(maxsize=128)(self._plan)
        self.line=lru_cache(None)(self._line)

    def _line(self,flag,i,name):
        # H is worst at p=q. For L take the maximizer 1/p clamped to [1,1/q].
        u=self.probe[i];lo,hi=self.boxes[name][i]
        def bound(x):
            t=self.Y+4*self.scale*x
            if flag=='H':
                b=2+2*self.q*u
                h=self.q*t+(1-self.q)*b
                assert t-2+2*u*(1-2*self.q)<0 and h>=max(t,self.Y+(t-self.Y)/self.q)
            else:
                v=min(1/self.q,max(Q(1),(t+2+2*self.q*u)/(4*self.q*u)))
                h=v*t+(1-v)*(-2+2*self.q*u*v)
                assert h>=max(t,self.Y)
            return (h-self.Y-self.G)/(4*self.scale)
        l=bound(lo);s=(bound(hi)-l)/(hi-lo)
        assert s>0
        return (s,l-s*lo)

    def _plan(self,label):
        flip=label>label[::-1]
        order,name=self.table[label[::-1] if flip else label]
        if flip:order=order[::-1]
        box=[tuple(map(Q,t)) for t in self.boxes[name]]
        if flip:box.reverse()
        lines=[self.line(flag,self.n-1-i if flip else i,name) for i,flag in enumerate(label)]
        rows=project(lines,order,box)
        return compile_plan(rows),box,lines

    def observe(self,pilots,params):
        gains,offsets=params
        alpha=[u*k-y for u,k,y in zip(pilots,gains,offsets)]
        return alpha,''.join('H' if 2*a>=self.Y else 'L' for a in alpha)

    def evaluate(self,params,mode='closed',bits=None,trace=False):
        gains,offsets=params
        assert len(gains)==len(offsets)==self.n
        assert all(self.q<=x<=1 for x in gains) and all(-1<=x<=1 for x in offsets)
        assert mode in ('closed','silent','pilots','all_low','all_high')
        n=self.n
        U=self.silent if mode=='silent' else self.probe
        if bits is not None:
            U=[Q(round(x*2**bits),2**bits) for x in U]
        a,label=self.observe(U,params)
        y=[None]*n;second=[None]*n;reply=[None]*n;x=[Q(0)]*n
        if mode in ('silent','pilots'):
            batches=[[(i,) for i in range(n)]]
            sent=0
        else:
            batches,box,lines=self.plan(label)
            sent=0 if mode!='closed' else n-len(batches[-1])
        for batch in batches:
            if mode not in ('silent','pilots'):
                decide(batch,x,reply)
            for i,*_ in batch:
                lo=max(self.q,(a[i]-1)/U[i]);hi=min(Q(1),(a[i]+1)/U[i])
                assert lo<=gains[i]<=hi
                t=self.Y+4*self.scale*x[i]
                delta=(t-2*a[i])/(lo if t>2*a[i] else hi)
                second[i]=U[i]+delta
                y[i]=2*a[i]+gains[i]*delta
                assert abs(second[i])<=200/self.q and y[i]>=t
            # Responses become available only after the entire batch is locked.
            for i,*_ in batch:
                reply[i]=int(y[i]>self.X) if mode=='closed' else int(mode=='all_high')
        def peak(seq):
            return max(abs(b-c) for b,c in zip(seq,seq[1:]))
        first=peak(a);last=peak(y);v=max(first,last)
        cost=sum(g*g+h*h for g,h in zip(U,second))/n
        if bits is None and mode=='closed':
            assert all(lo<=z<=hi for z,(lo,hi) in zip(x,box))
            for i in range(n-1):
                if reply[i]!=reply[i+1]:
                    j,k=(i,i+1) if reply[i] else (i+1,i)
                    assert x[k]>=lines[j][0]*x[j]+lines[j][1]
            assert v<=self.G
        if bits is None and mode=='silent':assert v<=self.S
        summary=dict(mode=mode,bits=bits if bits is not None else -1,label=label,
                batches=len(batches),initial_bits=0 if mode in ('silent','pilots') else n,response_bits=sent,
                first=float(first),last=float(last),peak=float(v),torque_squared=float(cost),
                diff_G=float(v-self.G),diff_S=float(v-self.S),violates_G=int(v>self.G),violates_S=int(v>self.S))
        if trace:
            return summary,dict(first=U,second=second,a=a,y=y,x=x,reply=reply,peak=v,cost=cost)
        return summary
