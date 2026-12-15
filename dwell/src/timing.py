"""Exact positive-delay and perturbation certificates for the optimized binary policies."""
import argparse
import csv
import json
from pathlib import Path
from fractions import Fraction as F
from itertools import product
from .check import read_plan, envelope, primal


def trajectory_range(alphas, ys, s, t):
    # y = 2 alpha + k delta. Nonnegative coefficients up to the stop.
    if t <= 1+s:
        a,b = t,0
    elif t <= 2+s:
        b = t-1-s
        a = t-2*b
    elif t <= 3+s:
        b = 3+s-t
        a = s*b
    else:
        a,b = 0,0
    assert a >= 0 and b >= 0
    return [a*alphas[k]+b*ys[k] for k in range(2)]


def to_float(xs):
    if isinstance(xs,list):
        return [to_float(x) for x in xs]
    return float(xs)


class Timing:
    def __init__(self, rec):
        primal(rec)
        assert rec['bit']
        q,Z,S,G,z,lo,hi = read_plan(rec)
        d = rec['depth']
        self.name,self.d,self.L = rec['name'],d,rec['L']
        self.S,self.goal = S,S-G
        pilots = [2*v/(1-q) for v in z]
        assert min(pilots)>0 and max(pilots)<2
        assert max(map(abs,lo+hi)) <= 10
        self.umin = min(pilots)
        Hf = 64+(210+16/self.umin)*self.L
        short = 2+16*self.L/self.umin
        cases = []
        aa = [[q*v-1,v+1] for v in pilots]
        for j in range(1,d+1):
            cut = (lo[j]+hi[j])/2
            for b,t in enumerate([lo[j],hi[j-1]-G]):
                assert lo[j] <= t <= hi[j]
                values = [t,envelope(q,z[j],t)]
                assert values[1] <= hi[j]
                cases.append([aa[j-1],[lo[j-1],hi[j-1]],aa[j],values,cut])
        self.raw = [Hf,short,cases]
        self.f = to_float(self.raw)

    def bound(self, step, nu=0, rho=0, rational=True):
        Hf,short,cases = self.raw if rational else self.f
        assert 0 < step and 2*step*self.d <= 1 and nu >= 0 and rho >= 0
        delta = nu+rho
        assert Hf*delta <= 1
        eta = short*delta+4*nu/step
        best = 0
        n = 0
        argmax = None
        for i,(pa,py,ca,cy,cut) in enumerate(cases):
            j,b = i//2+1,i%2
            sp,sc = (j-1)*step,j*step
            times = [0,1+sp,1+sc,2+sp,2+sc,3+sp,3+sc,4]
            pr = [max(py[0],cut-eta) if b else py[0],py[1] if b else min(py[1],cut+eta)]
            if pr[0] > pr[1]:
                continue
            for t in times:
                pmin,pmax = trajectory_range(pa,pr,sp,t)
                cmin,cmax = trajectory_range(ca,cy,sc,t)
                for side,v in enumerate([pmax-cmin,cmax-pmin]):
                    n += 1
                    if v > best:
                        best,argmax = v,(j,b,t,side)
        return best+2*Hf*delta,n,argmax

    def find(self):
        # Bisection chooses candidates, never certifies maximality. Verify in Q afterwards.
        floor = self.goal/2
        threshold = float(self.S-floor)
        lo,hi = 0.,.45/self.d
        for _ in range(62):
            mid = (lo+hi)/2
            v = self.bound(mid,rational=False)[0]
            if v <= threshold:
                lo = mid
            else:
                hi = mid
        step = F(f'{lo*.996:.18f}')
        Hf,short,_ = self.raw
        diff = self.S-self.bound(step/2)[0]-floor
        assert diff>0 and step>0
        eps = round(F(4,5)*diff/(2*Hf+short+8/step),25)
        w = round(F(4,5)*diff/(2*Hf+short),23)
        assert eps>0 and w>0
        for mode,s,n,v in [('clean',step,F(0),F(0)),('sensor',step/2,eps,F(0)),
                            ('residual',step/2,F(0),w)]:
            peak,count,worst = self.bound(s,n,v)
            assert self.S-peak >= floor and count == 32*self.d
            yield dict(name=self.name,L=self.L,depth=self.d,mode=mode,step=str(s),tau=str(s/2),
                       nu=str(n),rho=str(v),peak_bound=str(peak),gain=str(self.S-peak),
                       fraction=str((self.S-peak)/self.goal),terminal_bound=str((n+v)*Hf),
                       Hf=str(Hf),corners=count,worst_edge=worst[0],worst_bit=worst[1],
                       worst_time=str(worst[2]),worst_direction=worst[3])


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--data',type=Path,default=Path('data'))
    p.add_argument('--out',type=Path,default=Path('results'))
    a = p.parse_args()
    rows = []
    for rec in map(json.loads,(a.data/'certificates.jsonl').read_text().splitlines()):
        if not rec['bit']:
            continue
        timing = Timing(rec)
        rows.extend(timing.find())
    (a.data/'timing.jsonl').write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rows))
    a.out.mkdir(exist_ok=True,parents=True)
    with (a.out/'timing.csv').open('w') as f:
        w = csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        for row in rows:
            w.writerow({k: float(F(v)) if isinstance(v,str) and '/' in v else v for k,v in row.items()})
    print(f"{len(rows)} exact checks. {sum(r['corners'] for r in rows)} directed breakpoint inequalities.")
    print(f"Minimum retained fraction {float(min(F(r['fraction']) for r in rows)):.9g}.")
    for r in rows:
        if (r['L'],r['depth']) in [(4,2),(10,3),(65,7)] and 'free' in r['name']:
            print(r['name'],r['mode'],*[k+'='+format(float(F(r[k])),'.10g') for k in ['tau','nu','rho','gain','terminal_bound']])


if __name__ == '__main__':
    main()

