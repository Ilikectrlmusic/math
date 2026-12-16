"""Optimal sign coverage by permutations in every dimension.

Points carry integer coordinates, all distinct in each column. Bit 0 is the
orientation coordinate. Each missing class is stored as a mask with bit 0 zero.
Only O(n) missing masks need be materialized, even when the n points realize
quadratically many old classes.
"""
from dataclasses import dataclass
from math import isqrt
from collections import defaultdict


def directed(a,b):
    assert len(a)==len(b)
    assert all(x!=y for x,y in zip(a,b))
    return sum(1<<i for i,(x,y) in enumerate(zip(a,b)) if x>y)


def canonical(mask,p):
    return mask ^ ((1<<p)-1) if mask&1 else mask


def signature(a,b):
    return canonical(directed(a,b),len(a))


def size(p):
    return (isqrt(1+(1<<(p+2)))+1)//2


@dataclass
class Packing:
    dim: int
    points: list
    star: tuple
    holes: set

    def check(self):
        p,n,r=self.dim,len(self.points),len(self.holes)
        assert n==size(p)
        assert r==(1<<(p-1))-n*(n-1)//2 and 0<=r<n
        for row in zip(*self.points,self.star):
            assert len(set(row))==n+1
        out=defaultdict(list)
        for i,v in enumerate(self.points):
            out[signature(self.star,v)].append(i)
        assert self.holes<=out.keys()
        if 2*r>=n:
            assert self.holes==out.keys()
            for ids in out.values():
                assert len(ids)<=2
                assert len({directed(self.star,self.points[i]) for i in ids})==1
        return out

    def rows(self):
        rows=[]
        for col in zip(*self.points,self.star):
            rank={x:i for i,x in enumerate(sorted(col))}
            rows.append([rank[x] for x in col])
        return rows


def split_old(v,mask):
    return tuple(2*x+((mask>>k)&1) for k,x in enumerate(v))


def copies(old,local):
    n=len(old)
    out=[]
    for i,(v,mask) in enumerate(zip(old,local,strict=True)):
        p=len(v)
        for code in (mask,~mask):
            a,b=(1 if (code>>j)&1 else -1 for j in (p,p+1))
            out.append(split_old(v,code)+(2*a*(n-i),2*b*(i+1)))
    return out


def suffixes(old,p):
    return {w+(k<<p) for w in old for k in range(4)}


def parity(mask,p):
    return ((mask>>p)^(mask>>(p+1)))&1


def complete(stage):
    """Accumulate a new packing, checking the spare-point invariant at each step."""
    p,old,star,holes=stage.dim,stage.points,stage.star,stage.holes
    groups=stage.check()
    n,r=len(old),len(holes)
    next_n=size(p+2)
    assert 0<r<n
    if next_n==2*n-1:
        # Retain one split point and reserve the other copy as the new spare.
        a,*rest=old
        o=n-4*r
        special=min(holes) # the two lone copies realize this old class
        core=split_old(a,special)+(-2*n,0)
        spare=split_old(a,~special)+(2*n,2*o+1)
        available=suffixes(holes|{signature(a,v) for v in rest},p)
        dummy=copies(rest,[0]*(n-1))
        shared={signature(core,v) for v in dummy}
        reserved={signature(spare,v) for v in dummy+[core]}
        assert len(shared)==2*(n-1) and not shared&reserved
        local=sorted(available-shared-reserved)
        assert len(local)==n-1
        points=copies(rest,local)+[core]
        missing=reserved
    elif next_n==2*n and 2*r<n:
        # Weak case. Each missing class receives at least two extensions at the spare.
        spare=split_old(star,0)+(0,2*n+1)
        available=suffixes(holes,p)
        covered={signature(spare,v) for v in copies(old,[0]*n)} & available
        assert len(covered)>=2*r
        required=sorted(available-covered)
        assert len(required)<=n<=len(available)
        local=required+sorted(covered)[:n-len(required)]
        points=copies(old,local)
        missing=available-set(local)
    else:
        # Strong old case. "open" means that the special point is outside
        # the second pair but inside the first. For "central", both straddle it.
        assert 2*r>=n and next_n in (2*n,2*n+1)
        open_groups=[ids[0] for ids in groups.values() if len(ids)==1]
        doubles=[ids for ids in groups.values() if len(ids)==2]
        central=[]
        if next_n==2*n:
            doubles2,one=divmod(3*n-4*r,2)
            for _ in range(doubles2):
                open_groups.extend(doubles.pop())
            if one:
                i,j=doubles.pop()
                open_groups.append(i)
                central.append((j,0))
        for i,j in doubles:
            central.extend([(i,0),(j,1)])
        o=len(open_groups)
        order=open_groups+[i for i,_ in central]
        assert sorted(order)==list(range(n))
        base=[old[i] for i in order]
        test=[0]*o+[v<<p for _,v in central]
        anchor=split_old(star,0)+(0,2*o+1)
        dummy=copies(base,test)
        used={signature(anchor,v) for v in dummy}
        available=suffixes(holes,p)
        assert used<=available
        pool=[[],[]]
        for mask in sorted(available-used):
            pool[parity(mask,p)].append(mask)
        forced=[pool[v].pop() for _,v in central]
        local=sorted(pool[0]+pool[1])[:o]+forced
        assert len(set(local))==len(local)==n
        points=copies(base,local)
        assert used=={signature(anchor,v) for v in points}
        if next_n==2*n:
            assert available-used==set(local)
            spare=anchor
            missing=used
        else:
            assert len(used)==2*n
            points.append(anchor)
            spare=split_old(star,~0)+(1,-2*o-1)
            missing=available-used-set(local)
    ans=Packing(p+2,points,spare,missing)
    ans.check()
    return ans


def stages(p):
    if p<2:
        raise ValueError('Packing recursion starts at 2 or 3')
    state=(Packing(2,[(0,1),(1,0)],(2,2),{0}) if p%2==0 else
           Packing(3,[(0,0,1),(1,2,0),(2,1,2)],(3,-1,-1),{6}))
    state.check()
    yield state
    while state.dim<p:
        state=complete(state)
        yield state


def optimal(p):
    if p==1:
        return [[0,1]]
    for t in stages(p):
        pass
    return t.rows()


if __name__=='__main__':
    import sys
    for stage in stages(int(sys.argv[1])):
        p=stage.dim
        print(p,len(stage.points),len(stage.holes),size(p+2)-2*size(p),flush=True)
