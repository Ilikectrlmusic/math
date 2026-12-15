"""Log-domain operation counts only. No extreme-scale physical simulation."""
from math import log,ceil,exp,log1p
from pathlib import Path
import sys
import pandas as pd
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'network'/'src'))
from channels import graph,route,verify_by_cut
def prices():
    early=graph('ring',price=.05,k=2)
    later=early+graph('bus',price=.22,k=1)[3:4]
    p=[5]
    for stage in (early,later):
        for j in range(5):assert abs(route(stage,j)[0]-verify_by_cut(stage,j))<1.e-10
        p.append(min(5,4+min(route(stage,j)[0] for j in range(5))))
    assert np.allclose(p,[5,4.3,4.22])
    return p
def simulate(J,alphas,fees):
    lr=J**.5;A=J*lr;logR=lr-log(lr)
    logh0=log(.08);logT=A-lr/2
    L=ceil((logT-logh0)/logR);D=(logT-logh0)/L
    logC=log(16*12)
    count=lambda x:max(0,L-max(0,ceil((x*A+logC-logh0)/D)))
    time=fees[0]*L+sum(count(x)*(b-a) for x,a,b in zip(alphas,fees,fees[1:]))
    K=1
    while 1-1/K<=max(alphas):K+=1
    n=ceil(logT/(K*logR))+1
    logS=n*logR+log1p(-exp(-(n+1)*logR))-log1p(-exp(-logR))
    assert logT-logS>=A*max(alphas)+logC
    axes=2*K*(5+n*fees[-1])
    limit=sum((b-a)*p for a,b,p in zip([0]+alphas,alphas+[1],fees))+2*fees[-1]
    # 3 pilot writes, 1 reset and 4 terminal writes per arm.
    return dict(J=J,stages=L,blocks=K,inner=n,time=time/J,space=axes/J,cost=(time+axes+40)/J,limit=limit)
if __name__=='__main__':
    p=prices()
    rows=[dict(kind=k,**simulate(10**j,a,v)) for k,a,v in [
        ('ring',[.5],p[:2]),('ring_bus',[.5,.8],p)] for j in range(3,10)]
    d=pd.DataFrame(rows);d.to_csv('results/schedule.csv',index=False)
    print(d.to_string(index=False))
    for k,z in d.groupby('kind'):
        assert abs(z.cost.iloc[-1]-z.limit.iloc[-1])<.006
