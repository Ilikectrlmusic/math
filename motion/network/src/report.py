"""Summaries from complete trial tables. Pair within seed; never pool correlated roots as iid."""
import numpy as np
import pandas as pd
import json
from pathlib import Path
from scipy.stats import t, binomtest
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def stats(x):
    x=np.array(x);sd=x.std(ddof=1)
    b=t.ppf(.975,len(x)-1)*sd/len(x)**.5
    return dict(mean=x.mean(),sd=sd,lo=x.mean()-b,hi=x.mean()+b,
                med=np.median(x),peak=x.max(),n=len(x))
def paired(x,y):
    d=np.array(x)-np.array(y)
    s=stats(d)
    n=np.count_nonzero(d)
    return dict(**s,positive=np.sum(d>0),negative=np.sum(d<0),
                p_sign=binomtest(np.sum(d>0),n).pvalue if n else 1.0)
def report():
    a=pd.read_csv('results/batch.csv')
    rows=[]
    for i,b in a.groupby('id'):
        row=b.iloc[0][['id','group','mode','root','noise','eps','levels','topology','channel',
                              'writes','attempts','gaps','elapsed_batch']].to_dict()
        row['motion']=int(b.feasible.sum())
        for k in [8,16,32,64]:row['B%d'%k]=int((b.feasible&(b.scaled<=k)).sum())
        for metric in ['scaled','v','vabs','effort','torque']:
            for key,val in stats(b[metric]).items():row[metric+'_'+key]=val
        rows.append(row)
    d=pd.DataFrame(rows);d.to_csv('results/summary.csv',index=False)
    print(d.loc[[0,1,6,7,8,13,14,15,28,29,30,54],['id','motion','B8','B16','B32','B64',
                           'scaled_mean','scaled_sd','scaled_med','scaled_peak','effort_mean']].to_string(index=False))
    for i,j in [(6,1),(13,8)]:
        x=a[a.id==i].set_index('seed')
        y=a[a.id==j].set_index('seed')
        assert x.index.equals(y.index)
        print('paired scaled differences',i,j,paired(x.scaled,y.scaled))
    v=pd.read_csv('results/verified.csv')
    rows=[]
    for i,b in v.groupby('id'):
        row=b.iloc[0][['id','policy','style','root','levels','writes','attempts']].to_dict()
        for metric in ['ls','cumulative','eta','v','vabs']:
            for key,val in stats(b[metric]).items():row[metric+'_'+key]=val
        row['ls_failed32']=(b.ls>32).sum()
        row.update({'paired_'+k:z for k,z in paired(b.ls,b.cumulative).items()})
        if row['style']!='uniform':
            for k in list(row):
                if k.endswith(('_lo','_hi','_p_sign')):row[k]=np.nan
        rows.append(row)
    out=pd.DataFrame(rows);out.to_csv('results/paired.csv',index=False)
    print('uniform refined L3 root 2',out.iloc[1].to_dict())
    print('number of trials',len(a),len(v))
    b=v[v.policy=='refined3']
    print('paired verification including stress',b.groupby('style')[['ls','cumulative','v','vabs']].max())
    print('L3 LS worse ties better',sum(b.ls>b.cumulative),sum(b.ls==b.cumulative),sum(b.ls<b.cumulative))
    print('time for 76 batches excluding file writes',d.elapsed_batch.sum())
    return a,v
def plot(a,v):
    plt.rcParams.update({'font.size':9.5,'axes.spines.top':False,'axes.spines.right':False,
        'axes.labelcolor':'#1a3342','axes.titleweight':'bold','axes.titlelocation':'left',
        'axes.titlepad':12,'axes.edgecolor':'#93a7b2','axes.linewidth':.8,
        'text.color':'#132f40','xtick.color':'#37505c','ytick.color':'#37505c',
        'legend.frameon':False,'pdf.fonttype':42})
    blue='#196490';green='#07846d';orange='#c36531';gray='#7c8791'
    fig,axes=plt.subplots(1,3,figsize=(12.1,3.9))
    ax=axes[0];p=np.linspace(0,.25,100)
    for idx,label,col in [(7,'Silent',gray),(8,'Root 1',blue)]:
        m=a[a.id==idx].iloc[0]
        cost=m.writes+m.attempts*p
        ax.plot(p,cost,color=col,lw=2.3,label=label)
    ax.plot(7/54,60,'o',color=orange,zorder=3)
    ax.annotate('7/54',xy=(7/54,60),xytext=(.078,63.8),arrowprops={'arrowstyle':'-','color':orange},color=orange)
    ax.set(xlabel='Attempt price / write price',ylabel='Total cost in writes',xlim=(0,.25),ylim=(51,69))
    ax.legend(loc='lower right')
    ax.set_title('A   Equal trial window, 3 levels',fontsize=10)
    ax=axes[1];d=pd.read_csv('results/ablation.csv');x=d[d.id==1]
    for k,c,label in [('leg_ls',gray,'Leg LS'),('feasible_gls',orange,'Feasible GLS'),('adaptive_l1',blue,'Adaptive L1')]:
        ax.step(np.sort(x[k]),np.arange(1,len(x)+1)/len(x),where='post',color=c,label=label,lw=1.7,ls='--' if k=='adaptive_l1' else '-')
    ax.legend(loc='lower right',fontsize=8.8)
    ax.set(xlabel='Maximum scaled error',ylabel='Empirical CDF',xlim=(0,25),ylim=(-.035,1.035))
    ax.set_title('B   Same 256 trials, root 2',fontsize=10)
    ax=axes[2];r=json.loads(Path('results/minimax.json').read_text())['roots']
    for t in r:
        y=np.mean(t['limit'])
        ax.plot(t['root'],y,'o',ms=7,color=green if t['root']==2 else blue)
        ax.annotate('%.3f'%y,(t['root'],y),xytext=(0,9),textcoords='offset points',ha='center',fontsize=8.4)
    ax.axhline(16.7,ls='--',color=orange,lw=1)
    ax.set(xlabel='Temporary root',ylabel='Limiting minimax constant',xticks=range(1,6),
           xlim=(.4,5.6),ylim=(16.55,16.92))
    ax.set_title('C   Fixed limiting directions',fontsize=10)
    for ax in axes:
        ax.grid(axis='y',color='#dce4e7',lw=.6);ax.set_axisbelow(True)
    fig.tight_layout(w_pad=2)
    fig.savefig('figures/tradeoff.pdf',metadata={'CreationDate':None,'ModDate':None})
    fig.savefig('figures/tradeoff.png',dpi=320)
if __name__=='__main__':plot(*report())
