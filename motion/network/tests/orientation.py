"""Rational certificate over all rotations, both orders and all five roots.
Floating point proposes dual witnesses. Only the integer inequalities accept an arc.
"""
from itertools import product
from math import comb
from pathlib import Path
import json
import numpy as np
from minimax import (I,F,s,enc,mat,inv,mul,vertex,bits,different_bound,best,ab,
                     mag,ceilq,c,Y,defaultdict)
from certify import X,Z,C1,C2,g

TRIAL=F('-.283559887609')
U_GOAL=F('14.142266')
L_GOAL=F('14.142265')
RIVAL=F('14.14232')
SCALE=10**13
ROOTS=c['theta']
ALL_SIGNS=np.array(list(product((-1,1),repeat=5)),float)
def nominal(hand):
    # First two rows of the inverse augmented design at theta=0.
    a=I(hand)/(3*s*F('.12'))
    return [[enc(v/F('.12')) for v in [F(1,3),F(0),-F(1,9)]],
            [-a,2*a,-a]]
def maps(r,hand,t):
    x=(1-t*t)/(1+t*t);y=2*t/(1+t*t)
    phi=mul([[x,-y],[y,x]],nominal(hand))
    return [mul(vertex(ROOTS[r],p),mul(inv(mat(ROOTS[r])),phi)) for p in bits]
def directions(K,M):
    a=[];b=[];cc=[];d=[]
    for k in range(3):
        for j in range(2):
            a.append(enc((K[0][k]-K[1][k])*(M[0][j]-M[1][j])))
            b.append(enc(K[1][k]*M[1][j]))
            cc.append(enc((K[0][k]-K[1][k])*M[1][j]/enc(Y)))
            d.append(enc(K[0][k]*M[1][j]-K[1][k]*M[0][j]))
    return [a,b,cc,d]
def upper(t=TRIAL):
    K=maps(3,1,t)
    values=[];corner=[]
    for arm,theta in enumerate(ROOTS):
        M=[vertex(theta,b) for b in bits]
        D={(i,j):directions(k,m) for i,k in enumerate(K) for j,m in enumerate(M)}
        row=[]
        for p,w in enumerate([F('.29'),F('-.58'),F('.70')]):
            if arm==1 and p in (1,2):
                y={k:v[p] for k,v in D.items()}
                z={k:v[3] for k,v in D.items()}
                high,count=different_bound(y,z)
                low=max(best(y[k],z[k]).l for k in y)
                assert count==729
                corner.append(float(-ceilq(-low,10**10)))
            else:
                high=max(sum(mag(q-w*z) for q,z in zip(v[p],v[-1])) for v in D.values())
            assert high<U_GOAL,(arm,p,float(high))
            row.append(float(ceilq(high,10**10)))
        values.append(row)
    # Remaining two parameter coordinates follow from the last cumulative sample.
    # max physical matrix infinity norm and max frozen bias are also verified by certify.py
    from certify import table
    h=[table(tuple(p)) for p in ROOTS]
    K=max(a['norm'] for a in h)
    bias=max(a['bias'] for a in h)
    E=(K/F('.36')+U_GOAL*((2+Y.r)*bias+mag(C2)))/(g*Z.l)
    Ff=(2*K/F('.36')+U_GOAL*((1+2*Y.r)*bias+mag(C1)+mag(C2)))/(g*X.l)
    assert max(E,Ff)<U_GOAL
    return dict(inertia_upper=values,corner_lower=corner,gravity_upper=[float(ceilq(Ff)),float(ceilq(E))])

# Each polynomial has interval coefficients stored as pairs of Python ints.
def plus(x,y):return (x[0]+y[0],x[1]+y[1])
def times(a,x):return (a*x[0],a*x[1]) if a>=0 else (a*x[1],a*x[0])
def cross(x,y):
    vals=[a*b for a in x for b in y]
    return min(vals),max(vals)
def convolution(x,y):
    z=[(0,0)]*(len(x)+len(y)-1)
    for j,a in enumerate(x):
        for k,b in enumerate(y):
            z[j+k]=plus(z[j+k],cross(a,b))
    return z
def linear_combo(pols,w):
    z=[(0,0)]*3
    for p,a in zip(pols,w):z=[plus(x,times(a,y)) for x,y in zip(z,p)]
    return z
def pol(y0,y1):
    def grid(q):return ((q.l*SCALE)//1,-((-q.r*SCALE)//1))
    a=grid(y0)
    return [a,times(2,grid(y1)),times(-1,a)]
def homogeneous(L,R,H):
    # Coefficient of x^(4-k)y^k in (Lx+Ry)^j H^(4-j)(x+y)^(4-j).
    return [[H**(4-j)*sum(comb(j,i)*comb(4-j,k-i)*L**(j-i)*R**i
                  for i in range(j+1) if 0<=k-i<=4-j) for j in range(5)] for k in range(5)]
def accept(Y,D,witness,L,R,H,goal):
    piv,signs,side=witness
    y=linear_combo(Y,signs);d=linear_combo(D,signs)
    P=[times(side,plus(a,times(-1,b))) for a,b in zip(convolution(y,D[piv]),convolution(d,Y[piv]))]
    table=homogeneous(L,R,H)
    assert goal*SCALE==int(goal*SCALE)
    for Q in (D[piv],d):
        term=convolution(Q,[(1,1),(0,0),(1,1)])
        for sg in (-1,1):
            coef=[plus(p,times(sg*int(goal*SCALE),q)) for p,q in zip(P,term)]
            if any(sum(times(a,b)[0] for a,b in zip(line,coef))<=0 for line in table):return False
    return True

def witnesses(r,hand):
    k0,k1=maps(r,hand,F(0)),maps(r,hand,F(1))
    candidates=[];coeff=[]
    # All lower tests restrict to the three inertia coordinates of arm 2.
    for j,p in enumerate(bits):
        M=vertex(ROOTS[1],p)
        for i in range(8):
            if r==1 and i!=j:continue
            d0=directions(k0[i],M);d1=directions(k1[i],M)
            for num in range(3):
                pair=[[pol(x,y) for x,y in zip(d0[a],d1[a])] for a in (num,3)]
                candidates.append((i,j,num))
                coeff.append(pair)
    proposal=np.array(coeff,dtype=float).mean(axis=-1)/SCALE
    return candidates,coeff,proposal

def choose(A,t):
    # Floating heuristics only. Any rounding error can make an arc fail, never pass.
    y,d=(A@np.array([1.,t,t*t])).transpose(1,0,2)
    with np.errstate(divide='ignore',invalid='ignore'):
        ratio=y/d
        loss=np.sum(abs(y[:,None,:]-ratio[:,:,None]*d[:,None,:]),axis=-1)
    idx=np.nanmin(loss,axis=1).argmax()
    a,b=y[idx],d[idx]
    z=(-np.inf,None)
    for j in range(6):
        sgn=np.insert(ALL_SIGNS,j,0.,axis=1)
        m=sgn@b
        v=(sgn@a)*b[j]-m*a[j]
        with np.errstate(divide='ignore',invalid='ignore'):
            score=abs(v)/np.maximum(abs(m),abs(b[j]))
        score=np.nan_to_num(score)
        k=score.argmax()
        if score[k]>z[0]:
            z=(score[k],(j,[int(q) for q in sgn[k]],1 if v[k]>=0 else -1))
    return idx,z[1]
def lower(r,hand):
    goal=L_GOAL if (r==3 and hand==1) else RIVAL
    labels,coeff,A=witnesses(r,hand)
    out=[]
    def visit(l,k):
        h=1<<k
        idx,q=choose(A,(l+.5)/h)
        if accept(*coeff[idx],q,l,l+1,h,goal):
            out.append([l,k,labels[idx],q])
            return
        assert k<47,(r,hand,l/h,labels[idx],q)
        visit(2*l,k+1)
        visit(2*l+1,k+1)
    visit(-1,0);visit(0,0)
    return dict(root=r+1,hand=hand,goal=str(goal),arcs=out)
def verify(item):
    # Verify the complete rational covering without the search decisions.
    r=item['root']-1;hand=item['hand']
    labels,coeff,_=witnesses(r,hand)
    goal=L_GOAL if (r==3 and hand==1) else RIVAL
    assert F(item['goal'])==goal
    t=F(-1)
    for l,k,tag,q in item['arcs']:
        assert t==F(l,1<<k)
        t=F(l+1,1<<k)
        assert len(q[1])==6 and 0<=q[0]<6 and q[1][q[0]]==0 and all(abs(x)<=1 for x in q[1]) and q[2] in (1,-1)
        j=labels.index(tuple(tag))
        assert accept(*coeff[j],q,l,l+1,1<<k,goal)
    assert t==1
def main():
    path=Path('results/arcs.json')
    opts=[]
    for r in range(5):
        for hand in (1,-1):
            rec=lower(r,hand)
            print('root',r+1,'hand',hand,'proved above',rec['goal'],'arcs',len(rec['arcs']),'depth',max(a[1] for a in rec['arcs']),flush=True)
            opts.append(rec)
    path.write_text(json.dumps(opts,separators=(',',':'))+'\n')
    check=json.loads(path.read_text())
    assert {(a['root'],a['hand']) for a in check}==set(product(range(1,6),(-1,1)))
    for a in check:verify(a)
    result=upper()
    result.update(t=str(TRIAL),lower=str(L_GOAL),upper=str(U_GOAL),rivals_above=str(RIVAL))
    print(result)
    Path('results/orientation.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
