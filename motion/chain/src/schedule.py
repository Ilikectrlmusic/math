"""Constructive critical-length schedule. Larger rank = earlier feedback batch."""
from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class Plan:
    ranks: tuple[int, ...]
    case: str
    # +1 = all visible products below one, -1 = all above one, 0 = mixed
    direction: int


def level(i: int) -> int:
    """1 + v_2(i) for i >= 1."""
    return (i & -i).bit_length()


def compress(n, cuts, direction, case, gap=None):
    # Each cut is the index of its left vertex (zero based).
    order = []
    j = 1
    for i in range(n):
        order.append(level(j))
        if i in cuts:
            j += 1
    if gap is not None:
        left, right = gap
        assert order[left] == order[right] and order[left] >= 2
        for i in range(left + 1, right):
            order[i] = 1
    return Plan(tuple(order), case, direction)


def core(word: str) -> Plan:
    n = len(word)
    m = (n + 1)//2
    assert word[m-1:] == 'L' * m and 'LL' not in word[:m]
    assert m>=8
    levels = [level(i) for i in range(1, m)]
    ranks = [1] + levels + levels
    if word[0] == 'L':
        ranks[1] = 2
    return Plan(tuple(ranks), 'end-'+word[0], 0)


def choose(word: str) -> Plan:
    n = len(word)
    m = (n + 1)//2
    assert m>=8 and n == 2*m - 1 and m & (m-1) == 0 and set(word)<=set('HL')
    ll = {i for i in range(n-1) if word[i:i+2]=='LL'}
    black = set(range(n-1))-ll
    if len(ll)<m-1:
        return compress(n,ll,1,'positive')
    if len(black)<m-1:
        return compress(n,black,-1,'negative')
    # If a run of LL is internal, one of its bounding non-LL cuts has even ordinal.
    for e in sorted(black)[1::2]:
        if e-1 in ll:
            return compress(n,black-{e},-1,'internal',(e-1,e+1))
        if e+1 in ll:
            return compress(n,black-{e},-1,'internal',(e,e+2))
    if 0 in ll and n-2 in ll:
        hh=next(e for e in sorted(black) if word[e:e+2]=='HH')
        e=min(black)-1
        if (e+1)%2==0:
            return compress(n,ll-{e},1,'split',(e,hh+1))
        e=max(black)+1
        return compress(n,ll-{e},1,'split',(hh,e+1))
    if 0 in ll:
        ans=core(word[::-1])
        return Plan(ans.ranks[::-1],ans.case,0)
    return core(word)


def visible(ranks: Sequence[int]):
    """All pairs that see one another and are simultaneous. For validation only."""
    for i,r in enumerate(ranks):
        for j in range(i+1,len(ranks)):
            if ranks[j]>=r:
                if r==ranks[j]:
                    yield i,j
                break


def witness_condition(w,k):
    q=1/(1+w*w)
    r=(w-1)/(w*w+w-1)
    B=1/(w-1)
    sig=r/q
    lower=B*(sum(sig**i for i in range(k+1))+9*sig**k/100)
    upper=2*k-4+2/(1-q*q)
    return lower, (1-q**3*r*sig**(2*k))*upper
