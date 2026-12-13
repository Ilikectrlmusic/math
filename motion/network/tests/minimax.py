"""Limit minimax constants for the five possible roots, using rational enclosures.
Compare tests/cumulative.py for a different, finite schedule with a fixed left inverse.
"""
from cumulative import F,I,mag,product,ceilq,c,Y,r,left,floats,Path,json
from functools import lru_cache
from collections import defaultdict
def enc(z):
    if isinstance(z,I):return I(-ceilq(-z.l,10**17),ceilq(z.r,10**17))
    return I(z)
def divide(x,y):
    if y.r<0:return (-x)/(-y)
    assert y.l>0
    return x/y
def ab(z):
    return I(min(abs(z.l),abs(z.r)) if z.r<0 or z.l>0 else 0,mag(z))
def best(y,z):
    # Minimum absolute-deviation loss in one dimension. Cover every breakpoint.
    choices=[]
    for j in range(6):
        ratio=enc(divide(y[j],z[j]))
        choices.append(enc(sum(ab(a-ratio*b) for a,b in zip(y,z))))
    return I(min(t.l for t in choices),min(t.r for t in choices))
def mul(p,q):
    return [[enc(sum(x*y for x,y in zip(row,col))) for col in zip(*q)] for row in p]
def mat(t):
    a,b,d=t[:3];z=d*enc(Y)
    return [[a+b+2*z,b+z],[b+z,I(b)]]
def inv(A):
    (a,b),(d,e)=A
    det=a*e-b*d
    return [[enc(e/det),enc(-b/det)],[enc(-d/det),enc(a/det)]]
s=I('1.73205080756887729','1.73205080756887730')
assert s.l**2<3<s.r**2
phi=[[enc(F(a,3)/F('.12')) for a in (-1,1,-F(1,3))],
     [enc(I(a)/(3*s*F('.12'))) for a in (-1,-1,1)]]
bits=list(product([0,1],repeat=3))
def vertex(t,S):
    return mat([v*(1+r*(2*x-1)) for v,x in zip(t,S)])
def root_table(t):
    return [mul(vertex(t,S),mul(inv(mat(t)),phi)) for S in bits]
def yz(K,M):
    u=[];v=[]
    for p in range(3):
        for j in range(2):
            u.append(enc((K[0][p]-K[1][p])*(M[0][j]-M[1][j])))
            v.append(enc(K[0][p]*M[1][j]-K[1][p]*M[0][j]))
    return u,v
def pair(i,j):return tuple(a+b for a,b in zip(bits[i],bits[j]))
def avg(lst):return [enc(sum(v)/len(v)) for v in zip(*lst)]
def self_bound(table,mats):
    # When the root is also the target, M J M = det(M) J fixes the quotient direction.
    # Minimize separately after averaging each quadratic Bernstein coefficient.
    coef=defaultdict(list)
    for i,j in product(range(8),repeat=2):coef[pair(i,j)].append(yz(table[i],mats[j])[0])
    z=yz(table[0],mats[0])[1]
    vals={k:best(avg(row),z) for k,row in coef.items()}
    assert len(vals)==27
    return max(b.r for b in vals.values()),27
def different_bound(U,V):
    # Multiaffine interpolation of a near-optimal skew correction from the 64 vertices.
    # Quantizing lambda to 12 decimals only selects a feasible dual test functional.
    weights={}
    for key,y in U.items():
        z=V[key]
        vals=[divide(a,b) for a,b in zip(y,z)]
        lam=[ceilq((z.l+z.r)/2,10**12) for z in vals]
        weights[key]=min(lam,key=lambda l:sum(mag(a-l*b) for a,b in zip(y,z)))
    coef=defaultdict(list)
    for (i,j),a in weights.items():
        for (p,q),b in U.items():
            coef[pair(i,p)+pair(j,q)].append([x-a*y for x,y in zip(b,V[p,q])])
    assert len(coef)==729
    return max(sum(mag(x) for x in avg(z)) for z in coef.values()),729
def show(t,n=10):return [float(-ceilq(-t.l,10**n)),float(ceilq(t.r,10**n))]
def root(idx):
    ref=c['theta'][idx]
    table=root_table(ref)
    mats=[vertex(c['theta'][1],z) for z in bits]
    U={};V={};border={}
    for i,j in product(range(8),repeat=2):
        U[i,j],V[i,j]=yz(table[i],mats[j])
        if idx!=1 or i==j:border[i,j]=best(U[i,j],V[i,j])
    key=max(border,key=lambda k:border[k].l)
    lower=border[key].l
    upper,n=self_bound(table,mats) if idx==1 else different_bound(U,V)
    # A fixed 0.66 correction suffices for the first parameter of all other arms.
    other=0
    for j,t in enumerate(c['theta']):
        if j==1:continue
        for K,S in product(table,bits):
            y,z=yz(K,vertex(t,S))
            other=max(other,sum(mag(x-F('.66')*w) for x,w in zip(y,z)))
    assert other<lower and 0<=upper-lower<F('1e-9')
    gls=0;fixed=0
    for tag in border:
        y,z=U[tag],V[tag]
        g=sum(x*t for x,t in zip(y,z))/sum(x*x for x in z)
        gls=max(gls,sum(ab(x-g*t) for x,t in zip(y,z)).l)
        fixed=max(fixed,sum(ab(x-F('.66')*t) for x,t in zip(y,z)).l)
    assert gls>F('17.23') and fixed>17
    return dict(root=idx+1,limit=show(I(lower,upper)),root_vertex=bits[key[0]],
                gls_lower=float(-ceilq(-gls)),adjusted_lower=float(-ceilq(-fixed)),
                target_vertex=bits[key[1]],other_a_upper=float(ceilq(other)),bernstein_coeff=n)
if __name__=='__main__':
    others=[float(ceilq(t/F('.12'))) for t in left(F(0))[1][1:]]
    assert max(others)<16
    report={'other_parameters_upper':others,'roots':[]}
    for j in range(5):
        it=root(j)
        assert it['limit'][0]>16
        report['roots'].append(it)
        print(it,flush=True)
    Path('results/minimax.json').write_text(json.dumps(report,indent=2)+'\n')
