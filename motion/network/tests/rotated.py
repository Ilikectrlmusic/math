"""Finite bound for the near-best rotated three-direction design.
Only a different input direction and a different fixed terminal left inverse.
"""
from orientation import TRIAL,enc,upper,nominal
from cumulative import (I,F,c,r,X,Y,Z,g,mag,ceilq,product,inputs,cases,floats,
                         Path,json,addv,scale,rows,factors,bound)
from certify import calculate
from minimax import mul,bits,vertex
from functools import lru_cache

TUNED=('.308','-.579','.738','.024','-.0065')
def rotation(t):
    x=(1-t*t)/(1+t*t)
    y=2*t/(1+t*t)
    return [[I(x),I(-y)],[I(y),I(x)]]
def pilot(t):
    s=I('1.73205080756887729','1.73205080756887730')
    assert s.l**2<3<s.r**2
    rays=mul(rotation(t),[[-F(3,2),-F(3,2),3],[F(3,2)*s,-F(3,2)*s,0]])
    return list(zip(*rays))
def verify_motion(t):
    W=pilot(t)
    def eval_variation(a):
        z=[x+a*y for x,y in W]+[I(0)]
        return sum(mag(x-y) for x,y in zip(z,z[1:]))
    variation=max(eval_variation(a) for a in (1,-1))
    # Keep the original proof's variation bound. The drift term also needs checking.
    # For a sign z, the sum of absolute projected step drifts is at most
    # sum_i (|w_i1|+|w_i2|); use an explicit substitution below.
    drift=sum(mag(x)+mag(y) for x,y in W)
    nu,steps,amax=inputs(cases[3])
    old=calculate(nu,steps,amax)
    pd=old['pilot_drift']
    actual=F(2,27)*(variation*nu/steps[0]+drift*pd)
    assert actual<=old['dB']
    # Every prefix sum before the last direction has Euclidean length 3 identically.
    assert old['passed']
    return old,variation,actual

def coefficients():
    a=rows()
    o=[0,1,-1,0,0,0]
    initial=['.66','-.345','.90','.033','-.0044']
    return [addv(row,scale(F(b)-F(z),o)) for row,b,z in zip(a,initial,TUNED)]
def weighted(pairs,matrices):
    # Max of a convex function in the inertia matrix over an enlarged independent box.
    ans=0
    for m in matrices:
        total=0
        for R,S in pairs:
            for j in (0,1):total+=mag(R*m[0][j]+S*m[1][j])
        ans=max(ans,total)
    return ans
def operator_bounds(t,tau):
    # Cumulative normalized design includes a time tau before leg 1.
    # First row phi = [1/3,0,-(1+tau)/(3*(3+tau))].
    s=I('1.73205080756887729','1.73205080756887730')
    k=1/(3+tau)
    phi=mul(rotation(t),[[F(1,3),0,-(1+tau)*k/3],
                     scale(I(1)/(3*s),[-1,2,-1])])
    # Row 2 after eliminating time: (-t1+2*t2)/(3+tau)=1
    coeff=coefficients()
    target=[vertex(th,p) for th in c['theta'] for p in bits]
    ma=[0]*5;mb=[0]*5;mh=0;num=0
    for m,(x,y,b) in enumerate(factors()):
        if m//32!=3:continue # selected reference arm 4
        num+=1
        def line(t):return addv(scale(t[0],phi[0]),scale(t[1],phi[1]))
        K=[[bound(h) for h in row] for row in [line(x),line(y),addv([0,0,k],scale(-1,line(b)))]]
        mh=max(mh,sum(mag(t) for row in K[:2] for t in row))
        for j,row in enumerate(coeff):
            pairs=[tuple(bound(sum(row[2*i+a]*K[i][p] for i in range(3))) for a in (0,1))
                          for p in range(3)]
            ma[j]=max(ma[j],sum(mag(z) for pair in pairs for z in pair))
            mb[j]=max(mb[j],weighted(pairs,target))
    assert num==32
    return [ceilq(z) for z in ma],[ceilq(z) for z in mb],ceilq(mh)
def main():
    q,var,dB=verify_motion(TRIAL)
    nu,steps,amax=inputs(cases[3]);H=sum(steps[1:])
    ma,mb,mh=operator_bounds(TRIAL,3*steps[0]/H)
    u=q['terminal'];T=F('36e-6');rho=F('1e-4');eps=F('1e-6')
    # E uses only the endpoints of the three long legs, not the entire follower path.
    end=max(a['end']*eps for a in q['rec'] if a['j']==3)
    delta=mh*(q['Om']*T+end+nu)/H
    assert delta<1
    A=u['accel']+2*nu/min(steps)
    dq=F('.557')*T+nu
    size=T/H*(3*dq*A+(3+3*g)*dq+6*(rho+nu))
    eta=max(ma)*size/(1-delta)
    assert eta<1
    rem=6*q['c']*F('.557')*T*nu/H+T/H*(u['readings']+u['quad']+
        3*q['c']*nu*2*nu*(1/min(steps)-1/min(steps[1:])))
    B=max(ai*rem+bi*nu/H for ai,bi in zip(ma,mb))/(1-delta)/(1-eta)*rho/nu
    assert B<F('16.78')
    report=floats(dict(t=str(TRIAL),root=4,weight=TUNED,variation=var,dB=dB,
        dB_limit=q['dB'],ma=ma,mb=mb,mh=mh,leg_end=end,delta=delta,eta=eta,
        rem=rem,scaled_ceiling=ceilq(B),absolute_ceiling=ceilq(B)/10**4,
        motion=q['velocity'],vabs=q['vabs']))
    print(report,flush=True)
    Path('results/rotated.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
