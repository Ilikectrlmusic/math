"""Paired nominal-acceleration probes with three directions at 120 degrees."""
from probes import *
from itertools import product

def inertia(theta):
    i,j,k,F=mech(theta,np.tile(Q,(len(theta),1)),np.tile(V,(len(theta),1)))
    return np.stack((np.column_stack((i,j)),np.column_stack((j,k))),axis=1),F

def generate():
    M,F=inertia(th)
    direct=5*np.array([[1.,0.],[-.5,np.sqrt(3.)/2],[-.5,-np.sqrt(3.)/2]])
    U=F[...,None]+M@direct.T
    # Corners are an initialization diagnostic and do not certify the interior of the prior.
    corners=np.array(list(product([.95,1.05],repeat=5)))[:,None,:]*th[None,:,:]
    M0,F0=inertia(corners.reshape(-1,5))
    a=np.linalg.solve(M0,np.tile(U,(32,1,1))-F0[...,None])
    print('corner check',np.ptp(a.cumsum(axis=-1),axis=0).max()*.09,'peak pilot torque',abs(U).max())
    return U.transpose(2,0,1)

def fit(obs,U,h):
    a=np.diff(obs,axis=0)/h
    R=np.transpose(a[1:]-a[0],(1,2,0))@np.linalg.inv(np.transpose(U[1:]-U[0],(1,2,0)))
    M=np.linalg.inv((R+R.transpose(0,2,1))*.5)
    F=U[0]-(M@a[0,...,None])[...,0]
    b=M[:,1,1]
    p=M[:,0,0]+b-2*M[:,0,1]
    d=(M[:,0,1]-b)/np.cos(Q[1])
    _,_,_,C=mech(np.column_stack([p,b,d,0*p,0*p]),np.tile(Q,(5,1)),np.tile(V,(5,1)))
    g1,g2=(F-C).T
    m=(g1-g2)/(c['g']*np.cos(Q[0]))
    n=g2/(c['g']*np.cos(Q.sum()))
    return np.column_stack([p,b,d,m,n])
def run():
    rows=[];samples={}
    U=generate()
    samples['pulse']=U
    with TemporaryDirectory() as td:
        lib=library(td)
        for eps in [1e-4,1e-5,1e-6]:
            delta=.09*eps
            for seed in range(24):
                rng=np.random.default_rng(683200+seed)
                P=th*(1+rng.uniform(-.05,.05,th.shape))
                obs,init,peak=pulse(P,delta,U)
                W=rng.uniform(-1,1,obs.shape)
                samples[f'{eps}_{seed}_actual']=P
                samples[f'{eps}_{seed}_obs']=obs
                samples[f'{eps}_{seed}_W']=W
                for err in [1.e-10,1.e-9]:
                    p=fit(obs+err*W,U,delta)
                    for policy in [3,4,5]:
                        entry=dict(seed=683200+seed,holdout=seed>=12,eps=eps,policy=policy,noise=err,
                                   ident_error=np.max(abs((p-P)/P)),duration=delta,pilot_vel=peak[0]/eps)
                        if np.max(abs(p/th-1))>.25:
                            rows.append(dict(**entry,status='invalid_estimate',sample_feasible=False))
                            continue
                        t=3*delta
                        H=(T-t)/np.ceil((T-t)/(c['Hfactor']*eps**(1/3)))
                        c['lambda']=.22/H
                        r,tr=trial(lib,'full','table',eps,6,policy,replace=p,plant=P,initial=init,begin=t,
                                   noise=err,seed=seed+1)
                        for j,(k,d) in enumerate(zip(['vel','pos','vtask','qtask'],[eps,eps**1.25,eps**(2/3),eps**(2/3)])):
                            entry[k]=max(peak[j]/d,r[k])
                        rows.append(dict(**entry,status='integrated',sample_feasible=all(entry[k]<=1 for k in ['vel','pos','vtask','qtask']),
                                       packets=r['packets']+15,min_interval=min(delta,r['min_interval']),
                                       peak_torque=max(np.max(abs(U)),r['torque_max']),
                                       torque_sq=r['power_integral']+delta*np.sum(U**2)))
            print('eps',eps,flush=True)
    df=pd.DataFrame(rows)
    df.to_csv('results/balanced.csv',index=False)
    np.savez_compressed('results/balanced.npz',**samples)
    print(df.groupby(['eps','noise','policy']).agg(success=('sample_feasible','sum'),integrated=('vel','count'),
             vworst=('vel','max'),pworst=('pos','max'),packets=('packets','mean'),error=('ident_error','max')).to_string())
if __name__=='__main__':run()
