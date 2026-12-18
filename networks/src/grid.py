"""Uniform outer game for a DAG of finite relations, with exact rational arithmetic.

The formula uses one bounding box for each (incoming tuple, outgoing tuple).
It takes every legal joint delivery into account. It is intended for tiny
instances. Verification of feasible outputs is separate from optimization.
"""
from fractions import Fraction as Q
from itertools import product
from math import isqrt
import json
from pathlib import Path


def geometry(L, N):
    assert L > 3 and N >= 1
    q = 1 / Q(L)
    if L <= 5:
        Z = (1-3*q)/(3-q)
    else:
        w = isqrt(L-1)
        if w*w != L-1:
            raise ValueError('this rational demo requires sqrt(L-1) integral for L>5')
        Z = Q((w-1)**2, w*w+2*w-1)
    K = [q]
    while K[-1] < 1:
        K.append(min(Q(1), K[-1]*(1+Q(1, N))))
    return q, 2+2*Z, K


def geometry_inputs(K, N, p):
    for a, A in enumerate(K):
        for b in range(a, len(K)):
            B = K[b]
            for j in product(range(N+1), repeat=p):
                t = [Q(d, N) for d in j]
                yield A, B, t, K[a:b+1]


def noiseless(r):
    return [[i] for i in range(r)]


def instances():
    # A channels are triples (source, target, allowed outputs by input)
    single = [(0,1)]
    for L in (4, 5, 10):
        for N in (1, 2, 4):
            yield f'silent{L}_{N}', L, N, 1, 2, single, []
    for p in (1, 2):
        for r in (2, 3):
            for N in ((1, 2) if p == 1 else (1,)):
                yield f'pair{p}p{r}m_{N}', 4, N, p, 2, single, [(0,1,noiseless(r))]
    # This is a DAG with a second entrance at device 2.
    tri = [(0,1),(0,2),(1,2)]
    for extra in (False, True):
        arcs = [(i,i+1,noiseless(2)) for i in range(2)]
        if extra:
            arcs.append((0,2,noiseless(2)))
        yield f'triangle_{int(extra)}', 4, 1, 1, 3, tri, arcs
    # Two partially confusable inputs and a separate third one.
    yield 'fork',4,1,1,2,single,[(0,1,[[0,1],[1,2],[3]])]


def solve(instance, timeout=120000):
    import z3 as z
    name, L, N, p, n, edges, arcs = instance
    q, S, K = geometry(L, N)
    if not all(i < j for i,j,C in arcs):
        raise ValueError('number vertices in topological order')
    solver = z.Optimize()
    solver.set(timeout=timeout)
    real = lambda v: z.RealVal(str(v))
    G = z.Real('G')
    solver.add(G >= 2, G <= real(S))
    u = [[z.Real(f'u_{i}_{a}') for a in range(p)] for i in range(n)]
    pos = [[z.Bool(f'pos_{i}_{a}') for a in range(p)] for i in range(n)]
    for a in range(p):
        # Reflecting one entire coordinate preserves feasibility.
        solver.add(pos[0][a])
        for i in range(n):
            t = u[i][a]
            solver.add(z.If(pos[i][a], t >= 0, t <= 0))
        for i,j in edges:
            for k,kp in product([q,Q(1)],repeat=2):
                a0 = real(k)*u[i][a] - real(kp)*u[j][a]
                solver.add(2+a0 <= G, 2-a0 <= G)
    inc = [[e for e,(_,j,_) in enumerate(arcs) if j==i] for i in range(n)]
    out = [[e for e,(j,_,_) in enumerate(arcs) if j==i] for i in range(n)]
    labels = [sorted(set(y for row in C for y in row)) for _,_,C in arcs]
    loc = {}
    controls = {}
    for i in range(n):
        for s in product(*(labels[e] for e in inc[i])):
            X = list(product(*(range(len(arcs[e][2])) for e in out[i])))
            for x in X:
                t = f'b_{i}_{s}_{x}'
                use = z.Bool(t+'_on')
                lo = [z.Real(t+f'_l_{a}') for a in range(p)]
                hi = [z.Real(t+f'_h_{a}') for a in range(p)]
                loc[i,s,x] = use,lo,hi
                for l,h in zip(lo,hi):
                    solver.add(l >= -16, l <= h, h <= 16)
                if len(X)==1:
                    solver.add(use)
            for idx,(A,B,t,ks) in enumerate(geometry_inputs(K,N,p)):
                D = [z.Real(f'D_{i}_{s}_{idx}_{a}') for a in range(p)]
                controls[i,s,idx] = D
                value = []
                for a,w in enumerate(t):
                    solver.add(-22*L<=D[a],D[a]<=22*L)
                    c = z.If(pos[i][a],real(B*(1-w)+A*w),real(A*(1-w)+B*w))
                    value.append(real(4*w-2)+2*c*u[i][a])
                for k in ks:
                    y = [b+real(k)*d for b,d in zip(value,D)]
                    conds = []
                    for x in X:
                        use,lo,hi = loc[i,s,x]
                        conds.append(z.And([use]+[d for v,l,h in zip(y,lo,hi)
                                                  for d in (v>=l,v<=h)]))
                    solver.add(z.Or(conds))
    # Products of legal input/output choices. Unreachable states have arbitrary
    # extensions, which cannot become reachable via the forward simulation.
    alphabet = [[(a,b) for a,row in enumerate(C) for b in row] for _,_,C in arcs]
    used = set()
    for history in product(*alphabet):
        boxes = [loc[i, tuple(history[e][1] for e in inc[i]),
                         tuple(history[e][0] for e in out[i])] for i in range(n)]
        guard = z.And([b[0] for b in boxes])
        constraints = []
        for i,j in edges:
            for a in range(p):
                constraints.extend([boxes[i][2][a]-boxes[j][1][a] <= G,
                                    boxes[j][2][a]-boxes[i][1][a] <= G])
        solver.add(z.Implies(guard,z.And(constraints)))
    target = solver.minimize(G)
    status = solver.check()
    if status != z.sat:
        print(name, status, solver.reason_unknown(), flush=True)
        return
    m = solver.model()
    def val(x):
        v = m.evaluate(x, model_completion=True)
        return str(Q(v.numerator_as_long(), v.denominator_as_long()))
    def row(items):
        return list(map(val,items))
    if str(target.lower())!=val(G):
        raise RuntimeError(f'open optimization objective {target.lower()} vs {val(G)}')
    data = dict(instance=instance,G=val(G),u=list(map(row,u)),
                boxes=[[i,s,x,row(lo),row(hi)] for (i,s,x),(use,lo,hi) in loc.items()
                       if z.is_true(m.evaluate(use))],
                D=[[i,s,idx,row(d)] for (i,s,idx),d in controls.items()])
    print(name, 'K', len(K),'D',len(controls),'boxes',len(data['boxes']),'G',data['G'],
          'S-G',S-Q(data['G']),flush=True)
    return data


if __name__ == '__main__':
    import sys
    directory = Path('results/grid')
    directory.mkdir(parents=True,exist_ok=True)
    for instance in instances():
        if len(sys.argv)>1 and instance[0] not in sys.argv[1:]:
            continue
        record = solve(instance)
        if record:
            (directory/(instance[0]+'.json')).write_text(json.dumps(record)+'\n')
