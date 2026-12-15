"""Reconstruct descriptive and paired summaries from the seed-level results."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np,pandas as pd
from scipy.stats import binomtest,t
from pathlib import Path

def analyse():
    summaries=[]; groups={}
    for name in ['holdout','budget']:
        df=pd.read_csv('results/'+name+'.csv')
        for (scheme,nu),d in df.groupby(['scheme','noise']):
            d=d.set_index('seed').sort_index()
            assert np.array_equal(d.index,np.arange(814000,814064))
            assert (d.sample_feasible==(d[['vel','pos','vtask','qtask']].max(axis=1)<=1)).all()
            n=len(d);s=int(d.sample_feasible.sum())
            ci=binomtest(s,n).proportion_ci(method='exact')
            row=dict(origin=name,scheme=scheme,nu=nu,n=n,pilot_ok=d.pilot_ok.sum(),passed=s,lo=ci.low,hi=ci.high)
            for key in ('pilot_count','pilot_duration','packets','ident_error','vel','pos','vtask','qtask','torque_sq','peak_torque'):
                z=d[key]
                row[key+'_mean']=z.mean();row[key+'_sd']=z.std()
                row[key+'_max']=z.max();row[key+'_med']=z.median()
            summaries.append(row)
            if nu==1e-9:groups[scheme]=d
    A=pd.DataFrame(summaries)
    A.to_csv('results/summary.csv',index=False)
    print(A[['scheme','nu','passed','lo','hi','packets_mean','packets_sd','ident_error_med','pilot_duration_mean','torque_sq_mean']].to_string(index=False))
    rows=[]
    ids=np.random.default_rng(631234).integers(0,64,size=(20000,64))
    for u,v in [('staged','short'),('staged','triangle'),('staged','long'),('geometric','fixed'),('geometric','fixed2'),('geometric','equal_time'),('simplex','staged')]:
        a,b=groups[u],groups[v]
        x,y=a.sample_feasible,b.sample_feasible
        win,lose=int((x&~y).sum()),int((~x&y).sum())
        r=(b.ident_error/a.ident_error).to_numpy()
        z=a.packets-b.packets
        lo,hi=np.quantile(np.median(r[ids],axis=1),[.025,.975])
        rows.append(dict(variant=u,comparator=v,only_variant=win,only_comparator=lose,both=int((x&y).sum()),
                         neither=int((~x&~y).sum()),p_exact=binomtest(win,win+lose,.5).pvalue if win+lose else 1.,
                         error_ratio_median=np.median(r),ci_ratio_lo=lo,ci_ratio_hi=hi,
                         delta_packets_mean=z.mean(),delta_packets_sd=z.std(),
                         delta_ci_half=t.ppf(.975,63)*z.std()/8))
    B=pd.DataFrame(rows);B.to_csv('results/pairs.csv',index=False);print(B.to_string(index=False))
    a=pd.read_csv('results/holdout.csv').query('scheme=="staged"')
    b=pd.read_csv('results/stress.csv').query('cuts==24')
    j=a.merge(b,on=['seed','noise'],suffixes=('_6','_24'),validate='1:1');assert len(j)==16
    z=j[['seed','noise']].copy()
    for k in ['packets','vel','pos','qtask','vtask','ident_error']:
        z[k]=(j[k+'_6']-j[k+'_24']).abs()
    z.to_csv('results/grid_difference.csv',index=False)
    print('Max abs grid change:',z.iloc[:,2:].max().to_dict())
    return groups,A

def draw(groups,A):
    Path('figures').mkdir(exist_ok=True)
    plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'svg.hashsalt':'sync'})
    ink='#203751';blue='#286CAD';green='#008374';brick='#B44324'
    fig,axs=plt.subplots(1,3,figsize=(11.6,3.9),layout='constrained',width_ratios=[1,1.25,1.2])
    k=axs[0]
    base=np.load('results/holdout.npz')
    a=np.stack([base[str(i)+'_diagnostics'] for i in range(2,320,5)])
    z=np.arange(1,5)
    for line in a:k.plot(z,line[:,1],color=blue,alpha=.14,lw=.7)
    k.plot(z,np.median(a[:,:,1],axis=0),color=ink,marker='o',lw=2.)
    k.set(yscale='log',xticks=z,xticklabels=['%.3g'%x for x in a[0,:,0]*1e6],xlabel='Hold per pulse (µs)',ylabel='Max relative parameter error')
    k.set_title('a   Four-stage calibration',loc='left',fontweight='bold',color=ink)
    keys=['short','triangle','long','fixed','fixed2','equal_time','geometric','staged','simplex']
    labels=['Short × 1','Triangle × 1','Long × 1','Short × 4','2× short × 4','Equal time × 4','Pooled stages','Last stage','Simplex']
    for j in (1,2):
        k=axs[j]
        for ix,key in enumerate(keys):
            d=groups[key];y=len(keys)-ix
            r=A[(A.scheme==key)&(A.nu==1.e-9)].iloc[0]
            col=green if ix>=6 else brick if r.pilot_ok==0 else blue
            if j==1:
                q=np.quantile(d.ident_error,[.10,.50,.90])
                k.plot([q[0],q[2]],[y,y],color=col,lw=2.)
                k.plot(q[1],y,'o',ms=5,color=col)
            else:
                k.plot([r.lo,r.hi],[y,y],color=col,lw=2.)
                k.plot(r.passed/64,y,'o',ms=5,color=col)
                k.text(1.09,y,str(int(r.passed))+'/64',va='center',fontsize=8,color=ink)
        k.set_yticks(np.arange(len(keys),0,-1),labels if j==1 else ['']*len(keys))
        k.set_ylim(.45,9.55)
        k.axhline(6.5,lw=.7,color='#A9B4C0');k.axhline(3.5,lw=.7,color='#A9B4C0')
    axs[1].set_xscale('log');axs[1].set_xlabel('Median and 10–90% range')
    axs[1].set_title('b   Final parameter error',loc='left',fontweight='bold',color=ink)
    axs[2].set(xlim=(-.07,1.35),xticks=[0,.25,.5,.75,1],xlabel='Pass fraction with exact 95% CI')
    axs[2].set_title('c   All sampled constraints',loc='left',fontweight='bold',color=ink)
    for ax in axs:ax.grid(axis='y' if ax==axs[0] else 'x',alpha=.18)
    fig.savefig('figures/held.pdf',metadata={'CreationDate':None,'ModDate':None})
    fig.savefig('figures/held.png',dpi=360)
    plt.close(fig)

if __name__=='__main__':draw(*analyse())
