"""Display design choices, scope of the bounds and finite-sample counterexamples."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
from pathlib import Path
from fractions import Fraction
import json
import pandas as pd
import numpy as np
from plant import W
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

def main():
    plt.rcParams.update({'font.size':9.7,'axes.spines.top':False,'axes.spines.right':False,
            'axes.titleweight':'bold','axes.titlelocation':'left','axes.titlepad':14,
            'axes.edgecolor':'#a9b5bb','axes.linewidth':.8,'axes.labelcolor':'#1b3343',
            'text.color':'#142d3d','xtick.color':'#405666','ytick.color':'#405666',
            'pdf.fonttype':42,'legend.frameon':False})
    old='#637586';new='#007868';warn='#bf592a';blue='#1b609a'
    fig,axs=plt.subplots(2,2,figsize=(10.9,7.4),gridspec_kw=dict(hspace=.51,wspace=.37))
    x=pd.read_csv('results/order_primal.csv',dtype={'name':str})
    data=pd.read_csv('results/design.csv')
    rot=json.loads(Path('results/rotated.json').read_text())
    old_upper=json.loads(Path('results/cumulative.json').read_text())['refined3']['scaled']
    low=float(Fraction(json.loads(Path('results/twins.json').read_text())['scaled_lower']))
    t=float(Fraction(rot['t']));a=2*np.arctan(t)
    adj=np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]])
    ax=axs[0,0]
    for i,dirs,col,label in [(0,W[[2,0,1]],old,'Original  ·  root 2'),(1,W@adj,new,'Rotated  ·  root 4')]:
        pts=.12*np.vstack([[0,0],np.cumsum(dirs,axis=0)])
        ax.plot(*pts.T,color=col,marker='o',ms=4,lw=2,label=label)
        for u,v in zip(pts[:-1],pts[1:]):
            ax.annotate('',xy=u+.62*(v-u),xytext=u+.4*(v-u),
                        arrowprops=dict(arrowstyle='-|>',fc=col,ec=col,mutation_scale=12))
    ax.set_aspect('equal',adjustable='box')
    ax.set(xlabel='Joint 1',ylabel='Joint 2',xlim=(-.25,.6),ylim=(-.38,.27))
    ax.axvline(0,zorder=-2,color='#d9e2e5');ax.axhline(0,zorder=-2,color='#d9e2e5')
    ax.set_title('A   Nominal velocity change / ρ',fontsize=10.7)
    ax.legend(loc='lower right',fontsize=8.7,borderaxespad=.1)
    ax=axs[0,1]
    rows=x[x.name.str.fullmatch('[123]{3}')].groupby(['name','root']).value.max().unstack()
    p=ax.imshow(rows,cmap='Blues',vmin=13,vmax=19,aspect='auto')
    for i,r in enumerate(rows.index):
        for j,col in enumerate(rows.columns):
            z=rows.loc[r,col];ax.text(j,i,f'{z:.3f}',ha='center',va='center',color='white' if z>16.3 else '#122a39')
    ax.set(xticks=range(5),xticklabels=rows.columns,yticks=range(6),yticklabels=rows.index,
           xlabel='Reference arm',ylabel='Long-leg order')
    ax.set_title('B   Lower bounds from inertia vertices',fontsize=10.7)
    ax=axs[1,0]
    stat=data.groupby('design')[['cumulative','adaptive_l1','feasible_gls']].max()
    ax.axvspan(rot['scaled_ceiling'],low,color='#ffefd7',zorder=-5)
    for j,(name,c,l,r) in enumerate([('original2',old,low,old_upper),('rotated4',new,0,rot['scaled_ceiling'])]):
        ax.hlines(1-j,max(l,12.9),r,lw=4,color=c)
        ax.plot(r,1-j,'|',ms=15,color=c,mew=2)
        if l>0:
            ax.plot(l,1-j,'|',ms=15,color=c,mew=2)
            ax.text(l,1-j+.17,f'{l:.2f}',ha='center',color=c)
        else:ax.plot(12.91,1-j,'<',color=c)
        ax.text(r,1-j+.17,f'< {np.ceil(1000*r)/1000:.3f}',ha='center',color=c)
    ax.text(16.2,.5,'Certified gap',ha='center',fontsize=9,color='#944612')
    ax.set(yticks=[0,1],yticklabels=['Rotated 4','Original 2'],xlim=(12.75,22.9),ylim=(-.45,1.58),xlabel='Minimax error × ρ/ν for fixed inputs')
    ax.set_title('C   36 µs window, equal resource counts',fontsize=10.7)
    ax.xaxis.set_major_locator(MultipleLocator(2))
    ax=axs[1,1]
    names=['original2','original4','reorder2','rotated2','rotated4']
    labels=['Original 2','Original 4','Reorder 2','Rotated 2','Rotated 4']
    for k,(key,legend,c,marker) in enumerate([('cumulative','Fixed',new,'o'),('adaptive_l1','Adaptive L1',blue,'s'),('feasible_gls','Feasible GLS',warn,'^')]):
        ax.scatter(stat.loc[names,key],np.arange(len(names))+.19*(k-1),c=c,s=26,label=legend,marker=marker,zorder=3)
    ax.set(yticks=np.arange(len(names)),yticklabels=labels,xlim=(14,18),ylim=(5.35,-.6),xlabel='Maximum scaled error across 512 trials')
    ax.set_title('D   Sample maxima by estimator',fontsize=10.7)
    ax.grid(axis='x',lw=.6,color='#dce4e7')
    ax.legend(loc='lower center',ncol=3,fontsize=8.5,columnspacing=.7,handletextpad=.2)
    fig.savefig('figures/orientation.pdf',bbox_inches='tight',metadata={'CreationDate':None,'ModDate':None})
    fig.savefig('figures/orientation.png',bbox_inches='tight',dpi=320)
if __name__=='__main__':main()
