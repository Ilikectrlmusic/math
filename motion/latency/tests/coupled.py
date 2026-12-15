"""Rational inequalities for five two-joint nonlinear EL systems.
This family was designed for the delayed-bit theorem, not fitted to the TCYB example.
"""
from fractions import Fraction as F
from pathlib import Path
import json
def main():
    q=json.loads(Path('results/late.json').read_text())
    rho=F('1e-7');e=F('1e-5');n=F('1e-15');h=F('1e-8')
    k=F('.00405');A=F('.1');b=F('.01');N=F('1.005');U=F('.5')
    I=F(107)
    assert A*b>k*k and (A+k)/(A*b-k*k)<I and 1+k<N
    assert I*(U+F('.4'))<100
    drift=F('1e-25');res=2*drift
    assert I*(8*k*100+16*k+F('.8'))*rho**4<drift
    mu=F('1e-6');m=1-mu;c=F('.004');t=F(1)+c
    assert t<N
    D=2*N*e+mu+res
    delta=N*e+2*D
    def lower(g):
        val=(1-F('1e-5'))*n/(g+delta+n)
        assert val<mu and 1-F('1e-5')+2*I*res/n<1
        return val*m*m/n
    anylower=lower(F(q['gain']['upper']))
    signlower=lower(1/F(q['centered']['lower']))
    d=drift+2*n/h
    eta=4*d*N
    assert eta<1
    diff=(1+d*N)/(1-eta)
    acceleration=d+4*d*diff+drift
    assert N*(d+4*d*diff)<F('2e-6')
    assert F('.5')-F('.4')-F('.004')>0
    # The load estimate is clipped for quantization. The reference slack
    # at the source is at least .001*.1-.00005.
    assert F('.00005')>F('4e-6')
    assert F('.2')*(F('.999')+c)+k+F('.1')<U
    assert k*(1+c)+F('.02')+F('.1')<U
    movement=3*h*101+acceleration
    assert 2*movement<e
    assert F('.4')*F('.1')+F('.6')*F('.6')+c+movement<1
    cut=F('.08749757923536161');left=F('.41421356237309503');right=F('.4942316059396541')
    def support(A,B,u):return (A*u+B)*(1-u)/(1+u)
    G=F('.999')*min(support(F('.6')-cut,0,left),support(F('.6')+cut,F('-.08'),right))
    J1=1/G;Jf=1+F('.4')*J1;J2=5*(1+F('.021')*J1+F('.2')*Jf)
    coef=(J1+J2)*(movement+n)
    assert coef<1
    row1=(1+k+res/n)/(1-coef)
    row2=(F('.02')+k+res/n)/(1-coef)
    bound=[row1*J1,row2*J2,row2*J1,row1*Jf,row2*Jf]
    upper=max(bound)
    assert anylower<upper<signlower
    floor=lambda v:v*10**10//1/1.e10
    ceil=lambda v:-floor(-v)
    ans=dict(free_lower=floor(anylower),sign_lower=floor(signlower),upper=ceil(upper),
         coordinate_upper=list(map(ceil,bound)),certified_gap=floor(signlower-upper),
         upper_over_lower=ceil(upper/anylower),movement=ceil(movement),pair=ceil(2*movement/e),
         acceleration_error=ceil(acceleration),inverse_loss=ceil(coef),projection_error=ceil(delta))
    print(ans)
    Path('results/coupled_bound.json').write_text(json.dumps(ans,indent=2)+'\n')
if __name__=='__main__':main()
