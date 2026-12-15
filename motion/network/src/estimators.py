"""Fit nine physical estimators to the same trajectory without access to the true parameters."""
from plant import TH,rows,solve,np,model,Q,V
from certified import transform

def fit_record(z):
    levels=len(z["hs"])-1
    H=sum(z['hs'][1:])
    Y=0.;U=0.;t0=0.;old=z['initial_obs']
    assert np.max(abs(old))==0.
    cum=[];leg=[];Z=[];piece=0.;force=0.
    for step,(t,vel,tau) in enumerate(zip(z['times'],z['obs'],z['command']),1):
        h=t-t0
        a=rows(old,vel,t0,h)
        Y=Y+a;U=U+h*tau
        piece=piece+a;force=force+h*tau
        t0=t;old=vel
        if step in (3+levels,3+2*levels,3+3*levels):
            Z.append(np.concatenate([vel[...,2:],np.full_like(vel[...,:1],t)],axis=-1)/H)
            cum.append((Y/H,U/H))
            leg.append((piece/H,force/H))
            piece=0.;force=0.
    A,B=[np.stack(x,2) for x in zip(*cum)]
    R=np.linalg.inv(np.stack(Z,2))
    R=(R[..., :,None,:,None]*np.eye(2)[:,None,:]).reshape(*R.shape[:2],6,6)
    def estimate(C):
        L=C@R
        a=L@A.reshape(*A.shape[:2],6,5)
        b=L@B.reshape(*B.shape[:2],6,1)
        return np.clip(np.linalg.solve(a,b)[...,0],TH*.95,TH*1.05)
    C=transform()
    o=np.array([0,1,-1,0,0,0])
    naive=C+np.array([.66,-.345,.90,.033,-.0044])[:,None]*o
    sym=naive.copy()
    sym[:,1]=sym[:,2]=(naive[:,1]+naive[:,2])/2
    out=dict(leg_ls=z['ls'],first_extended=solve(leg)[0],cum_ls=solve(cum)[0],
             plain=estimate(naive),average=estimate(sym),adjusted=estimate(C))
    def mat(p):
        i,j,k,_=model(p,Q,V)
        return np.stack([i,j,j,k],-1).reshape(*p.shape[:-1],2,2)
    def gls(m):
        mi=np.linalg.inv(m)
        return solve([(mi@a,(mi@b[...,None])[...,0]) for a,b in cum])[0]
    out['nominal_gls']=gls(mat(TH))
    M=mat(out['nominal_gls'])
    out['feasible_gls']=gls(M)
    # Estimate the optimal l1 correction from the measured design and first fit.
    # For each of the five rows minimize its predicted coordinate error.
    U=(R.reshape(*R.shape[:2],6,3,2)@M[...,None,:,:]).reshape(*R.shape)
    Y=naive@U
    T=o@U
    denom=T[...,None,:]
    ratios=np.divide(Y,denom,out=np.zeros_like(Y),where=denom!=0)
    costs=abs(Y[...,None,:]-ratios[...,None]*T[...,None,None,:]).sum(-1)
    lam=np.take_along_axis(ratios,costs.argmin(-1)[...,None],axis=-1)
    out['adaptive_l1']=estimate(naive-lam*o)
    return out
