"""Rebuild publication-scale figures from the stored output tables."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np,pandas as pd
from pathlib import Path
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,
                     'axes.spines.right':False,'axes.titleweight':'bold','axes.titlepad':10,
                     'axes.labelcolor':'#203847','text.color':'#152c3b','pdf.fonttype':42})
teal,red,navy,gold='#007567','#c24832','#243e63','#b57a1b'
def save(fig,name):
    for suffix in ['pdf','png']:
        fig.savefig(f'figures/{name}.{suffix}',dpi=320,
            metadata={'CreationDate':None,'ModDate':None} if suffix=='pdf' else {})
    plt.close(fig)
def main():
    Path('figures').mkdir(exist_ok=True)
    d=pd.read_csv('results/curves.csv')
    fig,(ax,b)=plt.subplots(1,2,figsize=(10,3.8),layout='constrained')
    ax.set_title('A   Value of feedback timing, L = 9',loc='left')
    ax.set(xlabel='One-way delay / minimum dwell',ylabel='Guaranteed dwell / tolerance')
    ax.axvspan(.64,.66,color='#cce6e4')
    ax.plot(d.t,d.adaptive,lw=2.2,color=teal,label='Response-dependent')
    ax.plot(d.t,d.fixed,ls='--',lw=1.65,color=red,label='Precommitted')
    ax.plot(d.t,d.silent,ls=':',color=navy,lw=2,label='Silent')
    ax.scatter([.65],[24611/57920],s=30,color=teal,zorder=10)
    ax.annotate('Exact at 0.65',(.65,24611/57920),xytext=(.13,.419),
               arrowprops=dict(arrowstyle='->',color=navy))
    ax.legend(frameon=False,loc='lower left',bbox_to_anchor=(0,.04),fontsize=9)
    ax.set_ylim(.392,.45)
    b.set_title('B   Cost of retaining H = 1/2, L = 3.35',loc='left')
    b.set(xlabel='One-way delay / minimum dwell',ylabel='Infimum peak input')
    b.plot([.57,.58875],[6.7]*2,color=navy,lw=2.2)
    b.scatter([.58875],[6.7],s=28,color=navy)
    t=np.linspace(471/800,1340/2209,201)
    m=4.7-2/t
    price=2*(3.35*m-4.7*t+1-t)/(1-t)
    b.plot(t,price,color=teal,lw=2.2)
    b.scatter(t[:1],price[:1],edgecolors=teal,facecolors='white',s=38,zorder=5)
    b.plot([t[0]]*2,[6.7,price[0]],ls=':',lw=1,color=navy)
    b.axhline(7,ls='--',color=red)
    b.text(.571,7.13,'Cap = 7',color=red)
    b.text(.571,9.8,'Right limit 9.771',color=teal)
    b.axvspan(t[-1],.612,color='#f8e2dc')
    b.text(.609,8.5,'Infeasible',rotation=90,ha='center',color=red)
    b.set(xlim=(.57,.612),ylim=(6.1,11.85))
    for a in [ax,b]:a.grid(axis='y',color='#dde3e6',lw=.65)
    save(fig,'limits')
    g=pd.read_csv('results/guard.csv')
    fig,axes=plt.subplots(1,2,figsize=(9.6,3.35),layout='constrained')
    for i,(m,title) in enumerate([('mix','A   Adaptive timing, L = 9'),('relax','B   Bounded torque, L = 3.35')]):
        a=axes[i]
        sub=g[(g.method==m)&(g.scale==.995)&(g.nu==1e-11)]
        for h,c,label in [(False,navy,'Random (910)'),(True,red,'Stress (50)')]:
            vals=sub[sub.corner==h].sort_values('guard')
            x=np.arange(4)+(.18 if h else -.18)
            y=vals.total-vals.passed
            a.bar(x,y,width=.34,color=c,label=label)
            for k,v in zip(x,y):a.text(k,v+1,str(v),ha='center',color=c)
        a.set_xticks(np.arange(4),['Original','Interval','Probe','Both'])
        a.set_title(title,loc='left')
        a.set_ylim(0,62 if i==0 else 15)
        if i==0:a.set_ylabel('Samples outside tube')
        a.legend(frameon=False,loc='upper right',fontsize=9)
        a.spines.left.set_visible(False)
        a.set_yticks([])
    save(fig,'guard')
    f=pd.read_csv('results/decay.csv')
    fig,(a,b)=plt.subplots(1,2,figsize=(10,3.85),layout='constrained')
    for L,col in [(4,red),(9,teal),(30,navy)]:
        z=f.query('L==@L and N<=20')
        a.semilogy(z.N,100*z['bound']/z.silent,marker='o',ms=3,color=col,label=f'L = {L}')
    a.set_title('A   Upper bound on communication gain',loc='left')
    a.set(xlabel='Number of arms',ylabel='Relative to silence (%)')
    a.set_xticks([2,5,8,11,14,17,20])
    a.grid(axis='y',lw=.6,color='#dde3e6')
    a.legend(loc='lower left',frameon=False)
    z=f.query('L==9 and N<=10').copy()
    Q=z.upper.to_numpy().copy()
    # Certified bounds, using Y for 3, X for 5 onward; two-arm value from U.
    Q[0]=24611/57920
    Q[1]=1921/4544
    Q[3:]=z.silent.iloc[0]
    b.plot(z.N,z.upper,ls='--',color=navy,label='Zero-delay upper bound')
    b.fill_between(z.N.to_numpy()[1:4],z.silent.to_numpy()[1:4],Q[1:4],color='#cee5e1')
    b.axhline(z.silent.iloc[0],color=teal,lw=1.4)
    b.scatter([3,4],Q[1:3],s=45,color=teal,marker='v',label='Upper bound at 0.65',zorder=5)
    b.scatter(z.N.iloc[[0,3,4,5,6,7,8]],Q[[0,3,4,5,6,7,8]],color=red,label='Exact at 0.65',zorder=5,s=25)
    b.set_title('B   Where the delay closes the gap, L = 9',loc='left')
    b.set(xlabel='Number of arms',ylabel='Dwell / tolerance',ylim=(.39,.477))
    b.legend(loc='upper right',frameon=False,fontsize=9)
    b.set_xticks(np.arange(2,11))
    b.grid(axis='y',lw=.6,color='#dde3e6')
    save(fig,'scale')
if __name__=='__main__':main()
