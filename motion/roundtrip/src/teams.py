"""Team-size bound and a deterministic online adversary for the timing-bin game."""
import numpy as np

def silent(L):
    if L<=3:return .5
    if L<=5:return (3*L-1)/(8*(L-1))
    return .5-.25*(1-1/np.sqrt(L-1))**2

def star(L):
    assert L>3
    x=(L-1)/(L+1)
    B=1. if L<=5 else 1/(np.sqrt(L-1)-1)
    y=x*B/(1-x+x*B)
    c=4*x*y/(x+y)
    z=(c-1)/(1+c*B)
    return x,y,B,c,z

def witness(L,M,u):
    """Assign the first responses; return normalized low and high inverse masses."""
    x,y,B,c,_=star(L)
    u=np.array(u,dtype=float)
    m=len(u)
    assert m>=2*M+1
    if (u>=0).sum()<M:u=-u
    u=np.sort(u)[::-1]
    l=1/L
    p=(1+l)*u/2;z=abs(u)*(1-l)/2
    assert z.max()<1
    sign=np.arange(m)<M
    center=np.where(sign,1.,-1.)
    alpha=p+center*(1-z)
    alpha=np.where((u>=0)&(~sign),p-1-z*(1-2*B),alpha)
    ref=np.where(sign,x,y)
    lo=np.full(m,l);hi=lo*(1+ref)/(1-ref)
    assert np.max(hi)<=1+1.e-12 and np.min(hi)>=l
    assert max(np.max(abs(k*u-alpha)) for k in [lo,hi])<1+1e-10
    assert alpha[sign].min()-alpha[~sign].max()>=2*(1-z.max()*B)-1e-12
    return u,alpha,lo,hi

def orient(i,j,sign,alpha,cmd,lo,hi):
    """Order which arm gets the lower endpoint, see (X3)."""
    l,r=lo[i],hi[i]
    assert l==lo[j] and r==hi[j]
    p,q=2*sign*alpha[i],2*sign*alpha[j]
    m=min(p,q)
    # Choose the larger of the two orientation scores.
    if (r+l)*(p-q)+2*l*r*sign*(cmd[i]-cmd[j])<0:i,j=j,i
    left=sign*(2*alpha[i]+l*cmd[i])
    right=sign*(2*alpha[j]+r*cmd[j])
    assert (r*left-l*right)/(r-l)>=m-1.e-9
    return i,j

def adversary(L,M,u,decision):
    """At bin j, decision gets all prior endpoint gains, none from the current bin.
    The effective increments already include their remaining times to 2h."""
    u,alpha,lo,hi=witness(L,M,u)
    k=np.full_like(u,np.nan);w=k.copy()
    bins=np.zeros_like(u,dtype=int)
    role=np.zeros_like(bins)
    x,y,B,c,z=star(L)
    for j in range(1,M+1):
        ids,cmd=decision(j,k.copy(),u.copy(),alpha.copy(),lo.copy(),hi.copy())
        assert len(ids)==len(set(ids)) and np.isnan(k[ids]).all()
        w[ids]=cmd;bins[ids]=j
        neg=ids[ids>=M];pos=ids[ids<M]
        k[ids]=lo[ids]
        for group,s,idx in [(neg,-1,2),(pos,1,1)]:
            if len(group)>=2 and not (role==idx).any():
                a,b=group[:2]
                a,b=orient(a,b,s,alpha,w,lo,hi)
                role[[a,b]]=idx
                k[a]=lo[a];k[b]=hi[b]
        if j==M and not (role==1).any():
            assert (role==2).sum()==2 and len(pos)==1
            p=pos[0];neg_ids=role==2
            vn=2*alpha[neg_ids]+k[neg_ids]*w[neg_ids]
            target=vn.mean()
            if abs(2*alpha[p]+hi[p]*w[p]-target)>abs(2*alpha[p]+lo[p]*w[p]-target):
                k[p]=hi[p]
            role[p]=3
    assert np.isfinite(k).all()
    v=2*alpha+k*w
    zmax=abs(u).max()*(1-1/L)/2
    bound=c*2*(1-zmax*B)
    assert np.ptp(v)>=bound-1.e-9
    return np.stack([u,alpha,lo,hi,w,k,bins,role,v]),bound
