"""Coupled EL verification for N2. All time and speed coordinates normalized.
Use mpmath for independent checks since n approaches the binary64 unit roundoff.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from itertools import product
import json
r=np.longdouble
assert np.finfo(r).eps < 1.e-18
rho=r('1e-7');e=r('1e-5');n=r('1e-15');h=r('1e-8');q=r('.999')
U=r('.5');c0=r('.004')
def mv(A,x):return np.sum(A*x[...,None,:],axis=-1)
def solve2(A,y):
    return mv(inv2(A),y)
def inv2(A):
    a,c=A[...,0,0],A[...,0,1];d,b=A[...,1,0],A[...,1,1]
    return np.stack([b,-c,-d,a],axis=-1).reshape(A.shape)/(a*b-c*d)[...,None,None]
def dyn(X,P,u,rho=rho):
    x,y,v,w=np.moveaxis(X,-1,0)
    a,b,c,f,g=np.moveaxis(P,-1,0)
    x=rho**2*x;y=rho**2*y
    d=c*np.cos(x-y);s=c*np.sin(x-y)*rho**2
    j=u[...,0]-f*np.cos(x)-s*w*w;k=u[...,1]-g*np.cos(y)+s*v*v
    return np.stack([v,w,(b*j-d*k)/(a*b-d*d),(a*k-d*j)/(a*b-d*d)],-1)
def data(case,seeds):
    roots=[[.9,.01,.00395,-.4,-.1],[1.,.02,.00405,.4,.1]]
    followers=[[.1,.01,.00395,-.1,-.1],[.2,.02,.00405,.1,.1]]
    lo,hi=np.array([roots]+[followers]*4).transpose(1,0,2).astype(str).astype(r)
    uni=[];noise=[]
    for seed in seeds:
        gen=np.random.default_rng(seed)
        uni.append(gen.uniform(size=lo.shape))
        noise.append(gen.uniform(-1,1,size=(7,5,2)))
    P=lo+(hi-lo)*np.asarray(uni,dtype=r)
    err=n*np.array(noise,dtype=r)
    if case=='corners':
        P=np.where(np.asarray(uni)<.5,lo,hi)
        err=n*np.sign(err)
    elif case in ('negative','positive'):
        P[:]=(lo+hi)/2;err.fill(0)
        P[:,0,0]=r('.999999');P[:,0,2]=r('.0040499')
        P[:,0,3]=r('.2') if case=='positive' else r('-.2')
        err[:,4:,0,:]=n*np.array(list(product((-1,1),repeat=6))).reshape(-1,3,2)
    return P,err

def run(P,noise,method,sub=2):
    count=len(P)
    x=np.zeros(P.shape[:2]+(4,),dtype=r)
    t=r(0);trace=[];cum=np.zeros_like(x[...,:2]);peak=np.zeros((count,3),dtype=r)
    def hold(U,end):
        nonlocal x,t,cum
        U=np.broadcast_to(U,cum.shape)
        dt=np.broadcast_to(end,(count,1,1))-t
        assert np.min(dt)>0
        delta=dt/sub
        for _ in range(sub):
            k1=dyn(x,P,U)
            k2=dyn(x+delta*k1/2,P,U)
            k3=dyn(x+delta*k2/2,P,U)
            k4=dyn(x+delta*k3,P,U)
            x+=delta/6*(k1+2*k2+2*k3+k4)
            peak[:,0]=np.maximum(peak[:,0],np.max(np.ptp(x[...,2:],axis=1),1)/e)
            peak[:,1]=np.maximum(peak[:,1],np.max(abs(x[...,2:]),(1,2)))
        peak[:,2]=np.maximum(peak[:,2],np.max(abs(U),(1,2))/.5)
        cum=cum+dt*U;t=np.broadcast_to(end,(count,1,1))
        obs=x[...,2:]+noise[:,len(trace)]
        trace.append((t,U,x.copy(),obs,cum))
        return obs
    u0=np.array([U,U])
    y1=hold(u0,h)
    y2=hold([-U,U],2*h)
    y3=hold([U,-U],3*h)
    B=np.stack([2*y1-y2,y1+y2-y3],-1)/h
    Mh=inv2(B)
    Fh=u0-mv(Mh,y1/h)
    def write(y,z,end):
        target=np.empty_like(cum);target[...,0]=q*y-c0*z;target[...,1]=z
        hold(Fh+mv(Mh,target),end)
    p=r('.1') if method in ('joint','prefix') else r(0)
    level=r('.08749757923536161') if method in ('joint','threshold') else r(0)
    write(p,1,r('.2'));write(p,-1,r('.4'))
    bit=-Fh[:,0,0:1]<=level
    direction=np.where(bit,r(1),r(-1))
    mid=(level-direction*r('.4'))/2;radius=r('.3')-direction*level/2
    if method=='joint':
        cut=np.where(bit,r('.41421356237309503'),r('.4942316059396541'))
    else:
        cut=np.sqrt(2*(1-r('.4')*(abs(p-mid)-radius)/(2*radius)))-1
    write(mid+direction*radius,0,cut[...,None])
    write(mid-direction*radius,0,r(1))
    # Three cumulative equations per row, at 0.2, the post-bit turn, and 1.
    T,A,X,Y,C=map(np.array,zip(*trace))
    J=[3,5,6];R=Y[J]
    Z=np.concatenate([R,np.broadcast_to(T[J],R.shape[:-1]+(1,))],-1)
    cross=np.stack([np.cross(Z[1],Z[2]),np.cross(Z[2],Z[0]),np.cross(Z[0],Z[1])])
    det=(Z[0]*cross[0]).sum(-1)
    H=np.sum(cross[...,None,:]*C[J,...,None],axis=0)/det[...,None,None]
    fitted=np.stack([H[...,0,0],H[...,1,1],H[...,1,0],H[...,0,2],H[...,1,2]],-1)
    err=abs(fitted-P)/n
    df=pd.DataFrame(dict(scaled=err.max((1,2)),other=err[...,1:].max((1,2)),v=peak[:,0],
        absolute=peak[:,1],torque=peak[:,2],bit=bit[:,0].astype(int)),dtype=float)
    assert np.max(peak)<=1
    if method=='joint':
        bounds=json.loads(Path('results/coupled_bound.json').read_text())
        print('extended precision maxima minus exact-arithmetic bounds',err.max((0,1))-np.array(bounds['coordinate_upper']),flush=True)
        assert df.v.max()<bounds['pair']
    return df,dict(plant=P,times=T,command=A,state=X,obs=Y,impulse=C,fit=fitted,noise=noise)
def main():
    all_d=[];j=0
    for case,ns in [('uniform',256),('corners',64),('positive',64),('negative',64)]:
        seeds=np.arange(3713000,3713000+ns)
        P,z=data(case,seeds)
        for name in ('centered','joint','prefix','threshold'):
            d,tape=run(P,z,name)
            d['case']=case;d['method']=name;d['id']=j
            d['index']=seeds if case in ('uniform','corners') else np.arange(ns)
            all_d.append(d)
            # ASCII preservation for extended precision (no arbitrary padding bits).
            np.savez_compressed('results/joint_%02d.npz'%j,
                    **{k:np.asarray(v,dtype=r).astype('U36') for k,v in tape.items()})
            j+=1
    table=pd.concat(all_d,ignore_index=True);table.to_csv('results/joint.csv',index=False)
    print(table.groupby(['case','method']).agg(avg=('scaled','mean'),sd=('scaled','std'),
                worst=('scaled','max'),other=('other','max'),pair=('v','max')).to_string())
if __name__=='__main__':main()
