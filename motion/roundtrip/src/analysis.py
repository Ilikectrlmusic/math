"""Point estimates from numerical two-dimensional envelopes, plus exact price examples."""
import numpy as np
from scipy.optimize import minimize_scalar
from fractions import Fraction as F
from pathlib import Path
import pandas as pd
import json
from envelope import value,costs,threshold,directed
from teams import silent
from budget import critical

def envelope(L,t,method,n=241):
    D=(L-1)/(L+1)
    x,y=np.meshgrid(np.linspace(.5,D,n),np.linspace(.5,D,n))
    slope=1-costs(x,y,D)
    w=value(x,y,t,policy=method)
    def score(z):return max(1+z,(w*(1+slope*z)).max())
    z=minimize_scalar(score,bounds=(0,1),method='bounded',options={'xatol':1e-12}).x
    z=min([0.,z],key=score)
    return .5/score(z),2*z*L/(L-1)

def relax(L,t):
    D=(L-1)/(L+1)
    beta=D/(1-t+t*D)
    w=(1+t+2*beta)/(t+beta*L)
    C=1+t*(1-w)
    return (1+1/C)/4

def check():
    L=F(67,20);D=(L-1)/(L+1)
    split=(3-(L-2)**2)/2
    def late(t):
        m=2*(L-1)-2/t
        psi=(L*m-2*t*(L-1)+1-t)/(L*(1-t))
        return 2*L*max(1,m,psi)
    assert split==F(471,800)
    t=F(3,5);H=relax(L,t);C=1/(4*H-1);z=1/(2*H)-1
    # Uniform directed estimates for the finite cap boundary theorem.
    assert C<F('1.0014') and z<F('.0007') and 2*z*L/(L-1)<F('.002')
    assert L*(1-F('.0014')/split)>F('3.34')
    assert (7+F('.002'))/(2*(1-z))<F('3.51')
    lim=1+(2*L-2*t)*F('2.34')-L*F('2.0028')/split-(1-split)*F('2.51')
    assert lim>F('1.44')
    assert D*(1-D)*F('.29')*(1-z)/2>C*z
    assert 2*(1+z)*L+F('.002')<7
    assert (1+t-2*t*F('.99'))<1
    out=dict(L=str(L),boundary=str(split),left=str(2*L),right_limit=str(late(split)),
             end_wait=str(L/(L-1)**2),contradiction=str(lim))
    for p in [F('.59'),F('.6')]:
        out[str(float(p))]=dict(full_cap=str(late(p)),relaxed=str(relax(L,p)),
                   fractional_loss=str(1-2*relax(L,p)))
    print('rational checks',out)
    Path('results/price_exact.json').write_text(json.dumps(out,indent=2)+'\n')

def main():
    check()
    rows=[]
    for p in [.64,.65,.66]:
        for method in ['blind','wait','fixed','mix','sim']:
            scores=[envelope(9,p,'adaptive' if method=='mix' else method,n) for n in [201,601]]
            h,u=scores[1]
            rows.append([9,p,method,h,u,scores[0][0],h-scores[0][0]])
    d=pd.DataFrame(rows,columns=['L','t','policy','ratio','u','coarse','change'])
    d.to_csv('results/fixed_inputs.csv',index=False)
    print(d.to_string(index=False))
    lines=[]
    for t in sorted(set(np.r_[np.linspace(0,1,101),.58875,.58875001,3.35/(2.35**2),.00000001])):
        k,kind=critical(3.35,t)
        h,u=envelope(9,t,'adaptive',101)
        hf,_=envelope(9,t,'fixed',101)
        lines.append([t,k,kind,threshold(t),h,hf,silent(9),relax(3.35,t)
            if .58875<=t<=.6 else np.nan])
    pd.DataFrame(lines,columns=['t','peak','regime','threshold','adaptive','fixed','silent','relaxed']).to_csv(
         'results/curves.csv',index=False)

if __name__=='__main__':main()
