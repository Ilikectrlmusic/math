"""Exact segment integration of an isolated scalar Euler--Lagrange array.

Only the plant sees gain/load pairs. Each node holds a zero-order command and
receives at most one number from its parent. Piecewise-constant modelling
residuals are integrated, not treated as independent perturbations at endpoints.
"""
from dataclasses import dataclass
import math
import bisect
from .policy import clip

MASK=2**32-1


class Mulberry32:
    def __init__(self,seed):
        self.s=seed&MASK

    def unit(self):
        self.s=(self.s+0x6D2B79F5)&MASK
        t=self.s
        t=((t^(t>>15))*(t|1))&MASK
        t=(t^((t+(((t^(t>>7))*(t|61))&MASK))&MASK))&MASK
        return ((t^(t>>14))&MASK)/4294967296

    def sign(self):
        return -1 if self.unit()<.5 else 1


@dataclass(frozen=True)
class Tree:
    parent: tuple
    depth: tuple
    leaves: tuple

    @classmethod
    def from_parent(cls,par):
        assert par[0]==-1 and all(0<=p<i for i,p in enumerate(par) if i)
        depth=[0]
        for p in par[1:]:
            depth.append(depth[p]+1)
        return cls(tuple(par),tuple(depth),tuple(i not in par for i in range(len(par))))

    @classmethod
    def make(cls,d,kind):
        par=[-1]
        if kind in ['path','comb']:
            ends=[0,0]
            for j in range(1,d+1):
                for side in range(2):
                    par.append(ends[side])
                    ends[side]=len(par)-1
                    if kind=='comb' and j<d:
                        par.append(ends[side])
        elif kind=='binary':
            par.extend((i-1)//2 for i in range(1,2**(d+1)-1))
        elif kind=='star':
            assert d==1
            par.extend([0]*6)
        else:
            raise ValueError(kind)
        t=cls.from_parent(par)
        assert max(t.depth)==d
        return t


def inputs(q,n,mode,seed):
    rng=Mulberry32(seed)
    params=[]
    for i in range(n):
        k=q+(1-q)*rng.unit()
        xi=2*rng.unit()-1
        if mode=='corners':
            k=q if rng.sign()<0 else 1.
            xi=float(rng.sign())
        elif mode!='uniform':
            raise ValueError(mode)
        noise=[rng.sign() for _ in range(4)]
        drift=[rng.sign() for _ in range(4)]
        params.append((k,xi,noise,drift))
    return params


@dataclass(frozen=True)
class Perturb:
    nu: float=0.
    rho: float=0.
    loss: bool=False
    flip: bool=False
    resolution: float=0.
    jitter: float=0.
    fast_only: bool=False
    reset: bool=True
    padding: bool=True
    delay_ratio: float=1.


@dataclass
class Trace:
    times: tuple
    velocities: tuple
    commands: tuple
    energy: float
    khat: float
    xhat: float
    first: float
    fast: float
    sent: object
    received: object
    bit_error: int
    late: int
    changed: int
    clipped: int
    unexcited: int
    ek: float
    ex: float
    hold_error: float

    def velocity(self,t):
        if t>=4:
            return self.velocities[4]
        i=bisect.bisect_right(self.times,t)-1
        t0,t1=self.times[i:i+2]
        x,y=self.velocities[i:i+2]
        return x+(y-x)*(t-t0)/(t1-t0)


def simulate_node(policy,level,leaf,parent,param,e):
    k,xi,sign,drift=param
    q,u=policy.q,policy.u[level]
    wired=policy.mode in ('bit','real')
    step=policy.step
    s=level*step+(e.jitter*step*sign[0] if level>0 and wired else 0.)
    t1,t2,t3=1+s,2+s,3+s
    if not (0<=s<=1):
        raise ValueError("simulation beyond the calibration window")
    omega=step/2
    nu,rho=e.nu,e.rho
    n0,n1,nf,n2=(nu*t for t in sign)
    if s==0:
        n1=n0
    w0,w1,w2,w3=(rho*t for t in drift)
    clipped=0
    def actuator(cmd):
        nonlocal clipped
        if e.resolution>0:
            cmd=e.resolution*round(cmd/e.resolution)
        if abs(cmd)>200*policy.L:
            clipped+=1
        return clip(cmd,-200*policy.L,200*policy.L)

    v0=actuator(u)
    alpha=k*v0-xi+w0
    # Controller assumes its issued pilot; actual torque quantization is unobserved.
    a=clip(alpha+n0,q*u-1,u+1)
    V1=alpha*t1
    read1=V1+n1
    received=None
    late=0
    if level and wired:
        assert parent is not None
        arrival=parent.times[1]+omega+omega*e.delay_ratio
        late=int(arrival>t1+4.e-14)
        if late or e.loss or policy.drop:
            received=0 if policy.mode=='bit' else policy.lo[level-1]
        else:
            received=parent.sent
            if e.flip:
                if policy.mode=='bit':
                    received=1-received
                else:
                    # A range-preserving reflection, only a sensitivity diagnostic.
                    received=policy.lo[level-1]+policy.hi[level-1]-received
    delta,base=policy.act(level,a,received,leaf,pad=e.padding,s=s)
    v1=actuator(u+delta)
    second=k*v1-xi+w1
    fast=None
    sent=None
    bit_error=0
    if wired:
        assert omega>0
        read_fast=V1+omega*second+nf
        quick=(read_fast-read1)/omega
        fast=a+quick
        if not leaf:
            sent=policy.encode(level,fast)
            ideal=2*(k*u-xi)+k*delta
            if policy.mode=='bit':
                bit_error=int(sent!=policy.encode(level,ideal))
    V2=V1+second
    read2=V2+n2
    slope_est=quick if e.fast_only and wired else read2-read1
    if abs(delta)>1e-14:
        khat=clip((slope_est-a)/delta,q,1.)
        unexcited=0
    else:
        khat=(1+q)/2
        unexcited=1
    xhat=clip(khat*u-a,-1.,1.)
    v2=actuator((xhat-(read2 if e.reset else 0.))/khat)
    v3=actuator(xhat/khat)
    V3=V2+k*v2-xi+w2
    hold=k*v3-xi+w3
    V4=V3+(1-s)*hold
    energy=t1*v0*v0+v1*v1+v2*v2+(1-s)*v3*v3
    return Trace((0.,t1,t2,t3,4.),(0.,V1,V2,V3,V4),(v0,v1,v2,v3),energy,
                 khat,xhat,a,fast,sent,received,bit_error,late,int(abs(delta-base)>1e-12),
                 clipped,unexcited,abs(khat-k),abs(xhat-xi),abs(hold))


def pair_metrics(parent,child):
    # The difference is linear on each common segment.
    points=sorted(set(parent.times+child.times))
    ys=[parent.velocity(t)-child.velocity(t) for t in points]
    peak=abs(max(ys,key=abs))
    when=points[max(range(len(points)),key=lambda j:abs(ys[j]))]
    energy=0.
    for i in range(1,len(points)):
        x,y=ys[i-1:i+1]
        energy+=(points[i]-points[i-1])*(x*x+x*y+y*y)/3
    return peak,when,energy


def simulate(policy,tree,params,e=Perturb()):
    traces=[]
    peak=tmax=integral=0.
    worst=-1
    for i,(p,j,leaf) in enumerate(zip(tree.parent,tree.depth,tree.leaves)):
        y=simulate_node(policy,j,leaf,None if p<0 else traces[p],params[i],e)
        if p>=0:
            g,t,I=pair_metrics(traces[p],y)
            integral+=I
            if g>peak:
                peak,tmax,worst=g,t,i
        traces.append(y)
    n=len(traces)
    assert n==len(params)
    summary=dict(n=n,step=policy.step,peak=peak,t_peak=tmax,edge_end=worst,
                 rms=math.sqrt(integral/(4*(n-1))),
                 energy=sum(t.energy for t in traces)/n,
                 effort=max(abs(u) for t in traces for u in t.commands),
                 identification_k=max(t.ek for t in traces),
                 identification_xi=max(t.ex for t in traces),
                 terminal=max(abs(t.velocities[-1]) for t in traces),
                 hold_error=max(t.hold_error for t in traces),
                 bits=(n-1 if policy.mode=='bit' else 0),
                 real_messages=(n-1 if policy.mode=='real' else 0),
                 bit_error=sum(t.bit_error for t in traces),
                 late=sum(t.late for t in traces),changed=sum(t.changed for t in traces),
                 clipped=sum(t.clipped for t in traces),unexcited=sum(t.unexcited for t in traces))
    return summary,traces

