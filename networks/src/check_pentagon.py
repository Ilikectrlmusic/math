"""Check actual inputs, all output combinations, independence, and rational controller boxes."""
from fractions import Fraction as F
from itertools import combinations,permutations,product
from pathlib import Path
from collections import Counter
import json


def channel():
    return tuple(tuple(sorted((j,5*(j//5)+(j+1)%5))) if j<10 else (j,) for j in range(12))


def independent(N):
    histogram=Counter()
    for mask in range(1<<len(N)):
        chosen=[i for i in range(len(N)) if mask>>i&1]
        if all(set(N[i]).isdisjoint(N[j]) for i,j in combinations(chosen,2)):
            histogram[len(chosen)]+=1
    return [histogram[i] for i in range(max(histogram)+1)]


def signs(R,N):
    codes={}
    for i,j in permutations(range(len(N)),2):
        cases={tuple(int(r[a]>r[b])-int(r[a]<r[b]) for r in R) for a,b in product(N[i],N[j])}
        if len(cases)==1:
            sig=cases.pop()
            if 0 not in sig:
                codes.setdefault(sig,[]).append((i,j))
    assert set(codes)==set(product((-1,1),repeat=5))
    chosen={t:v[0] for t,v in codes.items() if t[0]>0}
    for t,(i,j) in list(chosen.items()):
        opposite=tuple(-b for b in t)
        assert (j,i) in codes[opposite]
        chosen[opposite]=(j,i)
    return chosen


def levels(h,q):
    # f(x)=min(x,qx), g(x)=max(x,qx). The minimum step for both orientations.
    a=F(0) if h%2 else 1/q
    positive=[]
    if not h%2:
        positive.append(a)
    while len(positive)<h//2:
        a=(a+1+q)/(q*q)
        positive.append(a)
    result=[-v for v in reversed(positive)]+[F(0)]*(h%2)+positive
    for y,x in zip(result,result[1:]):
        u,v=min(x,q*x),max(y,q*y)
        assert min(u-q*v,q*u-v)==1+q and u-v>=2
    return result


def controller(L,R,N,codes):
    q=F(1,L)
    lam=(1-q)/(1+q)
    S=8*(1-q)/(3-q)
    omega=(3-q)/(1+q)
    xs=levels(7,q)
    delta=(1+lam)/(4*xs[-1])
    gain=delta/omega
    G=S-gain
    s=(1-q)*(4-G)/(1+q)
    assert 0<(G-2)/2<=q/(1+2*q) and 2*s-G==delta
    assert max(max(row) for row in R)<=6
    def box(t):
        d=xs[t]*delta/(1+lam)
        radius=s-lam*abs(d)-delta
        assert radius==G-s-lam*abs(d)
        return d-radius,d+radius
    def interval(row,group):
        a,b=zip(*(box(row[t]) for t in group))
        assert max(a)<-F(1,2)<F(1,2)<min(b)
        return max(a),min(b)
    slack=S
    middle=F(0)
    for pattern,(i,j) in codes.items():
        for sign,row in zip(pattern,R,strict=True):
            e=interval(row,N[i])[1 if sign==1 else 0]
            f=interval(row,N[j])[0 if sign==1 else 1]
            for P in (q,F(1)):
                diff=sign*(e-P*f)-(1+P)*s
                assert diff>=0
                slack=min(slack,diff)
            middle=max(middle,abs(e+f)/2)
    assert middle<F(1,2)
    return (L,str(S),str(gain),float(gain),str(slack),str(middle))


if __name__=='__main__':
    assert __debug__
    N=channel()
    hist=independent(N)
    assert len(hist)==7
    print('independent subsets by cardinality',hist)
    for fname in ['pentagon','pentagon7']:
        R=json.loads(Path('results',fname+'.json').read_text())
        assert len(R)==5 and all(len(row)==12 for row in R)
        codes=signs(R,N)
        print(fname,'orientations',len(codes),'pairs',len(set(codes.values()))//2)
    for sig,(i,j) in sorted(codes.items()):
        if sig[0]>0:
            print(''.join('+' if u>0 else '-' for u in sig),i,j)
    print('L,S,exact_ideal_improvement,decimal,smallest_endpoint_slack,midpoint_bound')
    for L in (4,5):
        print(*controller(L,R,N,codes),sep=',')
