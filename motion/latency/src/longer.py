"""Thirteen local writes per two-joint plant. One fixed binary broadcast.
The estimator uses measured velocities, exact timing and local torques only.
"""
from joints import np,pd,r,U,c0,q,data,dyn,Path,json,mv
from itertools import product
rho0=r('.01');e=r('1e-5');n0=r('1e-10');h0=r('2.5e-8')
H=r('.000013');B=r('.00036');d1=r('.06');d2=r('.094')
def fit(Z,Y):
    # Z in shape 3 x trials x arms x 3, Cramer cofactors, extended precision
    cof=np.stack([np.cross(Z[1],Z[2]),np.cross(Z[2],Z[0]),np.cross(Z[0],Z[1])])
    det=(Z[0]*cof[0]).sum(-1)
    return (cof[...,None,:]*Y[...,None]).sum(0)/det[...,None,None]

def integrate(times,signals,torques,rho,at=(9,11,12)):
    """Correct the two cumulative regressor rows using a common interpolated path."""
    last=0;I=0;Q=0;prev=np.zeros_like(signals[0]);P=0;C=0;L=0
    roots=[(r(1)+j*np.sqrt(r('.6')))/2 for j in [-1,0,1]]
    coeff=[r(5)/18,r(8)/18,r(5)/18]
    out=[]
    for j,(t,y,tau) in enumerate(zip(times,signals,torques)):
        dt=t-last
        for frac,w in zip(roots,coeff):
            x=prev+frac*(y-prev)
            z=Q+dt*frac*(x+prev)/2
            C=C+dt*w*(z[...,0:1]-z[...,1:2])*x[...,0:1]*x[...,1:2]
            L=L-w*dt*z*z/2
        Q=Q+dt*(prev+y)/2
        I=I+dt*tau
        if j in at:
            endpoint=-(Q[...,0:1]-Q[...,1:2])**2*y[...,::-1]/2
            corr=endpoint+C*np.array([1,-1])
            Z=np.concatenate([y,np.broadcast_to(t,y.shape[:-1]+(1,))],-1)
            Z1=Z.copy();Z2=Z.copy()
            Z1[...,1]+=rho**4*corr[...,0];Z2[...,0]+=rho**4*corr[...,1]
            Z1[...,2]+=rho**4*L[...,0];Z2[...,2]+=rho**4*L[...,1]
            out.append((Z,Z1,Z2,I))
        prev=y;last=t
    Z,Z1,Z2,imp=map(np.asarray,zip(*out))
    def unpack(M):return np.stack([M[...,0,0],M[...,1,1],M[...,1,0],M[...,0,2],M[...,1,2]],-1)
    J1=fit(Z1,imp);J2=fit(Z2,imp)
    return unpack(np.stack([J1[...,0,:],J2[...,1,:]],axis=-2)),unpack(fit(Z,imp))
def generate(seeds,case):
    src='corners' if case in ('corners','alt') else case
    P,_=data(src,seeds)
    Y=np.array([np.random.default_rng(seed+77176).uniform(-1,1,(13,5,2)) for seed in seeds],dtype=r).transpose(1,0,2,3)
    if case=='corners':Y=np.sign(Y)
    if case=='alt':Y=np.sign(Y[:1])*(-1)**np.arange(13)[:,None,None,None]
    if case in ('negative','positive'):
        Y.fill(0.)
        Y[[9,11,12],:,0,:]=np.array(list(product([-1,1],repeat=6))).reshape(-1,3,2).transpose(1,0,2)
    if case=='clean':Y.fill(0.)
    return P,Y
def compute(P,errors,method='joint',rho=rho0,h=h0,n=n0,sub=4,skip=0,adaptive=False):
    count=len(P);X=np.zeros(P.shape[:2]+(4,),dtype=r);Y=X[...,2:].copy()
    t=r(0);trace=[];peak=np.zeros((count,3),dtype=r)
    def hold(u,end):
        nonlocal X,Y,t
        oldY=Y;dt=end-t
        assert np.min(dt)>0
        t=np.broadcast_to(end,(count,1,1)).copy()
        u=np.broadcast_to(u,Y.shape)
        delta=dt/sub
        for j in range(sub):
            m1=dyn(X,P,u,rho);m2=dyn(X+delta*m1/2,P,u,rho)
            m3=dyn(X+delta*m2/2,P,u,rho);m4=dyn(X+delta*m3,P,u,rho)
            X=X+delta/6*(m1+2*m2+2*m3+m4)
            peak[:,0]=np.maximum(peak[:,0],np.max(np.ptp(X[...,2:],axis=1),1)/e)
            peak[:,1]=np.maximum(peak[:,1],np.max(abs(X[...,2:]),(1,2)))
        Y=X[...,2:]+n*errors[len(trace)]
        peak[:,2]=np.maximum(peak[:,2],np.max(abs(u),(1,2))/U)
        trace.append((t,u,X,Y,peak.copy()))
        return np.concatenate([(Y-oldY)/dt,np.ones_like(Y[...,:1])],-1)
    def calibrate(length,targets,model=None):
        V=[];u=[]
        for z in targets:
            force=np.array(z,dtype=r) if model is None else mv(model,np.array([*z,1]))
            V.append(hold(force,t+length));u.append(trace[-1][1])
        return fit(np.array(V),np.array(u))
    def tri(d):return [(d,1),(d,-1),(-d,0)]
    if adaptive:
        V0=hold(np.array([r(0),r(0)]),h)
        s=V0[...,1]
        b=-r('.0165')*s-r('.02')*np.where(s>=0,1,-1)
        def action(w):return np.stack([np.full_like(b,w),b],-1)
        V1=hold(action(.25),2*h)
        V2=hold(action(-.25),3*h)
        M0=fit(np.array([V0,V1,V2]),np.array([row[1] for row in trace]))
    else:M0=calibrate(h,[[U,U],[-U,U],[U,-U]])
    M1=calibrate(H,tri(d1),M0)
    M2=calibrate(B,tri(d2),M1)
    M=[M2,M1,M0][skip]
    p=r('.1') if method in ('joint','prefix') else r(0)
    level=r('.08749757923536161') if method in ('joint','threshold') else r(0)
    shift=q*p*t-(d1*H+d2*B)
    def write(a,b,end):
        z=np.ones_like(Y)
        z[...,0]=a;z[...,1]=b
        hold(mv(M,np.concatenate([z,np.ones_like(Y[...,:1])],axis=-1)),end)
    T=r('.2');Vgoal=np.array([q*p*T-c0*T,T])-np.stack([shift[:,0,0],0*shift[:,0,0]],-1)[:,None,:]
    vec=(Vgoal-Y)/(T-t)
    write(vec[...,0],vec[...,1],T)
    write(q*p+c0,-1,r('.4'))
    left=-M[:,0,0,2:3]<=level
    s=np.where(left,r(1),r(-1))
    mid=(level-s*r('.4'))/2;rad=r('.3')-s*level/2
    switch=np.sqrt(2*(1-r('.4')*(abs(p-mid)-rad)/(2*rad)))-1
    if method=='joint':
        switch=np.where(left,r('.41421356237309503'),r('.4942316059396541'))
    write(q*(mid+s*rad),0,switch[...,None]);write(q*(mid-s*rad),0,r(1))
    times,u,state,obs,summary=map(np.array,zip(*trace))
    estimated,plain=integrate(times,obs,u,rho)
    err=abs(estimated-P)/n
    df=pd.DataFrame(dict(scaled=err.max((1,2)),uncorrected=(abs(plain-P)/n).max((1,2)),
        v=peak[:,0],absolute=peak[:,1],tau=peak[:,2],bit=left[:,0].astype(int),
        cal1=summary[2,:,0],cal2=summary[5,:,0],cal3=summary[8,:,0],other=err[...,1:].max((1,2))),
        dtype=float)
    df['ok']=np.max(peak,1)<=1
    return df,dict(times=times,command=u,state=state,obs=obs,plant=P,noise=n*errors,
                   fit=estimated,frozen=plain,peak=summary)
def main():
    proof=json.loads(Path('results/millisecond.json').read_text())
    jobs=[]
    for case,ns in [('uniform',256),('corners',64),('alt',64),('positive',64),('negative',64),('clean',32)]:
        for method in ('joint','centered'):jobs.append((case,ns,dict(method=method)))
    for m in ['threshold','prefix']:jobs.append(('uniform',128,dict(method=m)))
    for kw in [dict(skip=1),dict(skip=2),dict(sub=16),dict(rho=r('.02')),dict(rho=r('.05')),
               dict(n=n0*10),dict(n=n0*30),dict(h=h0*10),dict(h=h0*50)]:
        jobs.append(('uniform',48,kw))
    out=[]
    for j,(case,ns,kw) in enumerate(jobs):
        seeds=np.arange(4012000,4012000+ns)
        P,Y=generate(seeds,case)
        d,raw=compute(P,Y,**kw)
        d['id']=j;d['case']=case;d['index']=np.arange(ns) if case in ('positive','negative') else seeds
        d['method']=kw.get('method','joint')
        for k,default in zip(['n','rho','h','skip','sub'],[n0,rho0,h0,0,4]):d[k]=float(kw.get(k,default))
        out.append(d)
        if j in [0,2,4,6,8,10,16]:
            assert d.ok.all() and d.v.max()<proof['pair']
            assert d.scaled.max()<proof['upper']
        print(j,case,ns,'ok',sum(d.ok),*[round(z,7) for z in [d.v.max(),d.tau.max(),d.scaled.mean(),
            d.scaled.max(),d.uncorrected.max()]],flush=True)
        np.savez_compressed('results/ms_%02d.npz'%j,**{k:x.astype('U34') for k,x in raw.items()})
    pd.concat(out,ignore_index=True).to_csv('results/ms.csv',index=False)
if __name__=='__main__':main()
