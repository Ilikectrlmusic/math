"""The order example and geometry for the article. Data computed from ranks."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from collections import defaultdict
from itertools import permutations
from .optimal import optimal

navy='#17364c'
teal='#087569'
rust='#a44120'
stone='#547187'
plt.rcParams.update({'font.size':9, 'text.color':navy,'axes.edgecolor':navy, 'pdf.fonttype':42,
                     'font.family':'DejaVu Sans'})


def draw():
    A=optimal(6)
    strings=[''.join(str(i+1) for i in sorted(range(8),key=r.__getitem__)) for r in A]
    print(*strings)
    table=defaultdict(list)
    for i,j in permutations(range(9),2):
        word=''.join(str(int(r[i]>r[j])) for r in A)
        table[word].append((i+1,j+1))
    assert len(table)==64
    holes=sorted(w for w,ls in table.items() if len(ls)==2)
    assert len(holes)==8 and all(9 in edge for w in holes for edge in table[w])
    print('missing before extension',*holes)
    fig,ax=plt.subplots(1,2,figsize=(7.1,3.44),gridspec_kw={'width_ratios':[.94,1.08]})
    fig.subplots_adjust(left=.017,bottom=.064,top=.87,right=.978,wspace=.21)
    a=ax[0]
    a.set_title('a   Two new coordinates',loc='left',fontsize=10.5,fontweight='bold',pad=10)
    a.set_aspect('equal')
    a.set_xlim(-7.5,7.5); a.set_ylim(-7.5,7.5)
    for i,(c,x,y) in enumerate([(teal,6,2),(rust,2,6)]):
        a.add_patch(Rectangle((-x,-y),2*x,2*y,facecolor=c+'0b',edgecolor=c+'88',lw=.9,ls=(0,(3,2))))
    for x in (-6,6):
        for y in (-6,6):
            a.plot([x,y/3],[x/3,y],color=stone,lw=.92)
            a.text(x/2+y/6,y/2+x/6,('1' if x>0 else '0')+('1' if y<0 else '0'),color=navy,
                   ha='center',va='center',fontsize=9,backgroundcolor='white',fontfamily='monospace')
    a.scatter([-6,6],[-2,2],s=52,color=teal,marker='o',zorder=4)
    a.scatter([-2,2],[-6,6],s=47,color=rust,marker='s',zorder=4)
    for x,y,t,c,dx,dy in [(-6,-2,'$i_0$',teal,-.8,.65),(6,2,'$i_1$',teal,.8,.65),
                       (-2,-6,'$j_0$',rust,.9,-.57),(2,6,'$j_1$',rust,-.9,.57)]:
        a.text(x+dx,y+dy,t,color=c,fontsize=11,ha='center',va='center')
    a.scatter([0],[0],s=30,marker='+',color=navy)
    a.text(.48,.45,'$P$',fontsize=10)
    a.axis('off')
    b=ax[1]
    b.set_title('b   Six orders on eight objects',loc='left',fontsize=10.5,fontweight='bold',pad=14)
    b.set_aspect('equal')
    for key,pairs in table.items():
        y,x=int(key[:3],2),int(key[3:],2)
        flag=len(pairs)>1
        b.add_patch(Rectangle((x,y),1,1,facecolor='#e3f2f0' if not flag else '#fee5d6',edgecolor='white',lw=1.15))
        i,j=pairs[0]
        b.text(x+.5,y+.5,'∗' if flag else str(i)+str(j),
               ha='center',va='center',color=rust if flag else navy,fontfamily='DejaVu Sans Mono',
               fontsize=10 if flag else 8.4,fontweight='bold' if flag else 'normal')
    for i in range(8):
        b.text(i+.5,-.29,f'{i:03b}',ha='center',va='center',color=stone,fontsize=7.3,fontfamily='monospace')
        b.text(-.54,i+.5,f'{i:03b}',ha='center',va='center',color=stone,fontsize=7.3,fontfamily='monospace')
    b.set_xlim(-.1,8)
    b.set_ylim(8,-.1)
    b.axis('off')
    fig.savefig('construction.pdf',bbox_inches='tight',pad_inches=.03,metadata={'CreationDate':None})
    plt.close(fig)


if __name__=='__main__':
    draw()
