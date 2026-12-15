"""Independent four-corner robust LPs and finite, positive-lag two-arm tests.
No communication interface is used. All trial variables are in memory.
"""
import numpy as np
from scipy.optimize import linprog, minimize_scalar
import pandas as pd

from phase import optimal
from itertools import product


def game(L,mode):
    D=(L-1)/(L+1)
    if mode=='sim':
        if D<=.5:return .5,0.,1.,1.
        v=lambda x:D*(2*x-1)*(1-x*x)/(4*x*x*(1-D*x))
        opt=minimize_scalar(lambda x:-v(x),bounds=(.5,D),method='bounded',options={'xatol':1.e-13})
        d=D if v(D)>=-opt.fun else opt.x
        lam=v(d)
        A=(1+D)*d/(D*(1+d));B=(1-D)*d/(D*(1-d))
    elif mode=='seq':
        if 2*D*D<=1:return .5,0.,1.,1.
        z=(2*D*D-1)/2 if 2*D*D+2*D<=3 else (np.sqrt(1-2*D+2*D*D)-np.sqrt(1-D))**2
        lam=z/(2*D*D)
        A=1.;B=min(1.,np.sqrt((1-D)/z))
    else:raise ValueError(mode)
    assert A+B>1 and lam<.5
    return (1-lam)/2,2*lam/((1-lam)*(1-1/L)),A,B

def corners(L,u,s):
    l=1./L;s=np.asarray(s)
    if u<=1.e-15:return np.full_like(s,l),np.ones_like(s)
    return ((s-1)/u).clip(l,1),((s+1)/u).clip(l,1)
def solve(x,a,b,seq):
    # Independent variables for the two possible values observed after actuation.
    n=4 if seq else 3
    M=[];rhs=[]
    for i,j,sign in product([0,1],[0,1],[-1,1]):
        row=np.zeros(n);row[0]=-1;row[1]=sign*a[i]
        row[2+i if seq else 2]=-sign*b[j]
        M.append(row);rhs.append(-sign*x)
    opt=linprog([1]+[0]*(n-1),A_ub=M,b_ub=rhs,bounds=[(None,None)]*n,method='highs')
    assert opt.success
    return opt.fun
def mesh(L,u,mode):
    p=u*(1+1/L)/2;z=u*(1-1/L)/2
    pos=np.linspace(1-z,1+z,351)+p
    neg=-np.linspace(1-z,1+z,351)+p
    l,r=corners(L,u,pos);s,t=corners(L,u,neg)
    # Reachable signed error at 2h by pair of intervals. Independently validated by LP.
    v=(r-l)/(r+l);w=(t-s)/(t+s)
    d=v[:,None]*w if mode=='seq' else np.minimum(v[:,None],w)
    coarse=max(1+z,((pos[:,None]-neg)*d).max())
    if mode!='sim' or u<=1.e-15:return coarse
    # Also resolve the ridge where interval widths tie. The Cartesian grid
    # can converge only linearly across that corner of the objective.
    pos=np.linspace(1-z,1+z,3001)+p
    l,r=corners(L,u,pos)
    v=(r-l)/(r+l)
    low=np.full_like(v,1-z);high=np.full_like(v,1+z)
    for _ in range(45):
        neg=p-(low+high)/2
        s,t=corners(L,u,neg)
        w=(t-s)/(t+s)
        low,high=np.where(w>v,p-neg,low),np.where(w>v,high,p-neg)
    return max(coarse,((pos-neg)*np.minimum(v,w)).max())
def checks():
    rows=[];rng=np.random.default_rng(45101)
    for L in [2,3,4,5,6,7,8,10,11,12,20,50,100]:
        D=(L-1)/(L+1)
        r,_,_=optimal(L)
        for mode in ('sim','seq'):
            ratio,u,A,B=game(L,mode)
            assert ratio>=r-1.e-10
            z=u*(1-1/L)/2;p=u*(1+1/L)/2
            diffs=[]
            for i in range(21):
                if i:x,y=rng.uniform(-1-z,1+z,size=2)+p
                else:x,y=p+1+z-2*z*A,p-1-z+2*z*B
                a=corners(L,u,x);b=corners(L,u,y)
                d1=(a[1]-a[0])/sum(a);d2=(b[1]-b[0])/sum(b)
                ref=2*abs(x-y)*(d1*d2 if mode=='seq' else min(d1,d2))
                err=solve(2*(x-y),a,b,mode=='seq')
                diffs.append(abs(err-ref))
                if not i:assert abs(max(2+2*z,err)-1/ratio)<1e-7
            opt=minimize_scalar(lambda x:mesh(L,x,mode),bounds=(0,2/(1-1/L)),method='bounded',
                    options={'xatol':1.e-9})
            assert opt.success
            val=.5/min(opt.fun,mesh(L,0.,mode))
            assert abs(val-ratio)<1.e-5 and max(diffs)<1.e-6,(L,mode,val,ratio,max(diffs))
            rows.append(dict(L=L,mode=mode,u=u,hold=ratio,mesh=val,lp_delta=max(diffs),silent=r))
    df=pd.DataFrame(rows);df.to_csv('results/relay_lp.csv',index=False)
    print('four-corner LPs',len(df)*21,'maximum discrepancy',df.lp_delta.max())
    print(df[df.L.isin([4,6,10,20,100])].to_string(index=False))
def finite(L,mode,delay,scale):
    ratio,u,A,B=game(L,mode)
    l=1/L;eps=1.e-5;nu=1.e-11;h=scale*ratio*eps
    rng=np.random.default_rng(510400+L)
    k=rng.uniform(l,1,(256,2));b=rng.uniform(-1,1,(256,2))
    k[0]=[1,l];b[0]=[-1,1]
    # Add four extreme conditional mass pairs corresponding to the active pair.
    z=u*(1-l)/2;p=u*(1+l)/2
    x=np.array([p+1+z-2*z*A,p-1-z+2*z*B])
    for j,v in enumerate(product(*zip(*corners(L,u,x))),1):
        k[j]=v;b[j]=u*k[j]-x
    assert np.max(abs(b))<=1+1.e-10
    b=b.clip(-1,1)
    raw_noise=rng.uniform(-nu,nu,(7,256,2))
    s=u*k-b;v=s*h
    slope=(v*.5+raw_noise[0])/(h/2)
    slope=slope.clip(l*u-1,u+1)
    lo,hi=corners(L,u,slope)
    d=(hi-lo)/(hi+lo)
    a=2*(slope[:,0]-slope[:,1])
    safe=lambda w:np.where(w>=0,np.maximum(w,.002),np.minimum(w,-.002))
    if mode=='sim':
        shift=0.
        first=d[:,0]<=d[:,1]
        wa=safe(np.where(first,-2*a/(lo[:,0]+hi[:,0]),0.))
        wb=safe(np.where(first,0.,2*a/(lo[:,1]+hi[:,1])))
    else:
        shift=h*delay
        wa=safe(-2*a/(lo[:,0]+hi[:,0]))
        # A holds, then sends its velocity at h and h+shift/2.
        # Give the in-memory link the remaining shift/2 to deliver.
        obs0=v[:,0]+raw_noise[1,:,0]
        obs1=v[:,0]+(s[:,0]+k[:,0]*wa)*shift/2+raw_noise[2,:,0]
        residual=a+(obs1-obs0)/(shift/2)-slope[:,0]
        wb=safe(2*residual/(lo[:,1]+hi[:,1]))
    w=np.stack([wa,wb],1)
    middle=v+s*shift;middle[:,0]+=shift*k[:,0]*wa
    post=s+k*w
    final=middle+h*post
    kh=(((final+raw_noise[3]-middle-raw_noise[4])/h-slope)/w).clip(l,1.)
    bh=(kh*u-slope).clip(-1,1)
    reset=(bh-(final+raw_noise[5])/h)/kh
    last=final+(k*reset-b)*h
    allv=np.stack([v,middle,final,last])
    peak=np.ptp(allv,axis=2).max(0)/eps
    if scale>1:assert peak.max()>1
    if scale<1 and delay<=.003:assert peak.max()<1
    return dict(L=L,mode=mode,delay=delay,scale=scale,hold=h/eps,ok=(peak<=1).sum(),
                worst=peak.max(),reset=np.ptp(last,axis=1).max()/eps),np.concatenate(
                [np.stack([k,b,w,reset]),raw_noise,allv])
def main():
    checks();rows=[];payload={}
    for L in (4,6,10,20):
        for mode,delay in [('sim',0.),('seq',.003),('seq',.01),('seq',.1)]:
            for s in (.98,1.005):
                row,z=finite(L,mode,delay,s)
                payload['case%02d'%len(rows)]=z;rows.append(row)
    pd.DataFrame(rows).to_csv('results/relay.csv',index=False)
    np.savez_compressed('results/relay.npz',**payload)
    print(pd.DataFrame(rows).query('L==10').to_string(index=False))
if __name__=='__main__':main()
