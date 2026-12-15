"""Semi-infinite convex design for a rooted path. Exact primal/dual certificates.

Use python -m src.design. Results are pure rationals, timing is logged separately.
"""
import argparse
import itertools
import json
import time
from pathlib import Path
from fractions import Fraction as F

from .exact import Constants, line, maxima, case_id
from .simplex import solve


class Design:
    def __init__(self, L, d, common=False, bit=True):
        self.c = c = Constants.make(L)
        self.name = case_id(L,d,common,bit)
        self.d = d
        self.common = common
        self.bit = bit
        q,r,Z,S = c.q,c.r,c.Z,c.S
        self.beta = [1+(0 if common else j) for j in range(d+1)]
        offset = 1+max(self.beta)
        self.l = [offset+4*j for j in range(d+1)]
        self.u = [offset+4*j+2 for j in range(d+1)]
        self.n = offset+4*(d+1)
        self.rows, self.keys, self.used = [], [], set()
        for j in range(1 if common else d+1):
            self.add(('box',j),[(self.beta[j],1)],Z)
        for j in range(1,d+1):
            for i,t in [(j,j-1),(j-1,j)]:
                self.add(('pilot',i,t),[(0,1),(self.beta[i],-2/(1-q)),(self.beta[t],2*q/(1-q))],F(0))
            if bit:
                self.add(('width',j),[(0,2)]+self.du(j)+self.dl(j,-1),S)
            else:
                self.add(('capl',j),[(0,1)]+self.dl(j-1)+self.dl(j,-1),S)
                self.add(('capu',j),[(0,1)]+self.du(j)+self.du(j-1,-1),S)
        self.locations = [('root',0)] + [(loc,j) for j in range(1,d+1) for loc in ['low','high']]
        for loc,j in self.locations:
            for branch, ps in [('A',[q,F(1)]),('B',[1/r,1/q,F(1)])]:
                for p in ps:
                    self.cut(loc,j,branch,p)

    def add(self, key, terms, b):
        if key in self.used:
            return
        self.used.add(key)
        self.keys.append(key)
        self.rows.append((terms,b))

    def dl(self, j, scale=1):
        return [(self.l[j],scale),(self.l[j]+1,-scale)]

    def du(self, j, scale=1):
        return [(self.u[j],scale),(self.u[j]+1,-scale)]

    def cut(self, loc, j, branch, p):
        c = self.c
        a,b,h = line(c.q,branch,p)
        terms = [(self.beta[j],-h)]
        if loc == 'root':
            terms += self.dl(0,a)+self.du(0,-1)
        elif loc == 'low':
            terms += self.dl(j,a)+self.dl(j-1,-1)+[(0,1)]
        else:
            terms += self.du(j-1,a)+self.du(j,-1)+[(0,a)]
        self.add((loc,j,branch,str(p)),terms,c.yp-a*c.ym-b-h*c.Z)

    def unpack(self, x):
        return (x[0], [self.c.Z-x[i] for i in self.beta],
                [self.c.ym+x[i]-x[i+1] for i in self.l],
                [self.c.yp+x[i]-x[i+1] for i in self.u])

    def constraints(self, plan):
        gamma,z,l,u = plan
        G = self.c.S-gamma
        yield 'root',0,z[0],l[0],u[0]
        for j in range(1,self.d+1):
            yield 'low',j,z[j],l[j],l[j-1]+G
            yield 'high',j,z[j],u[j-1]-G,u[j]

    def refine(self, plan, digits):
        q = self.c.q
        rootbad = adj = F(0)
        bads = {}
        for name, j, z, arg, rhs in self.constraints(plan):
            bad = F(0)
            for h,branch,p in maxima(q,z,arg):
                if h <= rhs:
                    continue
                bad = max(bad,h-rhs)
                rounded = round(p,digits)
                lo,hi = (q,F(1)) if branch=='A' else (F(1),1/q)
                self.cut(name,j,branch,max(lo,min(hi,rounded)))
            if name == 'root':
                rootbad = bad
            adj = max(adj,bad/q+(rootbad if j==1 else 0) if name=='high' else bad)
            if bad:
                bads[name+str(j)] = str(bad)
        return rootbad,adj,bads

    def certificate(self, digits=14, rtol=F(1,10**6), rounds=55, checked=False):
        hist = []
        for it in range(rounds):
            m = len(self.rows)
            x,y,nit = solve(self.rows,self.n,checked=checked)
            plan = self.unpack(x)
            gamma,z,l,u = plan
            rootbad,adj,bads = self.refine(plan,digits)
            hist.append(dict(m=m,pivots=nit,upper=str(gamma),adjust=str(adj),
                             residuals=bads,added=len(self.rows)-m))
            if adj <= rtol*gamma:
                break
            if len(self.rows) == m:
                raise RuntimeError(f"{self.name}: increase digits")
        else:
            raise RuntimeError(f"{self.name}: more rounds required")
        assert gamma-adj > 0
        u[0] += rootbad
        def rational(v):
            return [str(x) for x in v]
        return dict(name=self.name, L=self.c.L, depth=self.d, common=self.common, bit=self.bit,
                    lower=str(gamma-adj),upper=str(gamma),z=rational(z),lo=rational(l),
                    hi=rational(u),root_adjustment=str(rootbad),
                    dual=[[self.keys[i],str(mult)] for i,mult in sorted(y.items())],
                    history=hist,cut_keys=self.keys)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',default='configs/certificates.json')
    parser.add_argument('--out',default='data')
    parser.add_argument('--checked',action='store_true')
    args = parser.parse_args()
    config = json.loads(Path(args.config).read_text())
    out = Path(args.out)
    out.mkdir(exist_ok=True,parents=True)
    count = 0
    with (out/'certificates.jsonl').open('w') as f:
        for values in itertools.product(*(config[k] for k in ['L','depth','common','bit'])):
            obj = Design(*values)
            t = time.perf_counter()
            result = obj.certificate(config['precision'],F(config['relative_width']),
                                     config['max_rounds'],checked=args.checked)
            f.write(json.dumps(result,separators=(',',':'))+'\n')
            f.flush()
            count += 1
            g,G = map(F,(result['lower'],result['upper']))
            print(f"{count:3} {obj.name:<22s} {float(g):.12g} [{float((G-g)/G):.4g}] "
                  f"{len(result['history']):3} rounds {time.perf_counter()-t:.4f} s",flush=True)


if __name__=='__main__':
    main()

