"""Figures from the saved theorem evaluations and simulations."""
import numpy as np
import pandas as pd
from figures import plt,save,label,navy,green,red,lilac,grey
d=pd.read_csv('results/positive.csv')
f,ax=plt.subplots(1,3,figsize=(12.4,3.36),layout='constrained')
a=ax[0];label(a,'a   Guaranteed dwell bound')
z=d.query('delay==0 and L<=15')
for key,name,c in [('silent','Silent',grey),('sync','Simultaneous',navy),('zero','Relay, zero lag',green)]:
    a.plot(z.L,z[key],color=c,lw=1.75,label=name)
q=d.query('delay==.49 and L<=15')
a.plot(q.L,q.H,'--',color=red,lw=1.5,label='Relay, lag = 0.49')
a.set(xlim=(2,15),ylim=(.355,.505),xlabel='Mass ratio L',ylabel=r'Dwell limit $h_*/\epsilon$')
a.legend(loc='lower left',frameon=False,fontsize=7.9)
a=ax[1];label(a,'b   Cost of the delay')
for i,L in enumerate([4,6,8,10]):
    q=d[d.L==L]
    a.plot(q.delay,100*(1-q.H/q.zero),'-o',lw=1.7,ms=3.7,label='L = %d'%L,color=[grey,red,lilac,green][i])
a.set(xlabel='Guaranteed one-way delay / h',ylabel='Reduction in guaranteed dwell (%)')
a.legend(frameon=False,loc='upper left',fontsize=8)
a=ax[2];label(a,'c   Coupled arms, L = 10')
q=pd.read_csv('results/lift.csv')
x=np.arange(3)
for i,(key,n,c) in enumerate([('plain','Frozen',red),('corr','Integral correction',green)]):
    vals=q[q.id.isin([10,17,18])].groupby('id')[key].max().values
    a.bar(x+.17*(2*i-1),vals,width=.31,color=c,label=n)
    for j,v in enumerate(vals):a.text(x[j]+.17*(2*i-1),v*1.11,'%.1f'%v,ha='center',fontsize=8)
a.set(xticks=x,xticklabels=['1','10','50'],yscale='log',ylim=(12,4500),xlabel='Window (ms)',ylabel='Largest scaled error, 256 cases')
a.legend(frameon=False,loc='upper left',fontsize=8)
save(f,'phase')
