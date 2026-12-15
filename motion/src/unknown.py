"""Paired test with uncertain dynamics. The simulator's actual parameters are never the controller's inputs."""
from probes import *
def run():
    rows=[]; samples={}
    with TemporaryDirectory() as td:
        lib=library(td)
        for eps in [1e-4,1e-5,1e-6]:
            delta=.015*eps
            for seed in range(12):
                rng=np.random.default_rng(683200+seed)
                P=th*(1+rng.uniform(-.05,.05,th.shape))
                obs,init,peak=pulse(P,delta)
                W=rng.uniform(-1,1,obs.shape)
                samples[f'{eps}_{seed}_actual']=P
                samples[f'{eps}_{seed}_obs']=obs
                samples[f'{eps}_{seed}_W']=W
                for err in [1.e-12,1.e-10]:
                    p=estimate(obs+err*W,delta)
                    for policy in [3,4,5]:
                        entry=dict(seed=683200+seed,eps=eps,policy=policy,noise=err,ident_error=np.max(abs((p-P)/P)),duration=delta)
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
                                         packets=r['packets']+15,min_interval=min(delta,r['min_interval']),main_min=r['min_interval']))
            print('eps',eps,flush=True)
    df=pd.DataFrame(rows)
    df.to_csv('results/unknown.csv',index=False)
    np.savez_compressed('results/unknown.npz',**samples)
    print(df.groupby(['eps','noise','policy']).agg(success=('sample_feasible','sum'),integrated=('vel','count'),
             vworst=('vel','max'),pworst=('pos','max'),packets=('packets','mean'),error=('ident_error','max')).to_string())
if __name__=='__main__':run()
