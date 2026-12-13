"""Enclose the optimum in the delayed one-bit example in exact rationals.
Independent check by a finite-dimensional search on all prefix velocities
and support evaluation on a time mesh.
"""
from fractions import Fraction as Q
from math import isqrt
from pathlib import Path
from itertools import product
import json
import numpy as np
from scipy.optimize import differential_evolution,linprog
import pandas as pd
D=10**24
def root(x):
    j=isqrt(x.numerator*D*D//x.denominator)
    y=Q(j,D)
    assert y*y<=x<(y+Q(1,D))**2
    return y,y+Q(1,D)
h=Q(1,5);U=Q(1,2);a=U*h;g=U-a;eta=Q(2,5);d=U-g/2
def peak(A,B):
    s,t=root(2*(1-B/A))
    assert s-1>=eta and t-1<1
    return 3*A-B-2*A*t,3*A-B-2*A*s,s-1,t-1
def witness():
    k=peak(Q(2),Q(0))[1]
    base=peak(2*d,-eta*a)
    assert base[0]>2*a*eta and 2*d-2*base[0]/k<Q(1,10)<g-2*a
    def pair(c):return peak(2*d-c,Q(0)),peak(2*d+c,-2*eta*a)
    l=Q(0);r=Q(1,10)
    assert pair(l)[0][0]>pair(l)[1][1] and pair(r)[0][1]<pair(r)[1][0]
    for _ in range(58):
        c=(l+r)/2;L,R=pair(c)
        if L[0]>R[1]:l=c
        else:
            assert L[1]<R[0]
            r=c
    low=pair(r)[0][0];high=pair(l)[0][1]
    assert low>base[1] and 1-high>eta*a+(1-eta)*(U+r)
    assert low/base[1]>Q('1.0073')
    lo=lambda x:str(x.numerator)+'/'+str(x.denominator)
    def enc(u,v):
        assert u<=v
        return dict(lower=lo(u),upper=lo(v),show=float((u+v)/2))
    return dict(threshold=enc(l,r),gain=enc(low,high),risk=enc(1/high,1/low),
        centered=enc(1/base[1],1/base[0]),switch_left=enc(*pair(l)[0][2:]),
        switch_right=enc(pair(r)[1][2],pair(l)[1][3]),
        saving=enc(1-base[1]/low,1-base[0]/high))

def support(x,t):
    # Use the original determinant, not the closed form, and optimize
    # over arbitrary post-reception slopes separately for each (u,v).
    c=x[0];u,v=t;dt=1/40
    clock=np.arange(17)*dt
    P=np.r_[0,np.cumsum(x[1:])*dt]
    Vu=np.interp(u,clock,P);Vv=np.interp(v,clock,P)
    p=(v*Vu-u*Vv)/(u+v)
    b=(v*np.maximum(0,u-.4)-u*np.maximum(0,v-.4))/(u+v)
    weight=((v-u)*np.maximum(0,u-.4)+u*np.maximum(v-np.maximum(u,.4),0))/(u+v)
    return min(np.max(abs(p+cen*b)+width*weight) for cen,width in
               [((c-.4)/2,.3-c/2),((c+.4)/2,.3+c/2)])
def independent(w):
    t=np.array([(i/40,j/40) for i in range(1,40) for j in range(i+1,41)]).T
    vals=[]
    for seed in [41,68,98]:
        sol=differential_evolution(lambda x:-support(x,t),[(-.4,.4)]+[(-.1,.1)]*16,
             tol=2.e-6,popsize=4,maxiter=110,seed=seed,polish=True)
        assert -sol.fun<=w['gain']['show']+1.e-12
        vals.append([seed,-sol.fun,*sol.x,int(sol.success),sol.nfev])
    pd.DataFrame(vals,columns=['seed','gain','cut']+['p%d'%j for j in range(16)]+[
                    'solver_converged','evaluations']).to_csv('results/prefix_search.csv',index=False)
    print('mesh gains and termination flags',[(z[1],z[-2]) for z in vals])
    # A separate LP measures the distance to a line through the origin using
    # only the actual turning points of each explicit trajectory.
    c=w['threshold']['show'];res=[]
    for name,sign in [('left',1),('right',-1)]:
        u=w['switch_'+name]['show'];center=(c-sign*.4)/2;radius=.3-sign*c/2
        ts=np.array([.4,u,1.])
        path=np.cumsum(np.diff(np.r_[0,ts])*np.array([.1,center+sign*radius,center-sign*radius]))
        p=linprog([0.,1.],A_ub=np.c_[np.r_[ts,-ts],-np.ones(6)],b_ub=np.r_[path,-path],
                  bounds=[(None,None),(0,None)],method='highs')
        assert p.success and abs(p.fun-w['gain']['show'])<1.e-12
        res.append(dict(cell=name,ts=ts.tolist(),path=path.tolist(),gain=p.fun,slope=p.x[0]))
    Path('results/prefix_lp.json').write_text(json.dumps(res,indent=2)+'\n')
    print('independent LP',res)
if __name__=='__main__':
    w=witness();print({k:v['show'] for k,v in w.items()},flush=True)
    Path('results/late.json').write_text(json.dumps(w,indent=2)+'\n')
    independent(w)
