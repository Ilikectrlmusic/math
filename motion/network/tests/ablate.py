"""Re-fit precisely the same 1,760 recorded trajectories; do not simulate a new controller."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from plant import TH,rows,solve,np,model,Q,V
from certified import transform
from report import paired,stats,pd
import json

from estimators import fit_record
def recompute(z):
    out=fit_record(z)
    assert np.max(abs(out['adjusted']-z['cum']))<1e-12
    return pd.DataFrame({k:np.max(abs(v-z['plants']),axis=(1,2))*1e4 for k,v in out.items()})
def main():
    df=pd.read_csv('results/verified.csv');data=[]
    for j in range(15):
        with np.load('results/proof_%02d.npz'%j) as src:
            d=recompute(src)
            d['seed']=src['seeds'];d['id']=j
            data.append(d)
    df=df[df.policy=='refined3'].merge(pd.concat(data),on=['id','seed'],validate='one_to_one')
    assert len(df)==1760
    assert abs(df.adjusted-df.cumulative).max()<1e-8
    df=df[['id','seed','style','root','leg_ls','first_extended','cum_ls','plain','average','nominal_gls','feasible_gls','adaptive_l1','adjusted']]
    df.to_csv('results/ablation.csv',index=False)
    statsrows=[]
    for idx,x in df.groupby('id'):
        for method in list(x)[4:]:
            row=dict(id=idx,style=x['style'].iloc[0],root=x.root.iloc[0],method=method,**stats(x[method]))
            if method!='adjusted':row.update({'diff_'+k:v for k,v in paired(x[method],x.adjusted).items()})
            if row['style']!='uniform':
                for k in ['lo','hi','diff_lo','diff_hi','diff_p_sign']:row.pop(k,None)
            statsrows.append(row)
    b=pd.DataFrame(statsrows)
    b.to_csv('results/ablation_stats.csv',index=False)
    print('Uniform root 2')
    print(b[b.id==1][['method','mean','sd','med','peak','diff_mean','diff_lo','diff_hi','diff_positive','diff_negative','diff_p_sign']].to_string(index=False))
    print('Maxima by style across all five roots')
    print(df.groupby('style')[list(df)[4:]].max().to_string())
if __name__=='__main__':main()
