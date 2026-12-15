"""Independent SOCP formulation. Diagnostics only: solver statuses are not certificates."""
import warnings
import argparse
from pathlib import Path
import json
import csv
import time
from fractions import Fraction as F
import numpy as np
import cvxpy as cp


def constants(L):
    q = 1./L
    S = 8*(1-q)/(3-q) if L<=5 else 4*(L-1)/(L-2+2*np.sqrt(L-1))
    return q,(S-2)/2,S


def problem(L,d,common,bit,flip):
    q,Z,S = constants(L)
    z=cp.Variable(d+1, name='z')
    x=cp.Variable(d+1, name='small')
    y=cp.Variable(d+1, name='large')
    gain=cp.Variable(name='gain')
    G=S-gain
    con=[z>=0,z<=Z,gain>=0,G>=2]
    if common:
        con.append(z==z[0])
    eps=np.ones(d+1)
    if flip:
        eps[-1]=-1
    signed=cp.multiply(z,eps)
    con.append(2+z[1:]+z[:-1]+(1+q)/(1-q)*cp.abs(signed[1:]-signed[:-1])<=G)

    def bounding(j,left,right):
        if eps[j]<0:
            left,right=-right,-left
        # f(s)=right-(s*left + (1-s)*(base+coeff*s)) >= 0 for every s in [a,b].
        for a,b,base,coeff in [(q,1,2,4*z[j]/(1-q)),(1,L,-2,4*q*z[j]/(1-q))]:
            lm=cp.Variable(nonneg=True)
            A=coeff+lm
            B=base-coeff-left-lm*(a+b)
            C=right-base+lm*a*b
            con.append(cp.SOC(A+C,cp.hstack([B,A-C])))
    bounding(0,x[0],y[0])
    for j in range(1,d+1):
        bounding(j,x[j],x[j-1]+G)
        bounding(j,y[j-1]-G,y[j])
    if bit:
        con.append(y[1:]-x[1:]<=2*G)
    else:
        con.extend([x[:-1]-x[1:]<=G,y[1:]-y[:-1]<=G])
    return cp.Problem(cp.Maximize(gain),con), (gain,x,y,z), eps


def residual(L,bit,common,eps,sol):
    q,Z,S=constants(L)
    ga,x,y,z=sol
    G=S-ga
    v=[0,-ga,2-G,max(-z),max(z-Z)]
    if common:
        v.append(np.ptp(z))
    def bound(j,l,h):
        if eps[j]<0:
            l,h=-h,-l
        for a,b,base,c in [(q,1,2,4*z[j]/(1-q)),(1,L,-2,4*q*z[j]/(1-q))]:
            par=[a,b]
            if c>0:
                par.append(np.clip((l-base+c)/(2*c),a,b))
            v.append(max(t*l+(1-t)*(base+c*t)-h for t in par))
    bound(0,x[0],y[0])
    for j in range(1,len(x)):
        v.append(2+z[j]+z[j-1]+(1+q)/(1-q)*abs(eps[j]*z[j]-eps[j-1]*z[j-1])-G)
        bound(j,x[j],x[j-1]+G)
        bound(j,y[j-1]-G,y[j])
        if bit:
            v.append(y[j]-x[j]-2*G)
        else:
            v.extend([x[j-1]-x[j]-G,y[j]-y[j-1]-G])
    return float(max(v))


def benchmark(L,d,common,bit,flip,tols,ref):
    prob,vs,eps=problem(L,d,common,bit,flip)
    for tol in tols:
        row=dict(L=L,d=d,common=int(common),bit=int(bit),flip=int(flip),tol=tol,
                 status='',gain=None,max_violation=None,reference_lower=None,reference_upper=None,
                 relative_miss=None,solver_iters=None,solver_seconds=None,warning='')
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            try:
                prob.solve(solver='CLARABEL',tol_gap_abs=tol,tol_gap_rel=tol,tol_feas=tol,
                           warm_start=False,max_iter=300)
                row['status']=prob.status
            except cp.SolverError as exc:
                row['status']='solver_error'
                row['warning']=str(exc)
            row['warning']+=' '.join(str(w.message) for w in caught)
        if row['status'].startswith('optimal'):
            sol=[p.value for p in vs]
            g=float(sol[0])
            row['gain']=g
            row['max_violation']=residual(L,bit,common,eps,sol)
            row['solver_iters']=prob.solver_stats.num_iters
            row['solver_seconds']=prob.solver_stats.solve_time
            if ref is not None:
                a,b=ref
                row['reference_lower']=a
                row['reference_upper']=b
                row['relative_miss']=max(0,a-g,g-b)/b
            row['plan']=[float(sol[0])]+[list(map(float,x)) for x in sol[1:]]
        yield row


def run(a):
    settings=json.loads(a.config.read_text())
    cases=[]
    for r in map(json.loads,(a.data/'certificates.jsonl').read_text().splitlines()):
        cases.append((r['L'],r['depth'],r['common'],r['bit'],False,
                      tuple(float(F(r[k])) for k in ['lower','upper'])))
    for L in settings['near']:
        for d in settings['depth']:
            for bit,flip in [(True,False),(False,False),(False,True)]:
                cases.append((L,d,False,bit,flip,None))
    a.out.mkdir(parents=True,exist_ok=True)
    begin=time.monotonic()
    results=[]
    with (a.data/'soc.jsonl').open('w') as f:
        for i,params in enumerate(cases):
            for row in benchmark(*params[:5],settings['tolerances'],params[5]):
                f.write(json.dumps(row,separators=(',',':'))+'\n')
                row.pop('plan',None)
                results.append(row)
            if i%25==0:
                f.flush()
                print(f"{i+1:4d}/{len(cases)} compiled; {time.monotonic()-begin:.1f} s",flush=True)
    with (a.out/'soc.csv').open('w') as f:
        w=csv.DictWriter(f,results[0])
        w.writeheader()
        w.writerows(results)
    from collections import Counter
    for tol in settings['tolerances']:
        old=[r for r in results if r['tol']==tol and r['L'] in [4,5,10,17,65]]
        near=[r for r in results if r['tol']==tol and r['L'] not in [4,5,10,17,65]]
        print('tolerance',tol,'certified cases',Counter(r['status'] for r in old),
              'extra cases',Counter(r['status'] for r in near))
        checked=[r for r in old if r['relative_miss'] is not None]
        print('  relative errors >1%, >0.01%, max',
              *[sum(r['relative_miss']>eps for r in checked) for eps in [.01,.0001]],
              max(r['relative_miss'] for r in checked),
              'max feasibility residual',max(r['max_violation'] for r in checked))
        pos={(r['L'],r['d']):r['gain'] for r in near if not r['bit'] and not r['flip']}
        compare=[r['gain']-pos[r['L'],r['d']] for r in near if r['flip'] and r['gain'] is not None
                 and pos[r['L'],r['d']] is not None]
        if compare:
            print('  returned last-sign alternatives',len(compare),
                  'nominally higher by >1e-7',sum(x>1.e-7 for x in compare),'max diff',max(compare))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--config',type=Path,default=Path('configs/soc.json'))
    p.add_argument('--data',type=Path,default=Path('data'))
    p.add_argument('--out',type=Path,default=Path('results'))
    run(p.parse_args())

