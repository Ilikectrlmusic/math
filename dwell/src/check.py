"""Independently check the exact finite design certificates.

No dependency on src.design, src.exact, src.simplex, NumPy or an optimizer.
All inequalities are checked in the original (unshifted) variables.
"""
from fractions import Fraction as Q
from collections import defaultdict
from pathlib import Path
from math import isqrt
import argparse
import json
import csv
import itertools


def constants(L):
    q = Q(1,L)
    if L in (4,5):
        S = Q(8*(L-1),3*L-1)
    else:
        w = isqrt(L-1)
        assert w*w == L-1 and L > 5
        S = Q(4*(L-1),L-2+2*w)
    return q,(S-2)/2,S


def evaluate(q,z,y,kind,p):
    u = 2*z/(1-q)
    b = 2*(1+u*p) if kind == 'A' else 2*(q*u*p-1)
    return b + p*(y-b)


def envelope(q,z,y):
    # Interpolate by evaluating each conditional expression at 0,1,2.
    vals = []
    for branch, a, b in [('A',q,Q(1)),('B',Q(1),1/q)]:
        def f(p):
            return evaluate(q,z,y,branch,p)
        y0,y1,y2 = f(0),f(1),f(2)
        quad = (y2-2*y1+y0)/2
        lin = y1-y0-quad
        assert quad <= 0
        vals.extend([f(a),f(b)])
        if quad and a < -lin/(2*quad) < b:
            vals.append(f(-lin/(2*quad)))
    return max(vals)


def read_plan(rec):
    L,d = rec['L'],rec['depth']
    q,Z,S = constants(L)
    gain = Q(rec['lower'])
    z,l,u = [list(map(Q,rec[k])) for k in ['z','lo','hi']]
    assert len(z) == len(l) == len(u) == d+1
    return q,Z,S,S-gain,z,l,u


def primal(rec):
    q,Z,S,G,z,l,u = read_plan(rec)
    assert 2 <= G < S and max(z) <= Z and min(z) >= 0
    assert not rec['common'] or len(set(z)) == 1
    assert max(map(abs,l+u)) <= 16
    assert envelope(q,z[0],l[0]) <= u[0]
    assert u[0]-l[0] >= S
    for j in range(1,len(z)):
        # Enumerate the four first-interval extrema without combining signs.
        p,c = [2*zz/(1-q) for zz in z[j-1:j+1]]
        for x in [q*p-1,p+1]:
            for v in [q*c-1,c+1]:
                assert abs(x-v) <= G
        assert envelope(q,z[j],l[j]) <= l[j-1]+G
        assert envelope(q,z[j],u[j-1]-G) <= u[j]
        assert l[j-1]-G <= l[j] < l[j-1] and u[j-1] < u[j] <= u[j-1]+G
        if rec['bit']:
            cut = (l[j]+u[j])/2
            assert u[j]-G <= cut <= l[j]+G
            assert l[j-1] <= cut <= u[j-1]
        else:
            for y in [l[j-1],u[j-1]]:
                t = max(l[j],y-G)
                assert envelope(q,z[j],t) <= min(y+G,u[j])


def dual(rec):
    q,Z,S = constants(rec['L'])
    coeff = defaultdict(Q)
    rhs = Q(0)
    def add(key,t):
        nonlocal rhs
        if key == 'rhs':
            rhs += mu*t
        else:
            coeff[key] += mu*t
    def z(j):
        return ('z',0 if rec['common'] else j)
    for row, weight in rec['dual']:
        mu = Q(weight)
        assert mu > 0
        name,j = row[:2]
        assert 0 <= j <= rec['depth']
        if name == 'box':
            add(z(j),-1)
        elif name == 'pilot':
            t = row[2]
            assert 0 <= t <= rec['depth'] and abs(t-j)==1
            add(z(j),2/(1-q))
            add(z(t),-2*q/(1-q))
            add('g',1)
            add('rhs',S-2)
        elif name in ['width','capl','capu']:
            assert j > 0 and rec['bit'] == (name=='width')
            if name == 'width':
                add(('u',j),1)
                add(('l',j),-1)
                add('g',2)
                add('rhs',2*S)
            elif name == 'capl':
                add(('l',j-1),1)
                add(('l',j),-1)
                add('g',1)
                add('rhs',S)
            else:
                add(('u',j),1)
                add(('u',j-1),-1)
                add('g',1)
                add('rhs',S)
        else:
            assert name in ['root','low','high'] and (name=='root')==(j==0)
            kind,p = row[2],Q(row[3])
            assert (kind == 'A' and q <= p <= 1) or (kind == 'B' and 1 <= p <= 1/q)
            b = evaluate(q,Q(0),Q(0),kind,p)
            a = evaluate(q,Q(0),Q(1),kind,p)-b
            h = evaluate(q,Q(1),Q(0),kind,p)-b
            add(z(j),h)
            add('rhs',-b)
            if name == 'root':
                add(('l',0),a)
                add(('u',0),-1)
            elif name == 'low':
                add(('l',j),a)
                add(('l',j-1),-1)
                add('g',1)
                add('rhs',S)
            else:
                add(('u',j-1),a)
                add(('u',j),-1)
                add('g',a)
                add('rhs',a*S)
    gamma = coeff.pop('g')
    assert gamma >= 1
    for (key,i),v in coeff.items():
        if key == 'z':
            assert v <= 0
            rhs -= v*Z
        else:
            assert v == 0
    assert rhs/gamma == Q(rec['upper'])


def check_all(file,out,config):
    cases = list(map(json.loads,file.read_text().splitlines()))
    expected = list(itertools.product(*(config[k] for k in ['L','depth','common','bit'])))
    assert [(r['L'],r['depth'],r['common'],r['bit']) for r in cases] == expected
    gaps = []
    matches = 0
    rows = []
    gains = {}
    for rec in cases:
        primal(rec)
        dual(rec)
        q,Z,S,G,z,l,u = read_plan(rec)
        low,up = Q(rec['lower']),Q(rec['upper'])
        assert low <= up and (up-low) <= Q(config['relative_width'])*up
        gaps.append((up-low)/up)
        L,d = rec['L'],rec['depth']
        if L in [4,5]:
            phi = 1+2*sum(q**(-i) for i in range(1,d+1)) if rec['bit'] else q**(-d)
            peak = max(Q(2),8*(1-q)*phi/(1+q+(3-q)*phi))
            assert G == peak and up == low
            matches += 1
        gains[L,d,rec['common'],rec['bit']] = low,up
        rows.append([L,d,int(rec['common']),int(rec['bit']),float(S),float(G),
                     float(low),float(up),float(gaps[-1]),len(rec['history']),
                     sum(h['pivots'] for h in rec['history']),len(rec['dual']),float(min(z)),float(max(z))])
    out.mkdir(parents=True,exist_ok=True)
    with (out/'certificates.csv').open('w') as f:
        w = csv.writer(f)
        w.writerow('L d common bit S attainable_peak_inf gain_lb gain_ub relative_gap rounds pivots dual_rows min_z max_z'.split())
        w.writerows(rows)
    print(f"Independent primal+dual checks: {len(rows)}. Analytic equalities: {matches}.")
    print(f"Maximum relative bracket: {float(max(gaps)):.10g}.")
    ratios = []
    with (out/'dominance.csv').open('w') as f:
        w = csv.writer(f)
        w.writerow('L d free_bit_lb common_real_ub ratio_lb advantage_certified'.split())
        for L,d in itertools.product(config['L'],config['depth']):
            low = gains[L,d,False,True][0]
            up = gains[L,d,True,False][1]
            k = low/up
            if k>1:
                print(f"L={L:2d} d={d} free 1-bit lower={float(low):.10g} common-real upper={float(up):.10g} ratio>={float(k):.9g}")
            ratios.append(k)
            w.writerow([L,d,float(low),float(up),float(k),int(k>1)])
    print(f"Strict separations: {sum(r>1 for r in ratios)} out of {len(ratios)}.")


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError("assertions must be enabled")
    p = argparse.ArgumentParser()
    p.add_argument('--data',type=Path,default=Path('data'))
    p.add_argument('--out',type=Path,default=Path('results'))
    p.add_argument('--config',type=Path,default=Path('configs/certificates.json'))
    args = p.parse_args()
    check_all(args.data/'certificates.jsonl',args.out,json.loads(args.config.read_text()))

