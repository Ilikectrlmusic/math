"""Stand-alone verification in unshifted coordinates (no optimizer import)."""
import csv
import json
from fractions import Fraction as Q
from math import isqrt
from pathlib import Path
from .check_order import full


def params(L):
    q = Q(1,L)
    if L <= 5:
        z = (1-3*q)/(3-q)
    else:
        w = isqrt(L-1)
        assert w*w == L-1
        z = Q((w-1)**2, w*w+2*w-1)
    return q,z,2+2*z


def envelope(q,z,l):
    # Evaluate at endpoints and, by 3-point interpolation, the stationary point.
    def branch(g, a, b, sign):
        def at(p):
            return p*l+(1-p)*(2*sign+4*p*g*z/(1-q))
        c = at(0)
        u = (at(2)-2*at(1)+c)/2
        v = at(1)-u-c
        y = max(at(a),at(b))
        if u < 0 and a < -v/(2*u) < b:
            y = max(y,at(-v/(2*u)))
        return y
    return max(branch(Q(1),q,Q(1),1),branch(q,Q(1),1/q,-1))


def verify(obj):
    n, L, common = obj['n'], obj['L'], obj['common']
    q,Z,S = params(L)
    z, lo = [list(map(Q,obj[k])) for k in ('z','low')]
    lower, upper = [Q(obj[k]) for k in ('lower','upper')]
    assert 0 < lower <= upper <= 2*Z and upper-lower <= upper/10**7
    G = S-lower
    edges = {tuple(edge) for edge in obj['edges']}
    assert all((i,i+1) in edges for i in range(n-1))
    word = obj['word']
    m = len(word)
    assert word[0] == word[-1] == n-1 and word == word[::-1]
    assert len(lo) == m and len(z) == n
    # Identify the chain using a fresh longest path, computed on the original graph.
    if n <= 12:
        labels, opt = full(n,edges)
        assert opt[-1] == m
        for j in range(n):
            assert word.count(j) == opt[j]
        candidates = set(labels)
        for pos in range(m-1,-1,-1):
            j = word[pos]
            found = {h for h in labels if len(h)==j and labels[h][-1] == pos+1}
            if pos < m-1:
                k = word[pos+1]
                assert (min(j,k),max(j,k)) in edges
                found = {h for h in found if any((j<k and p[:j]==h and p[j]) or
                            (j>k and h[:k]==p and not h[k]) for p in candidates)}
            assert found
            candidates = found
    assert all(0 <= u <= Z for u in z)
    if common:
        assert len(set(z)) == 1
    for i,j in edges:
        assert 2+z[i]+z[j]+(1+q)*abs(z[i]-z[j])/(1-q) <= G
    for j,i in enumerate(word):
        k = 1+(j==m-1)
        assert envelope(q,z[i],lo[j]) <= lo[(j+1)%m]+k*G
    # Nonnegative linear combination of valid raw supporting inequalities
    # in variables gamma, z_i, l_j. The l coefficients must cancel.
    zc = [Q(0)]*n
    lc = [Q(0)]*m
    objcoef = bound = Q(0)
    for key, weight in obj['dual']:
        y = Q(weight)
        assert y > 0
        if key[0]=='pilot':
            _,i,j = key
            assert (min(i,j),max(i,j)) in edges
            objcoef += y
            zc[i] += 2*y/(1-q)
            zc[j] -= 2*q*y/(1-q)
            bound += y*(S-2)
        elif key[0]=='bound':
            zc[key[1]] += y
            bound += y*Z
        else:
            tag,j,branch,point = key
            assert tag=='cut' and branch in ('A','B') and 0 <= j < m
            p = Q(point)
            if branch=='A':
                assert q <= p <= 1
                c, g = 2, Q(1)
            else:
                assert 1 <= p <= 1/q
                c, g = -2,q
            k = 1+(j==m-1)
            objcoef += k*y
            zc[word[j]] += 4*y*(1-p)*p*g/(1-q)
            lc[j] += y*p
            lc[(j+1)%m] -= y
            bound += y*(k*S-(1-p)*c)
    if common:
        zc = [sum(zc)]
    assert objcoef >= 1 and not any(lc) and max(zc) <= 0
    assert (bound-Z*sum(zc))/objcoef == upper
    if L <= 5:
        D = (m-1)//2
        B = (3-q)/(1+q)*(1+2*(q**(-D)-1)/(1-q))
        assert lower == upper == min(2*Z,S/(1+B))
    return lower,upper


def main():
    results = {}
    for line in Path('results/chain.jsonl').read_text().splitlines():
        o = json.loads(line)
        key = (o['kind'],o['n'],o['L'],len(o['word']))
        a = results.setdefault(key,{})
        assert o['common'] not in a
        a[o['common']] = verify(o)
    assert len(results) == 42, "incomplete certificate set"
    with open('results/chain.csv','w') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['kind','n','L','m','scope','free_lower','free_upper',
                    'common_lower','common_upper','ratio_lower'])
        for key, v in results.items():
            a,b = v[False]
            c,d = v[True]
            assert c <= b
            scope = 'inner' if key[0]=='square' else 'exact_program'
            w.writerow([*key,scope,*map(float,[a,b,c,d,a/d])])
    print(len(results)*2, 'rational primal + dual checks')


if __name__=='__main__':
    main()
