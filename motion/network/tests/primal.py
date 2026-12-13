"""Independent floating primal LP verification. Reads constants and saved arcs only."""
from pathlib import Path
from fractions import Fraction
from itertools import product,permutations
import json
import numpy as np
from scipy.optimize import linprog
import pandas as pd

config=json.loads(Path('config.json').read_text())
Q=np.mean(config['y0'],axis=0);V=np.mean(config['x0'],axis=0)
g=config['g']
TH=np.array(config['theta'])
signs=np.array(list(product((-1.,1.),repeat=3)))
def theta(i,b):return TH[i]*(1+.05*np.r_[signs[b],0.,0.])
def physical(q):
    a,b,c,d,e=q
    y=np.cos(Q[1])*c
    return np.array([[a+b+2*y,b+y],[b+y,b]])
def regression(acc):
    u,v=acc
    c=np.cos(Q[1]);s=np.sin(Q[1])
    x,y=V
    z=g*np.cos(sum(Q))
    return np.array([[u,u+v,c*(2*u+v)-s*(2*x*y+y*y),g*np.cos(Q[0]),z],
                     [0,u+v,c*u+s*x*x,0,z]])
def lp(r,b1,b2,p,ang,hand):
    assert r!=1 or b1==b2
    # Construct the physical sensitivity directly from three accelerations, no left inverse.
    nom=TH[r];actual=theta(r,b1);target=theta(1,b2)
    bias=regression([0.,0.])@actual
    h=[]
    for a in ang+hand*np.arange(3)*2*np.pi/3:
        tau=regression([3*np.cos(a),3*np.sin(a)])@nom
        accel=np.linalg.solve(physical(actual),tau-bias)
        h.append(np.linalg.solve(physical(target),regression(accel))*.12)
    H=np.cumsum(h,axis=0).reshape(6,5)
    sol=linprog(-np.eye(5)[p],A_ub=np.vstack([H,-H]),b_ub=np.ones(12),
                bounds=(None,None),method='highs',options=dict(primal_feasibility_tolerance=1e-9,dual_feasibility_tolerance=1e-9))
    assert sol.success and np.max(abs(H@sol.x))<1.00000002
    return -sol.fun
def main():
    x=json.loads(Path('results/arcs.json').read_text())
    out=[]
    for item in x:
        r=item['root']-1;hand=item['hand']
        bound=float(Fraction(item['goal']))
        for l,k,(i,j,p),_ in item['arcs']:
            for d in [0.,.5,1.]:
                a=2*np.arctan((l+d)/(2**k))
                b=lp(r,i,j,p,a,hand)
                assert b>bound-1.e-8
                out.append([r+1,hand,i,j,p,l,k,d,b,b-bound])
    df=pd.DataFrame(out,columns=['root','hand','root_corner','target_corner','coordinate','l','k','fraction','value','margin'])
    print('arc primal LPs',len(df),'smallest numerical margin',df.margin.min())
    df.to_csv('results/primal.csv',index=False)
    t=float(Fraction(json.loads(Path('results/orientation.json').read_text())['t']))
    ang=2*np.arctan(t)
    cases=[('rotated4',3,ang,1),('original2',1,4*np.pi/3,1),('original4',3,4*np.pi/3,1)]
    for perm in permutations(range(3)):
        for rr in range(5):
            cases.append((''.join(str(i+1) for i in perm),rr,perm[0]*2*np.pi/3,
                       1 if (perm[1]-perm[0])%3==1 else -1))
    rows=[]
    for key,r,a,h in cases:
        for i,j in product(range(8),repeat=2):
            if r==1 and i!=j:continue
            for p in range(3):
                rows.append([key,r+1,a,h,i,j,p,lp(r,i,j,p,a,h)])
    tab=pd.DataFrame(rows,columns=['name','root','angle','hand','root_corner','target_corner','coordinate','value'])
    tab.to_csv('results/order_primal.csv',index=False)
    mx=tab.groupby(['name','root']).value.max().unstack()
    print('arm 2 inertia vertex checks',len(tab))
    print(mx.to_string())
    assert abs(mx.loc['rotated4',4]-14.142265878)<1.e-7
    assert abs(mx.loc['original2',2]-16.592865008)<1.e-7
    print('These finite LP tests are separate from the continuum proof.')
if __name__=='__main__':main()
