"""Twelve held commands per arm; same TCYB boxes and endpoint estimator as silent.py."""
from silent import (Run,TH,model,np,pd,Q,V,E,S,estimate,nu,eps,rho,Path,json)
def run(seeds,style,sub=16,second=16.,h=.65458):
    times=np.array([h,2*h,3*h,4*h,5*h,4.4,5.8,7.,13.3,26.,30.7,36.])*eps
    sim=Run(seeds,12,eps,nu,style if style!='opposed' else 'corners',sub)
    sim.errors[:,0]=0;sim.obs.fill(0)
    if style in ('corners','alternating'):
        code=(np.arange(len(seeds))[:,None]*np.array([3,5,7,11,13])+np.arange(5))%32
        sim.P=TH*(1+.05*(2*((code[...,None]>>np.arange(5))&1)-1))
    if style=='opposed':
        for arm,sign in ((3,1),(4,-1)):
            sim.P[:,arm]=TH[arm]*(1+.05*np.array([-1,-1,1,sign,-sign]))
    i,j,k,F=model(TH,Q,V)
    center=TH.copy();center[:,2]*=1.05
    u0=model(center,Q,V)[3]
    M=np.stack([i,j,j,k],axis=-1).reshape(len(TH),2,2)
    impulse=np.zeros_like(sim.obs[...,2:])
    def command(new,end):
        nonlocal impulse
        sim.hold((new-impulse)/(end-sim.t),end-sim.t)
        impulse=new
    command(u0*times[0]+impulse,times[0])
    command(2*impulse-2*(M@sim.obs[...,2:,None])[...,0],times[1])
    rate=np.concatenate([M[None]+0*impulse[...,None],
                  ((impulse-(M@sim.obs[...,2:,None])[...,0])/times[1])[...,None]],axis=-1).swapaxes(-1,-2)
    for j,(t,points) in enumerate([(times[2:5],-1.5*S),(times[5:8],-second*S),(times[8:],99.5*E[[0,1,3,2]])]):
        targets=np.column_stack([points*eps,t])
        Z=[];p=targets@rate
        for k,end in enumerate(t):
            command(p[...,k,:],end)
            Z.append(np.concatenate([sim.obs[...,2:],np.full_like(sim.obs[...,:1],end)],-1))
        if j<2:rate=np.linalg.solve(np.stack(Z,2),p)
    z=sim.raw()
    fitted=estimate(z)[0]
    z.update(seeds=seeds,fit=fitted)
    d=pd.DataFrame(dict(seed=seeds,style=style,first=z['peaks'][0,:,0],v=sim.peak[:,0],
          pos=sim.peak[:,1],vabs=sim.peak[:,2],pabs=sim.peak[:,3],ok=sim.peak.max(1)<=1,
          torque=sim.Umax,effort=sim.work,risk=np.max(abs(fitted-sim.P),(1,2))*rho/nu,
          clipped=np.max(abs(np.clip(fitted,.95*TH,1.05*TH)-sim.P),(1,2))*rho/nu))
    assert sim.counts.sum()==60
    return d,z
def main():
    cert=json.loads(Path('results/full_hold.json').read_text())
    m=cert['motion'];rows=[]
    for j,(style,n,conf) in enumerate([('uniform',256,{}),('corners',64,{}),
          ('alternating',64,{}),('opposed',32,{}),('opposed',32,dict(h=.65465)),
          ('uniform',32,dict(sub=32)),('uniform',64,dict(h=.8)),('clean',32,{})]):
        d,z=run(np.arange(3071000,3071000+n),style,**conf)
        if 'h' not in conf:
            assert np.allclose(z['times'],np.array(m['times'])*eps,rtol=1.e-14,atol=1.e-18)
            assert d.ok.all() and d.v.max()<m['velocity'] and d.risk.max()<cert['terminal']['scaled_upper']
            assert d.torque.max()<m['torque'] and d.vabs.max()<m['vabs']
        if j==4:assert not d.ok.any()
        if j==5:assert abs(rows[0].risk[:32]-d.risk).max()<1.e-7
        d['id']=j;rows.append(d)
        print(j,style,n,'ok',d.ok.sum(),'maxpair first overall, mean and max scaled, peak force, effort',
                 *np.round([d['first'].max(),d.v.max(),d.clipped.mean(),d.risk.max(),d.torque.max(),d.effort.mean()],9))
        np.savez_compressed('results/full_%02d.npz'%j,**z)
    pd.concat(rows,ignore_index=True).to_csv('results/full.csv',index=False)
if __name__=='__main__':main()
