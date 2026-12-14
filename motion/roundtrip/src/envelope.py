"""Exact formulas for the conditional game. Floating evaluations only.
p: first-to-second transit time / dwell. q: reverse transit time / dwell.
Action branches: 0 = blind adjustment, 1 = wait for the response.
"""
import numpy as np


def directed(a,b,p,q=None,full=False):
    """A moves first. In the nontrivial game both radii exceed 0.5.
    For a or b <= .5 the overall optimal policy uses a simultaneous update.
    """
    if q is None:q=p
    a,b,p,q=np.broadcast_arrays(*[np.asarray(z,float) for z in (a,b,p,q)])
    assert np.all((p>=0)&(p<=1)&(q>=0)&(q<=1))
    assert np.all((a>=0)&(a<1)&(b>=0)&(b<1))
    inv=1/np.maximum(b,1.e-14)
    S=[(p,np.ones_like(p)), (np.ones_like(p), p+(1-p)*inv),(np.maximum(1,p+q),inv)]
    def pair(i,j):
        x,c=S[i];y,d=S[j]
        num=(1+a)*(1+x)*y-(1-a)*(1+y)*x
        den=(1+a)*c*y+(1-a)*d*x
        return np.divide(num,den,out=np.zeros_like(den),where=den>0)
    base=np.maximum(1.,pair(0,0))
    low=[pair(1,0),pair(2,0)];high=[pair(0,1),pair(0,2)]
    v=np.stack([np.maximum(np.maximum(base,pair(i+1,j+1)),np.maximum(low[i],high[j]))
         for i in (0,1) for j in (0,1)])
    ans=v.min(axis=0)
    if not full:return ans
    def lower(x,c):
        return (1+np.divide(1-ans*c,x,out=np.full_like(ans,-np.inf),where=x>0))/(1-a)
    def upper(x,c):
        return (1+np.divide(1+ans*c,x,out=np.full_like(ans,np.inf),where=x>0))/(1+a)
    rates=[lower(*s) for s in S]
    caps=[upper(*s) for s in S]
    lo=np.maximum(rates[0],np.minimum(*rates[1:]))
    hi=np.minimum(caps[0],np.maximum(*caps[1:]))
    u=np.clip(2,lo,hi)
    return ans,u,lo,hi,v.argmin(axis=0),v


def value(x,y,p,q=None,policy='adaptive'):
    """Min over orders, includes simultaneous fallback."""
    if q is None:q=p
    base=np.maximum(1.,2*np.minimum(x,y))
    if policy=='sim':return base
    def order(x,y,p,q):
        if policy=='adaptive':return directed(x,y,p,q)
        branches=directed(x,y,p,q,full=True)[-1]
        return {'blind':branches[0], 'wait':branches[3],
                'fixed':np.minimum(branches[0],branches[3])}[policy]
    return np.minimum(base,np.minimum(order(x,y,p,q),order(y,x,q,p)))


def costs(x,y,D):
    return (1+D)*x/(D*(1+x))+(1-D)*y/(D*(1-y))


def threshold(p,q=None):
    """Largest mass ratio retaining the single-hold limit, unconstrained amplitude."""
    if q is None:q=p
    f=min(p,q);s=max(1,p+q)
    if f==0:return 3+2*np.sqrt(2)
    return max(2+np.sqrt(3-2*f),1+(1+np.sqrt(1+2*s))/s)
