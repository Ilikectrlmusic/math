"""Online actions. No hidden parameters are available to these functions."""
from dataclasses import dataclass, replace
from pathlib import Path
from fractions import Fraction as F
import json
from math import inf
from .exact import Constants
from baselines.local import local_change


def clip(x,lo,hi):
    return min(hi,max(lo,x))


def support(q,u,alpha):
    if u==0:
        return q,1.
    low=clip((alpha-1)/u,q,1.)
    high=clip((alpha+1)/u,q,1.)
    return low,max(high,low)


def envelope(q,u,target):
    if u<=0:
        return max(q*target+2*(1-q),target/q-2*(1-1/q))
    p=clip(.5+(target-2)/(4*u),q,1.)
    v=clip(.5+(target+2)/(4*q*u),1.,1/q)
    return max(p*target+(1-p)*(2+2*u*p),v*target+(1-v)*(-2+2*q*u*v))


def project_motion(a,low,high,left,right):
    # Constraints on D that enforce left <= 2a+kD <= right for the entire interval.
    return max((left-2*a)/low,(left-2*a)/high),min((right-2*a)/low,(right-2*a)/high)


def secondary(rule,base,alpha,lo,hi,left,right,s,cut,X,margin=.25):
    """Closed-form secondary choices. 'energy' keeps all outgoing bits unchanged.
    'center' balances velocity; 'constrained' additionally respects the local cost cap.
    """
    if rule=='raw':
        return base
    b=2*alpha
    if rule=='energy' and cut is not None:
        y0,y1=sorted((b+lo*base,b+hi*base))
        if y1<=cut:
            right=min(right,(cut+y1)/2)
        elif y0>cut:
            left=max(left,(cut+y0)/2)
        else:
            return base
    a,c=project_motion(alpha,lo,hi,left,right)
    m,n=sorted((-(3+s)*alpha/(2*lo),-(3+s)*alpha/(2*hi)))
    if rule in ['energy','constrained']:
        a=max(a,min(base,2*n-base))
        c=min(c,max(base,2*m-base))
    if rule=='energy':
        opt=clip(base,m,n)
        def loss(d):
            return 2*(d-base)*(d+base-2*(m if d>base else n))
    else:
        opt=2*(X-b)/(lo+hi)
        def loss(d):
            return max(abs(b+lo*d-X),abs(b+hi*d-X))
    choices=[base]
    for l,r in [(a,min(c,-margin)),(max(a,margin),c)]:
        if l<=r:
            choices.append(clip(opt,l,r))
    return min(choices,key=loss)


@dataclass(frozen=True)
class Policy:
    name: str
    L: int
    q: float
    depth: int
    u: tuple
    lo: tuple
    hi: tuple
    G: float
    S: float
    X: float
    step: float
    mode: str
    rule: str='raw'
    flat: bool=False
    drop: bool=False

    def cut(self,j):
        return (self.lo[j+1]+self.hi[j+1])/2 if self.mode=='bit' and j<self.depth else None

    def act(self,j,a,received=None,leaf=False,pad=True,s=None):
        # alpha must be a clipped first-period measurement.
        ul,uh=support(self.q,self.u[j],a)
        if self.mode=='local':
            target=None
            delta=local_change(a,self.q)
        else:
            target=self.lo[j]
            if j>0 and self.mode=='real':
                target=max(target,received-self.G)
            elif j>0 and self.mode=='bit' and received:
                target=self.hi[j-1]-self.G
            delta=(target-2*a)/(uh if target<=2*a else ul)
        if pad and abs(delta)<.25:
            delta=.25
        base=delta
        if self.rule!='raw':
            stop=self.hi[j] if self.mode=='silent' else envelope(self.q,self.u[j],target)
            outgoing=None if leaf else self.cut(j)
            delta=secondary(self.rule,base,a,ul,uh,target,stop,
                            j*self.step if s is None else s,outgoing,self.X,margin=.25 if pad else 0.)
            if (pad and abs(delta)<.25-1e-12) or min(2*a+ul*delta,2*a+uh*delta)<target-1e-9 or \
                    max(2*a+ul*delta,2*a+uh*delta)>stop+1e-9:
                raise ArithmeticError((target,stop,ul,uh,delta,self.name))
        return delta,base

    def encode(self,j,y):
        if self.mode=='bit':
            return int(y>self.cut(j))
        if self.mode=='real':
            return y
        return None


class Library:
    def __init__(self,path='data'):
        self.designs={}
        self.timing={}
        for r in map(json.loads,(Path(path)/'certificates.jsonl').read_text().splitlines()):
            self.designs[(r['L'],r['depth'],r['common'],r['bit'])]=r
        for r in map(json.loads,(Path(path)/'timing.jsonl').read_text().splitlines()):
            self.timing[(r['name'],r['mode'])]=r

    def schedule(self,L,d,mode='clean'):
        recs=[self.timing[(self.designs[L,d,c,True]['name'],mode)] for c in [False,True]]
        return [min(float(F(r[key])) for r in recs) for key in ['step','nu','rho']]

    def policy(self,L,d,name,step=None):
        c=Constants.make(L)
        q,S,X=float(c.q),float(c.S),float((c.ym+c.yp)/2)
        rule=name.split('_')[-1]
        if rule not in ['energy','center','constrained']:
            rule='raw'
        if name=='local' or name.startswith('silent'):
            u=0. if name=='local' else float(2*c.Z/(1-c.q))
            return Policy(name,L,q,d,(u,)*(d+1),(float(c.ym),)*(d+1),(float(c.yp),)*(d+1),
                          S,S,X,0.,'local' if name=='local' else 'silent',rule)
        common=name.startswith('common')
        bit=not name.endswith('_real')
        r=self.designs[L,d,common,bit]
        pilots=tuple(float(2*F(z)/(1-c.q)) for z in r['z'])
        if name=='flat':
            pilots=(pilots[0],)*(d+1)
        if step is None:
            step=self.schedule(L,d)[0]
        lo,hi=[tuple(float(F(z)) for z in r[key]) for key in ['lo','hi']]
        return Policy(name,L,q,d,pilots,lo,hi,float(c.S-F(r['lower'])),S,X,step,
                      'bit' if bit else 'real',rule,name=='flat',name=='drop')

