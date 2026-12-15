from linear import *
import numpy as np
from scipy.optimize import linprog
from fractions import Fraction as Q
from math import lcm
def data(w,sign):
    # variables constant and seven unsigned deficits d_i incl center, then actions
    I=np.array(np.eye(15),dtype=int).tolist()
    from sympy import eye
    mat=eye(15)
    C=mat.row(0)
    d=[mat.row(i) for i in range(1,8)]
    x=[mat.row(i) for i in range(8,15)]
    L=w*w+1;q=Q(1,L);r=Q(w-1,w*w+w-1);B=Q(1,w-1)
    Z=Q((w-1)**2,w*w+2*w-1)
    R=Q((2*w-1)*(w*w-2),w*w*(w-1)**2)
    def integer(v):
        den=lcm(*[int(t.q) for t in v])
        return canon(tuple(int(t*den) for t in v))
    env=[C]+d+[C-a for a in d]
    rows=[]
    for i,j in path(7):
        if sign[i]!=sign[j]:env.append(d[i]+d[j]-(1+q)*C)
        for a,b in [(i,j),(j,i)]:
            env.append(d[a]-q*d[b])
            if a<3:
                t=q*(x[a]-d[a]) if sign[a]==1 else r*x[a]-(1-r)*R*C+B*d[a]
            else:
                t=(x[a]+B*d[a])/r if sign[a]==1 else x[a]/q+(1/q-1)*R*C-d[a]
            rows.append(integer(x[b]-t))
    E=[integer(z)[:8] for z in env]
    # easy weights
    ds=[a if s==1 else 2*C-a for a,s in zip(d,sign)]
    T=integer(q*q/2*(ds[0]-ds[6])+q*(ds[1]-ds[5])+ds[2]-ds[4])[:8]
    return E,T,set(rows)
def norm(a):
    a=np.array(a,float)
    return a/np.max(abs(a),axis=1)[:,None]
def run(w):
    win=[]
    for sig in product((1,-1),repeat=6):
        signs=sig[:3]+(1,)+sig[3:]
        e,t,a=data(w,signs)
        good=0
        for order in masks(7):
            rows=project(a,7,order)
            if rows is None:continue
            A=norm(e+rows)
            r=linprog(t,A_ub=-A,b_ub=np.zeros(len(A)),bounds=[(1,1)]+[(0,1)]*7)
            if r.success and r.fun< -1e-6:
                print('miss',w,signs,order,r.fun,r.x,flush=True)
                win.append((signs,order));break
            good+=1
        else:print('passed',w,signs,good,flush=True)
    print('n misses',len(win))
if __name__=='__main__':run(3)
