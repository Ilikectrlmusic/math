from math import sqrt
import numpy as np
from scipy.optimize import minimize_scalar
def stats(w):
    q=1/(1+w*w);r=(w-1)/(w*w+w-1);B=1/(w-1);C=(2*w-1)*(w*w-2)/(w*w*(w-1)**2)
    Z=(w-1)**2/(w*w+2*w-1)
    S=2+2*Z; X=2*Z*C
    def threshold(p,d0=0):
        return 1-p*p/q*(1-d0)-(1-q)/(4*Z)*p/q*(4-(1+p)*S/(1-p))
    g=lambda p:threshold(p)/(1-p*p)
    u=minimize_scalar(g,bounds=(q,min(.99,1.5*r)),method='bounded',options={'xatol':1e-15})
    lmin=C*(1-q)-q
    sc=B*(1+r/q)-1;T=r*r/q*lmin
    D=q/(1-q)
    t=(T-q*C)/(1-sc)
    d=u.fun
    hs=lambda p:S/(4*Z)-(1-p)*((2+S/2-X)/(4*Z)-D*(1-d)/p)
    ls=lambda p:(1-p)*(2+X-S/2+4*Z*p*(1-q*d)/(1-q))/(4*Z)-p*S/(4*Z)
    assert abs(ls(u.x)-hs(u.x))<1e-6 and abs((1-r)*C-B*d-hs(r))<1e-6
    phi=r*r*lmin/D
    extra=max(0,sqrt(1-phi)-sqrt(1-d))**2/(1-q)
    print(*(round(xx,6) for xx in (w,t,g(q),g(r),u.x/r,d,t-d,sc*d+T-min(d+q*C,C-B*(1+q-d)),extra)))
if __name__=='__main__':
 for w in [2.9,3,3.1,3.3,3.5,4,5,6,7,10,15,20,40,50,100,200,1000]:
    stats(w)
