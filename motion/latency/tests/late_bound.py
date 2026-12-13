"""Nonasymptotic comparison against *any* protocol using the sign partition
on the noiseless witness family, and any unconstrained binary partition."""
import json
from fractions import Fraction as Q
from pathlib import Path
from alphabet import e,n,mu,w,t,U,kl,kh

def main():
    par=json.loads(Path('results/late.json').read_text())
    val=lambda k,i:Q(par[k][i])
    E=3*n/t
    da=E/(1-E);df=U*da+n/(2*t*(1-E))
    margin=Q('1e-15')
    assert da+2*df+margin < w*U/5
    slope_error=10*(da+df)
    # For both sign and biased designs. Two initial pilots, then prefix.
    obs=7*2*t+slope_error
    assert 24*t+2*slope_error<e
    assert Q('.4')*Q('.1')+Q('.6')*Q('.6')+obs<1
    # Explicit rational policy: fixed decimal cut and left/right switches.
    cut=Q('.08749757923536161')
    left=Q('.41421356237309503')
    right=Q('.4942316059396541')
    def support(A,B,u):return (A*u+B)*(1-u)/(1+u)
    attained=min(support(Q('.6')-cut,0,left),support(Q('.6')+cut,Q('-.08'),right))
    assert attained>val('gain','upper')-margin and attained<val('gain','upper')
    explicit=1/((1-w)*attained-obs-n)
    assert 1+(Q('.4')+obs+n)*explicit<explicit
    # Project the receiver curve separately on the shared prefix and each suffix.
    # Each projected increment differs by <=2e+mu, and the source and scaled receiver
    # differ by <=e+mu (|x_receiver|<=1).
    loss=e+mu+2*(2*e+mu)
    general=(1-mu)/(val('gain','upper')+loss+n)
    sign=(1-mu)/(1/val('centered','lower')+loss+n)
    assert max(general,sign)*n<mu and general<explicit<sign
    lo=lambda x:(x*10**9//1)/1e9
    hi=lambda x:-lo(-x)
    ans=dict(free_lower=lo(general),explicit_upper=hi(explicit),sign_lower=lo(sign),
             separation=lo(sign-explicit),ratio=hi(explicit/general),loss=hi(loss),motion_error=hi(obs))
    print(ans)
    Path('results/late_finite.json').write_text(json.dumps(ans,indent=2)+'\n')
if __name__=='__main__':main()
