"""From archived data only. Vector graphics and 320 dpi raster figures."""
from pathlib import Path
import numpy as np
import json
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,
    'font.family':'DejaVu Sans','axes.labelcolor':'#24344a','text.color':'#16273d','pdf.fonttype':42})
navy='#193451';green='#047d70';red='#b94d2e';lilac='#64459e';grey='#687786'
def save(f,tag):
    for a in f.axes:
        a.grid(axis='y',alpha=.18);a.set_axisbelow(True)
    for ext in ('pdf','png'):
        f.savefig('figures/'+tag+'.'+ext,dpi=320,bbox_inches='tight',facecolor='white')
    plt.close(f)
def label(a,name):a.set_title(name,loc='left',weight='bold',fontsize=10,pad=11)
def main():
    D=Path('results')
    read=lambda s:json.loads((D/(s+'.json')).read_text())
    f,ax=plt.subplots(1,3,figsize=(12.4,3.15),layout='constrained')
    a=ax[0];curve=read('prefix_lp')
    label(a,'a   Optimal common motion')
    a.axvspan(0,.4,color='#e8edf2')
    for k,(c,d) in enumerate(zip([green,red],curve)):
        t=np.r_[0,d['ts']];v=np.r_[0,d['path']]
        a.plot(t[1:],v[1:],'o-',c=c,lw=2,ms=4,label=['Lower load cell','Upper load cell'][k])
    a.plot(t[:2],v[:2],color=navy,lw=2)
    a.text(.02,.265,'Before bit',fontsize=8,color=navy)
    a.axvline(.4,color=grey,lw=.9,ls=':')
    a.set(xlim=(0,1.02),ylim=(-.24,.36),xlabel='Normalized time',ylabel='Normalized velocity')
    a.text(.61,.28,'Upper z',color=red)
    a.text(.61,-.17,'Lower z',color=green)
    a=ax[1];label(a,'b   Joint design and ablations')
    b=pd.read_csv(D/'arrival.csv')
    b=b[b['case']!='uniform'].groupby('method').scaled.max()
    names=['centered','prefix','threshold','biased']
    y=np.arange(4)
    vals=b.loc[names].to_numpy()
    a.hlines(y,10.8,vals,lw=2,color='#bccdd3')
    a.scatter(vals,y,color=[navy,grey,grey,green],s=37)
    for u,v in zip(vals,y):a.text(u+.09,v,f'{u:.3f}',va='center',fontsize=8.5)
    a.set_yticks(y,['Centered','Prefix only','Cut only','Joint']);a.invert_yaxis()
    a.set(xlim=(10.8,14.6),xlabel='Largest scaled error in sign tests')
    a=ax[2];label(a,'c   Small-delay law')
    d=pd.read_csv(D/'symmetry.csv')
    for h,c in zip([.1,.15,.2],[grey,lilac,green]):
        b=d[(d.h==h)&(d.eta>=1.e-4)]
        a.loglog(b.eta,b.saving,'o-',ms=4,c=c,label='h = %.2f'%h)
        if h==.2:a.loglog(b.eta,b.limit*b.eta**2,'--',color=red,label=r'Quadratic term, $h=0.20$')
    a.set(xlabel='Bit release time / window length',ylabel='Fractional worst-case reduction')
    a.legend(fontsize=7.5,frameon=False)
    save(f,'delayed')
    f,ax=plt.subplots(1,2,figsize=(9.2,3.1),layout='constrained')
    a=ax[0];label(a,'a   A fixed four-slot link')
    df=pd.read_csv(D/'alphabet.csv');d=df[df.h==.2].set_index('L')
    vals=d.loc[[1,2,4,16]].limit.values
    a.barh(range(4),vals,color=[grey,red,green,navy],height=.58)
    a.set_yticks(range(4),['All may fail','Any two succeed','No adjacent losses','All four succeed'])
    a.set(xlim=(0,33),xlabel='Asymptotic minimax constant')
    for j,v in enumerate(vals):a.text(v+.5,j,f'{v:.2f}',va='center')
    a.invert_yaxis()
    a=ax[1];label(a,'b   Finite-window comparison')
    for j,(s,c) in enumerate(zip(['Free partition','Explicit policy','Sign partition'],[navy,green,red])):
        b=read('late_finite')
        v=[b['free_lower'],b['explicit_upper'],b['sign_lower']][j]
        a.scatter(v,j,s=42,c=c,zorder=3)
        a.annotate('',(11.424 if j!=1 else 11.286,j),(v,j),arrowprops=dict(arrowstyle='->',color=c))
        a.text(v,j-.19,f'{v:.9f}',va='bottom',ha='center',color=c,fontsize=8)
    a.set_yticks([0,1,2],['All policies, lower','Joint, upper','Sign, lower'])
    a.set(xlim=(11.28,11.43),ylim=(2.4,-.62),xlabel='Scaled risk at a 40% release time')
    save(f,'communication')
    f,ax=plt.subplots(1,3,figsize=(12.4,3.1),layout='constrained')
    a=ax[0];label(a,'a   Four terminal observations')
    with np.load(D/'trial_01.npz') as z:
        u=z['deviation'][:,0,1,2:]/1.e-4;t=z['times']*1e6
    a.plot(np.r_[0,t],np.r_[0,u[:,0]],'o-',ms=3,lw=1.6,c=navy,label='Joint 1')
    a.plot(np.r_[0,t],np.r_[0,u[:,1]],'s--',ms=3,lw=1.4,c=green,label='Joint 2')
    a.set(xlabel='Time (µs)',ylabel='Velocity deviation / ρ',ylim=(-1.32,1.32))
    a.legend(loc='lower left',frameon=False,fontsize=8)
    raw=pd.read_csv(D/'trials.csv');a=ax[1];label(a,'b   Empirical distributions')
    for i,c,title in [(2,grey,'Pooled'),(3,lilac,'Rotated'),(0,red,'First'),(1,green,'Revised')]:
        b=raw[raw.id==i]
        a.semilogx(np.sort(b.risk),np.arange(1,len(b)+1)/len(b),color=c,label=title,lw=1.6)
    a.set(xlabel='Scaled error',ylabel='Fraction of 256 trials')
    a.legend(loc='lower right',fontsize=8,frameon=False)
    a=ax[2];label(a,'c   Accuracy and actuation')
    for i,c,title in [(2,grey,'Pooled'),(3,lilac,'Rotated'),(0,red,'First'),(1,green,'Revised'),
                        (12,navy,'25'),(13,navy,'50'),(14,navy,'75')]:
        b=raw[raw.id==i];v=b.risk.mean();u=b.effort.mean()
        a.scatter(u,v,color=c);a.annotate(title,(u,v),xytext=((-5 if i<2 else 6),-11 if i==1 else 6),textcoords='offset points',color=c,
                  fontsize=8,ha=('right' if i<2 else 'left'))
    a.set(xlabel='Mean integrated squared torque',ylabel='Mean scaled error',
             xlim=(.048,2.1),ylim=(.65,21),xscale='log',yscale='log')
    save(f,'five')
if __name__=='__main__':main()
