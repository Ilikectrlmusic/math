"""Audit the actual physical envelopes and all lateral schedules.
Uses only Python's standard library. No import from the search or feedback modules.
"""
from csv import DictReader
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
from pathlib import Path
import json

def maximum(a,b,c,l,r):
    """Exact maximum of a*x**2+b*x+c on a closed interval, a<0."""
    assert a<0 and l<=r
    z=max(l,min(r,-b/(2*a)))
    return a*z*z+b*z+c

def certify(data,schedules,grid_bits=None,requested=None):
    w=Q(data['w']);d=list(map(Q,data['d']));scale=Q(data['scale']);g=Q(data['extra'])
    n=len(d)
    assert n==15 and d==d[::-1] and w>2 and scale>0 and g>0
    L=w*w+1;q=1/L
    H=Q(1,2)-(1-1/w)**2/4 # 1/2 - (1-1/w)^2/4
    S=1/H;Z=S/2-1
    X=2*(2*w-1)*(w*w-2)/(w*w*(w*w+2*w-1))
    Y=X-S/2;G=S-4*scale*g
    z=[Z-scale*x for x in d]
    pilot=[2*t/(1-q) for t in z]
    if grid_bits is not None:
        pilot=[Q(round(u*2**grid_bits),2**grid_bits) for u in pilot]
        G=S-requested
    assert 0<min(pilot)<=max(pilot)<1 and 2<G<S
    first=max(2+max(a-q*b,b-q*a) for a,b in zip(pilot,pilot[1:]))
    assert first<=G,("first",first-G)
    # Start directly with physical b=2*alpha and s=k_lower/k_upper.
    # Upper wing b>=Y, b<=2+2*u*s. Lower wing b<=Y, b>=-2+2*q*u/s.
    @lru_cache(None)
    def endpoints(i,letter,x):
        u=pilot[i];t=Y+4*scale*x
        if letter=='H':
            # s*t+(1-s)(2+2*u*s), and b+(t-b)/s <= Y+(t-Y)/s.
            h=max(maximum(-2*u,t-2+2*u,Q(2),q,Q(1)),Y+(t-Y)/q,t)
        else:
            # First branch at most max(t,Y); use v=1/s in second.
            h=max(Y,t,maximum(-2*q*u,t+2+2*q*u,Q(-2),Q(1),L))
        assert X-G<=t<X<h<=X+G
        assert max(abs(t),abs(h))<4
        return (h-Y-G)/(4*scale)
    @lru_cache(None)
    def lines(name,letter,i):
        l,h=map(Q,data['boxes'][name][i])
        assert l<h
        a=endpoints(i,letter,l);b=endpoints(i,letter,h)
        slope=(b-a)/(h-l)
        assert slope>0
        return slope,a-slope*l,l,h

    def check(label,order,box):
        # Rebuild the directed constraints from scratch. During reverse elimination
        # directions from a strictly earlier action carry its realized endpoint.
        F=[lines(box,c,i) for i,c in enumerate(label)]
        left=[v[2] for v in F];right=[v[3] for v in F]
        out=[{} for _ in range(n)]
        for i in range(n-1):
            out[i][i+1]=F[i][:2]
            out[i+1][i]=F[i+1][:2]
        width=None
        for x in sorted(range(n),key=lambda j:(order[j],-j)):
            if left[x]>right[x]:raise AssertionError((label,order,box,x,left[x],right[x]))
            gap=right[x]-left[x]
            width=gap if width is None else min(width,gap)
            for j,(a,b) in out[x].items():
                left[j]=max(left[j],a*left[x]+b)
            for i in out[x]:
                a,b=out[i].pop(x)
                right[i]=min(right[i],(right[x]-b)/a)
                for j,(c,e) in out[x].items():
                    if i==j and order[i]!=order[x]:
                        # Earlier node cannot be both low and high in one branch.
                        continue
                    m=c*a;t=c*b+e
                    if i!=j:
                        assert j not in out[i]
                        out[i][j]=(m,t)
                    elif m>1:
                        right[i]=min(right[i],t/(1-m))
                    elif m<1:
                        left[i]=max(left[i],t/(1-m))
                    else:assert t<=0
            out[x].clear()
        return width
    pending={''.join(s) for s in product('HL',repeat=n) if s<=s[::-1]}
    covered=0;worst=None;boxes=set()
    for item in schedules:
        s,o,b=item['label'],item['order'],item['box']
        pending.remove(s);boxes.add(b)
        assert len(o)==n and set(o)<=set('123')
        slack=check(s,o,b)
        if worst is None or slack<worst[0]:worst=(slack,s,b)
        covered+=1+(s!=s[::-1])
    assert not pending and covered==2**n
    gain=1/G-H
    return dict(labels=covered,boxes=len(boxes),mass_ratio=str(L),G=str(G),S=str(S),
                first=str(first),first_slack=str(G-first),peak_saving=str(S-G),
                dwell_gain=str(gain),relative=float(gain/H),min_box_slack=float(worst[0]),
                witness_label=worst[1],witness_box=worst[2])
if __name__=='__main__':
    assert __debug__,'Do not run this verifier with -O.'
    data=json.loads(Path("results/design.json").read_text())
    with open("results/schedules.csv") as f:out=certify(data,DictReader(f))
    print(json.dumps(out,indent=2))
