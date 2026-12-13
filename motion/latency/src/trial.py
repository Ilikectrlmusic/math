"""Common plants, fresh comparisons and intentionally out-of-design variations."""
from silent import run,cfg,np,pd,Path,json,Run,W,eps,nu
from policies import run as pooled
from certified import run as rotation,cases
from fractions import Fraction
from estimators import fit_record
from report import paired,stats

def compare(seeds,method,sub=8):
    if method=='pooled':
        d,z=pooled(seeds,eps,nu,-1,sub=sub,mode='pooled',levels=3,kappa=.08,window=.36)
        d['attempts']=0
        d['risk']=d.scaled
    elif method=='rotated':
        param=json.loads(Path('../network/results/rotated.json').read_text())
        t=float(Fraction(param['t']))
        c=(1-t*t)/(1+t*t);s=2*t/(1+t*t)
        opt=W[[1,2,0]]@np.array([[c,s],[-s,c]])
        d,z=rotation(cases[3],seeds,3,directions=opt,weights=param['weight'],sub=sub)
        d['risk']=d.cumulative
        fit=fit_record(z)
        for k in ['adaptive_l1','feasible_gls']:
            z[k]=fit[k]
            d[k]=np.max(abs(fit[k]-z['plants']),axis=(1,2))*1.e4
        assert (d.risk<=param['scaled_ceiling']).all()
    else:raise ValueError(method)
    assert abs(z['times'][-1]-36.e-6)<1e-18
    keys=['seed','writes','attempts','style','risk','v','p','vabs','pabs','torque','effort']
    return d[keys+[k for k in ('adaptive_l1','feasible_gls') if k in d]].copy(),z

def main():
    proof=json.loads(Path('results/box.json').read_text())
    configs=[('first','uniform',256,{}),('revised','uniform',256,dict(revised=True)),
        ('pooled','uniform',256,{}),('rotated','uniform',256,{})]
    for style,n in [('corners',64),('alternating',32),('signs',256),('clean',32)]:
        for j in (0,1):configs.append((configs[j][0],style,n,configs[j][3]))
    for amp in [25,50,75,100]:
        configs.append(('amp%d'%amp,'uniform',256,dict(revised=True,amplitude=amp)))
    configs.extend([('skip','uniform',256,dict(revised=True,one_stage=True)),
                    ('refined','uniform',32,dict(revised=True,sub=32)),
                    ('timing_only','uniform',256,dict(times=cfg['revised']))])
    out=[]
    for i,(method,style,n,kw) in enumerate(configs):
        seeds=range(cfg['seed_start'],cfg['seed_start']+n)
        if method in ('pooled','rotated'):d,z=compare(seeds,method)
        else:d,z=run(seeds,style,**kw)
        if i==0:orig=z['plants']
        if style=='uniform':assert np.array_equal(orig[:n],z['plants'])
        if method in ['first','revised','refined']:
            rec=proof if method=='first' else proof['revised']
            m=rec['movement']
            assert np.max(abs(z['times']-np.asarray(m['times'])*eps))<1e-18
            for k,r in zip(['v','p','vabs','pabs','torque'],['velocity','position','vabs','qabs','torque']):
                assert d[k].max()<=m[r]
            assert d.unclipped.max()<rec['upper']['scaled_upper']
        d['id']=i;d['method']=method
        d['ok']=d[['v','p','vabs','pabs']].max(1)<=1
        np.savez_compressed('results/trial_%02d.npz'%i,**z)
        out.append(d)
        print(i,method,style,n,'ok',sum(d.ok),'mean,max,torque,effort',*[round(v,6) for v in
               (d.risk.mean(),d.risk.max(),d.torque.max(),d.effort.mean())],flush=True)
    df=pd.concat(out,ignore_index=True);df.to_csv('results/trials.csv',index=False)
    cols=['risk','v','p','vabs','pabs','torque','effort','ls','uncorrected','adaptive_l1','feasible_gls']
    summary=[]
    for i,d in df.groupby('id'):
        for key in cols:
            if d[key].isna().any():continue
            row=stats(d[key])
            if d['style'].iat[0]!='uniform':
                for s in ('lo','hi'):del row[s]
            summary.append(dict(id=i,method=d.method.iat[0],style=d['style'].iat[0],metric=key,ok=d.ok.sum(),**row))
    pd.DataFrame(summary).to_csv('results/summary.csv',index=False)
    pairs=[];b=out[1]
    for i in (0,2,3):
        for k in ['risk','v','torque','effort']:
            pairs.append(dict(id=i,key=k,**paired(out[i][k],b[k])))
    for i,k in [(1,'ls'),(1,'uncorrected'),(3,'adaptive_l1'),(3,'feasible_gls')]:
        pairs.append(dict(id=i,key=k,**paired(out[i][k],b.risk)))
    pd.DataFrame(pairs).to_csv('results/paired.csv',index=False)
if __name__=='__main__':main()
