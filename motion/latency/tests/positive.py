"""Delay proportional to the dwell constraint. All communication is simulated in memory.
Run after relay.py. See notes/positive.md for timing and quantifiers.
"""
import json
from fractions import Fraction as F
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import linprog, minimize_scalar
from relay import game,corners


def lag_weight(r,s,t):
    return t*(3*r-1-(1-r)/s)/(1+r+t*(3*r-1))


def plateau():
    # Rational subdivision at L=10. Prove the delay term <= lambda_relay at t=1/2.
    # Monotonicity of numerator and denominator allows independent interval endpoints.
    D=F(9,11)
    lam=(2*D*D-1)/(4*D*D)
    assert 2*D*D+2*D<=3
    cost=lambda x,y: (1+D)*x/(D*(1+x))+(1-D)*y/(D*(1-y))
    q=[(F(1,2),D,F(1,2),D,0)]
    leaves=level=0
    upper=F(0)
    while q:
        a,b,c,d,n=q.pop()
        bound=lag_weight(min(b,d),max(b,d),F(1,2))/cost(a,c)
        if bound<=lam:
            leaves+=1;level=max(level,n);upper=max(upper,bound)
            continue
        assert n<30
        e=(a+b)/2;g=(c+d)/2
        q.extend((x,X,y,Y,n+1) for x,X in [(a,e),(e,b)] for y,Y in [(c,g),(g,d)])
    obj=dict(leaves=leaves,depth=level,upper=str(upper),lambda0=str(lam),H=str((1-lam)/2))
    Path('results/plateau.json').write_text(json.dumps(obj,indent=2)+'\n')
    print('rational cover',obj)


def value(x,y,t):
    r=min(x,y);s=max(x,y)
    return max(1.,2*x*y,1/(1-lag_weight(r,s,t)) if r>.5 else 1.)


def corner_lp(x,y,t1,t2):
    # First action after t1, successor can use the first plant's revealed
    # gain at t2. Unknowns are bound and three raw slope adjustments.
    M=[];v=[]
    for i,a in enumerate([1-x,1+x]):
        for b in [1-y,1+y]:
            for p in [t1,t2,2.]:
                row=np.zeros(4);row[1]=a*(p-t1);row[2+i]=-b*max(0,p-t2)
                for sign in [-1,1]:
                    w=sign*row;w[0]=-1
                    M.append(w);v.append(-p*sign)
    ans=linprog([1,0,0,0],A_ub=M,b_ub=v,bounds=[(None,None)]*4,method='highs')
    assert ans.success
    return ans.fun


def verify():
    rng=np.random.default_rng(45102)
    pairs=np.r_[rng.uniform(0,.999,(88,2)),[(d,d) for d in
              (.5,.55,.577,.578,1/np.sqrt(3),.6,.7,1/np.sqrt(2),.8,9/11,.95)]]
    rows=[]
    for t in [0.,.01,.1,.31,.49]:
        for x,y in pairs:
            ref=value(x,y,t)
            ans=[corner_lp(a,b,1.,1.+t) for a,b in ((x,y),(y,x))]
            alt=corner_lp(x,y,1.+.1*(1-t),1.+t+.35*(1-t))
            rows.append([x,y,t,ref,*ans,alt,abs(min(ans)-ref)])
            assert alt>=ref-2.e-7 and rows[-1][-1]<2.e-7
    df=pd.DataFrame(rows,columns=['d1','d2','delay','formula','Afirst','Bfirst','later','error'])
    df.to_csv('results/positive_lp.csv',index=False)
    print('LPs',len(df)*3,'max error',df.error.max())


def worst(D,t,r):
    # At fixed r (the smaller conditional radius) the larger s can be
    # optimized in closed form. Candidate where r is the upper tail is
    # dominated by increasing that radius until the two are equal.
    a=(1+D)/D;b=(1-D)*r/(D*(1-r))
    C=(3*r-1)*a-(1-r)*(a+b);B=(1-r)*(a+b);E=(1-r)*b
    s=np.clip((B+np.sqrt(B*B+np.maximum(0,C)*E))/np.maximum(C,1e-14),r,D)
    return lag_weight(r,s,t)/(a*s/(1+s)+b),s


def opt(L,t):
    H=game(L,'seq')[0]
    D=(L-1)/(L+1)
    if D<=1/np.sqrt(3) or t==0:return H,0.,D,D
    grid=np.linspace(.5,D,401)
    y,_=worst(D,t,grid);j=y.argmax()
    a,b=grid[max(j-1,0)],grid[min(j+1,400)]
    loc=minimize_scalar(lambda r:-worst(D,t,r)[0],bounds=(a,b),method='bounded',
                        options={'xatol':1.e-13}).x
    v,r=max((worst(D,t,r)[0],r) for r in (a,loc,b))
    return min((1-v)/2,H),v,r,worst(D,t,r)[1]


def curves():
    rows=[]
    from phase import optimal
    for L in sorted(set([*np.linspace(2.,16.,141),2+np.sqrt(3),3+2*np.sqrt(2),20.,50.,100.])):
        sim=game(L,'sim')[0];zero=game(L,'seq')[0];silent=optimal(L)[0]
        for t in (0.,.01,.1,.25,.4,.49):
            h,v,r,s=opt(L,t)
            assert sim-1e-9<=h<=zero+1e-9
            rows.append([L,t,silent,sim,zero,h,v,r,s])
    df=pd.DataFrame(rows,columns=['L','delay','silent','sync','zero','H','weight','r','s'])
    df.to_csv('results/positive.csv',index=False)
    print(df.query("L in [4,6,8,10] and delay in [0,.1,.49]").to_string(index=False))


def experiment():
    raw={};rows=[]
    eps=1.e-5;nu=1.e-11;zeta=.004
    safe=lambda w:np.where(w>=0,np.maximum(w,zeta),np.minimum(w,-zeta))
    # Same underlying draws as relay.py, including its four active pairs.
    # Cases at positions 5:9 are additional corners for the positive-delay game.
    with np.load('results/relay.npz') as tape:
        for m,L in enumerate([4,6,10,20]):
            original=tape['case%02d'%(8*m+6)]
            D=(L-1)/(L+1);l=1/L
            for t in [.01,.1,.25,.4,.49]:
                ratio,weight,r,s=opt(L,t)
                if weight<=1-2*ratio+1e-10:
                    _,_,A,B=game(L,'seq')
                else:
                    A=(1+D)*s/(D*(1+s));B=(1-D)*r/(D*(1-r))
                z=.5/ratio-1;p=z/D;u=2*z/(1-l)
                k,b=original[:2].copy()
                x=np.array([p+1+z-2*z*A,p-1-z+2*z*B])
                from itertools import product
                for j,v in enumerate(product(*zip(*corners(L,u,x))),5):
                    k[j]=v;b[j]=u*k[j]-x
                assert np.max(abs(b))<=1+1e-12
                b=b.clip(-1,1)
                errors=original[4:11]
                for scale in (.98,1.005):
                    h=ratio*eps*scale;g=.004;shift=t+g
                    assert 2*shift<1 and t<.5
                    a=k*u-b
                    V=h*a
                    # Both deliver normalized slope measured at t=h/2.
                    ahat=(a+errors[0]*2/h).clip(l*u-1,u+1)
                    lo,hi=corners(L,u,ahat)
                    d=(hi-lo)/(hi+lo)
                    j=d.argmin(1);i=np.arange(len(k));a0=i,j;a1=i,1-j
                    xh=ahat[a0]-ahat[a1]
                    r=d[a0];s=d[a1]
                    # The first actuator uses an optional excess over the two-step correction.
                    boost=np.maximum(0.,1+shift*(2*r-1)-2*r*s)/(s*(1+r)+shift*(1-r))
                    coef=2+np.where(r>.5,boost,0.)
                    w=np.zeros_like(k)
                    w[a0]=safe(-2*coef*xh/(lo+hi)[a0])
                    # Estimate change of slope before the first packet leaves at 1+g.
                    s1=a+k*w
                    message1=s1[a0]+(errors[2][a0]-errors[1][a0])/(g*h)
                    W=V+s1*h*shift
                    residual=2*xh+message1-ahat[a0]
                    w[a1]=safe(2*residual/((1-shift)*(lo+hi)[a1]))
                    s2=a+k*w
                    # Now send the second actuator's new slope. Available at 1+2*shift.
                    message2=s2[a1]+(errors[4][a1]-errors[3][a1])/(g*h)
                    X=W+s2*h*(1-shift)
                    kh=np.zeros_like(k)
                    kh[a0]=(((X+errors[5]-V-errors[1])[a0]/h-ahat[a0])/w[a0]).clip(l,1)
                    equal=u+(message2-ahat[a0])/kh[a0]
                    s3=s2.copy()
                    s3[a0]=a[a0]+k[a0]*(equal-u)
                    Y=X+h*s3
                    kh[a1]=(((Y+errors[6]-W-errors[3])[a1]/((2-shift)*h)-ahat[a1])/w[a1]).clip(l,1)
                    reset=u-((Y+errors[6])/h+ahat)/kh
                    Z=Y+h*(a+k*(reset-u))
                    signals=np.stack([V,W,X,Y,Z])
                    peak=np.ptp(signals,axis=2)/eps
                    force=max(abs(u),abs(u+w).max(),abs(equal).max(),abs(reset).max())
                    record=dict(L=L,lag=t,scale=scale,h_over_eps=h/eps,ok=int(sum(peak.max(0)<=1)),
                         worst=peak.max(),first=peak[0].max(),between=peak[1].max(),two=peak[2].max(),
                         three=peak[3].max(),reset=peak[4].max(),torque=force)
                    key='case%02d'%len(rows)
                    raw[key]=np.concatenate([np.stack([k,b,w,kh,reset]),errors,signals,
                             np.stack([np.stack([equal,j],1),np.stack([message1,message2],1)])])
                    rows.append(record)
                    print('trial',key,record,flush=True)
    frame=pd.DataFrame(rows)
    frame.to_csv('results/positive_cases.csv',index=False)
    np.savez_compressed('results/positive_raw.npz',**raw)
    print(frame.query('L==10').to_string(index=False))
    assert (frame.query('scale<1').ok==256).all()
    assert (frame.query('scale>1').ok<256).all()


if __name__=='__main__':
    plateau();verify();curves();experiment()
