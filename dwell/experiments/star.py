"""Exact independent star game. Fixed full-interval observation labels; adaptive order allowed.

State (a,b) is the permissible interval for the centre after earlier leaves have
been fixed. A region is a<=cap, b>=max_i(s_i*a+t_i) on the box [-10,10]^2.
"""
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
from itertools import product
import argparse, csv, json

BOX=F(10)
ZERO,ONE=F(0),F(1)
ID=(ONE,ZERO)


def fixed(x):
    return ZERO,F(x)


def compose(line,inside):
    m,c=line
    p,h=inside
    return m*p,m*h+c


def act(f,x):
    return f[0]*x+f[1]


def clean_lines(lines,left,right):
    """Keep only lines which can attain the upper envelope on an open interval."""
    pool=set(lines)
    if left==right:
        return (max(pool,key=lambda f:(act(f,left),f)),)
    out=[]
    for s,t in pool:
        l,r=left,right
        for p,v in pool:
            if p==s:
                if v>t:
                    l=r
                    break
            elif s>p:
                l=max(l,(v-t)/(s-p))
            else:
                r=min(r,(v-t)/(s-p))
            if l>=r:
                break
        if l<r:
            out.append((s,t))
    return tuple(sorted(out))


def region(pairs,prior=()):
    cap=BOX
    lines=[ID,fixed(-BOX)]
    for r in prior:
        if r is None:
            return None
        cap=min(cap,r[0])
        lines.extend(r[1])
    for (s,t),(p,v) in pairs:
        assert s>=0 and p>=0
        if p>0:
            lines.append((s/p,(t-v)/p))
        elif s:
            cap=min(cap,(v-t)/s)
        elif t>v:
            return None
    for s,t in lines:
        if not s:
            if t>BOX:
                return None
        else:
            cap=min(cap,(BOX-t)/s)
    if cap < -BOX:
        return None
    return (cap,clean_lines(lines,-BOX,cap))


def contains(big,small):
    if big[0] < small[0]:
        return False
    pts=[-BOX,small[0]]
    for (s,t),(p,v) in zip(small[1],small[1][1:]):
        a=(v-t)/(s-p)
        if -BOX<a<small[0]:
            pts.append(a)
    return all(max(act(f,x) for f in big[1])<=max(act(f,x) for f in small[1]) for x in pts)


def merge(regions):
    out=[]
    for r in regions:
        if r is None or any(contains(x,r) for x in out):
            continue
        out=[x for x in out if not contains(r,x)]
        out.append(r)
    return tuple(sorted(out))


def section(r):
    """Lift a successor region through a'=max(a,y-1), b'=min(b,y+1)."""
    cap,lines=r
    lows=[fixed(-5)]
    highs=[fixed(5),fixed(cap+1)]
    for s,t in lines:
        lows.append((s,t-1))
        if s:
            highs.append((1/s,1-t/s))
        if s<1:
            lows.append(fixed((t-s-1)/(1-s)))
        elif s>1:
            highs.append(fixed((s+1-t)/(s-1)))
        elif t>2:
            return None
    lows=clean_lines(lows,-BOX,cap)
    # Lower envelope of upper limits, evaluated for b in [-10,10].
    highs=tuple((-m,-c) for m,c in clean_lines([(-m,-c) for m,c in highs],-BOX,BOX))
    base=region(product(lows,highs),(r,))
    if base is None:
        return None
    return (base,lows,highs)


def slopes(b,q):
    return [(q,(1-q)*b),(1/q,(1-1/q)*b)]


def fit(h,left,right):
    return [(compose(branch,x),v) for branch,x,v in product(h,left,right)]


def chain_regions(sec,h,adaptive):
    """For any start/end, test every simple chain of intersecting vertical sections."""
    out=[]
    n=len(sec)
    visits=0
    def walk(i,k,used,base):
        nonlocal visits
        visits+=1
        winning=region(fit(h,sec[i][1],sec[k][2]),(base,))
        if winning is not None:
            out.append(winning)
        if adaptive:
            for j in range(n):
                if (used>>j)&1:
                    continue
                pairs=list(product(sec[k][1],sec[j][2]))+list(product(sec[j][1],sec[k][2]))
                r=region(pairs,(base,sec[j][0]))
                if r is not None:
                    walk(i,j,used|(1<<j),r)
    for i,(base,_,_) in enumerate(sec):
        walk(i,i,1<<i,base)
    return out,visits


def solve(q,G,n,positive,adaptive):
    bc=4/G-1
    K=(1+q)/(1-q)
    stats=dict(states=0,regions=0,chains=0)
    @lru_cache(None)
    def backward(p,m):
        stats['states']+=1
        labels=([bc] if p else [])+([-bc] if m else [])
        P=max([-BOX]+[b-K for b in labels])
        Q=min([BOX]+[b+K for b in labels])
        choices=[region(fit(slopes(bc,q),[ID,fixed(P)],[ID,fixed(Q)]))]
        for label in labels:
            rp,rm=(p-1,m) if label==bc else (p,m-1)
            sections=[s for r in backward(rp,rm) if (s:=section(r)) is not None]
            regs,num=chain_regions(sections,slopes(label,q),adaptive)
            stats['chains']+=num
            choices.extend(regs)
        final=merge(choices)
        stats['regions']+=len(final)
        return final
    regions=backward(positive,n-positive)
    feasible=any(-BOX<=a and all(act(f,-BOX)<=BOX for f in fs) for a,fs in regions)
    return feasible,stats,regions


def target(q,n):
    B=(1+q)*(1+q*q)/(2*(1-q)) if n==2 else (1+q)**2/2
    return max(F(2),4*(1-q)/(1-q+B))


def stringify(x):
    if isinstance(x,(tuple,list)):
        return [stringify(v) for v in x]
    return str(x)


def main(a):
    rows=[]
    raw=[]
    for q,n in product(map(F,['1/5','201/1000','21/100','1/4','3/10']),range(2,5)):
        gt=target(q,n)
        for offset,num in product([-1,0,1],range(n+1)):
            g=gt+F(offset,10**9)
            if g<2:
                continue
            res=[]
            for adaptive in [False,True]:
                ok,stats,root=solve(q,g,n,num,adaptive)
                raw.append(dict(q=str(q),leaves=n,positive=num,G=str(g),offset=offset,adaptive=adaptive,
                                feasible=ok,**stats,root=stringify(root)))
                res.append(int(ok))
            assert res[0]<=res[1]
            if offset>=0:
                assert res[1],(q,n,num,offset)
            if num==1 and offset<0:
                assert not res[1],(q,n,num,offset)
            rows.append([str(q),n,num,str(gt),offset,*res])
        print(f"{q} leaves={n} boundary={gt}",flush=True)
    a.data.mkdir(exist_ok=True,parents=True)
    a.out.mkdir(exist_ok=True,parents=True)
    (a.data/'star.jsonl').write_text(''.join(json.dumps(x,separators=(',',':'))+'\n' for x in raw))
    with (a.out/'star.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow('q leaves positive target offset_in_1e-9 single_component adaptive'.split())
        w.writerows(rows)
    print('games',len(rows),'solutions',len(raw),'adaptive-only wins',sum(a!=b for *_,a,b in rows),
          'infeasible below',sum(i==-1 and not b for *_,i,a,b in rows),
          'tested below',sum(i==-1 for *_,i,a,b in rows))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--data',type=Path,default=Path('data'))
    p.add_argument('--out',type=Path,default=Path('results'))
    main(p.parse_args())

