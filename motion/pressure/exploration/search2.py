from linear import *
import z3 as z
import sys
for w,n in [(3,7),(4,7),(8,7),(3,8)]:
 L=1+w*w
 s=z.SolverFor("QF_LRA")
 s.set(timeout=40000)
 v=[z.Real("d%d"%i) for i in range(n)]
 for x in v:s.add(x>=1)
 for x,y in zip(v,v[1:]):s.add(L*x>=y+1,L*y>=x+1)
 seq=sorted(profiles(n),key=lambda y:(len(set(y))<2,sum(a!=b for a,b in zip(y,y[1:])),abs(2*y.count('L')-n),y.count('H')))
 e=path(n)
 d=[1]*n
 cache={}
 for _ in range(30):
    for word in seq:
        if word not in cache:cache[word]=[]
        if any(valid(row,d) for row in cache[word]):continue
        for order in sorted(masks(n), key=sum,reverse=True):
            cuts=eliminate(w,word,e,order)
            if valid(cuts,d):
                cache[word].append(cuts)
                break
        else:break
    else:print("WIN",w,n,d,flush=True);break
    fam=families(w,word)
    print(w,n,word,len(fam),d,flush=True)
    s.add(z.Or([z.And([sum(a*b for a,b in zip(row,v))>=1 for row in sorted(r)]) for r,order in fam]))
    res=s.check()
    if res!=z.sat:
        print(res,flush=True);break
    sol=s.model()
    from math import lcm
    t=[sol[x] for x in v]
    denominator=lcm(*[j.denominator_as_long() for j in t])
    d=[j.numerator_as_long()*denominator//j.denominator_as_long() for j in t]
