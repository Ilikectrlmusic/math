"""Exact finite bounds using the same two-joint boxes as coupled.py.
Fractions throughout. No fitted constants from simulated observations.
"""
from fractions import Fraction as F
from pathlib import Path
import json
U=F('.5');k=F('.00405');I=F(107);N=F('1.005')
q=F('.999');a=F('.1');g=F('.4');c=F('.004')
eta=F('.4');x=F('.2')
cut=F('.08749757923536161')
turn=(F('.41421356237309503'),F('.4942316059396541'))
n=F('1e-10');eps=F('1e-5');mu=F('1e-6')
h,H,B=map(F,['2.5e-8','1.3e-5','.00036'])
d1,d2=F('.06'),F('.094')
def lo(x):return (x*10**13//1)/1.e13
def up(x):return -lo(-x)
def cert(rho,noise=n,small=h,verbose=False,adaptive=False):
    n=noise;h=small;h4=rho**4
    info=json.loads(Path('results/late.json').read_text())
    cap=lambda A,t:I*h4*((2*k*A+g/2)*t*t+2*k*t)
    def low(T):
        # projecting the exact dynamics on l, all legal source controls, |X|<=1
        D=2*N*eps+mu+cap(100,1)*N
        delta=N*eps+2*D
        alpha=1-mu
        rate=I*h4
        L=rate*(48*k+2*g)
        assert L<1
        # lambda*(T+delta)/(1-lambda) + rate*(32k+2)*lambda + L*n <=n
        lam=n*(1-L)/(T+delta+n+rate*(32*k+2))
        assert lam<mu
        return lam*alpha**2/n,delta
    lower,delta=low(F(info['gain']['upper']))
    baseline,_=low(1/F(info['centered']['lower']))
    def drift(t):return cap(F('1.1'),t)
    t1=3*h;t2=3*(h+H);t3=3*(h+H+B)
    assert t3<F('.01')
    E=2*n/h+cap(100,t1)
    if not adaptive:
        r1=F('1.7');r2=F('1.2')
        peak=max((r2+k*r1/a)/(F('.01')-k*k/a),
                 (r1+k*r2/F('.01'))/(a-k*k/F('.01')))
        pilot=h*peak+t1*cap(100,t1);early=pilot
        assert 4*N*E<1
        p1=3*E/(1-4*N*E)
    else:
        smallb=F('.01')-k*k/a
        z=F('.1')+k
        assert F('.1')+k*g/F('.9')<=z
        vmax=z/smallb;beta=F('.0165');kick=F('.02');A=F('.25')
        err=n/h+cap(100,h)
        assert beta*(vmax+err)+kick<U and beta<2*smallb
        bound2=max(z/beta,kick/smallb)+k*A/(a*smallb)+4*err
        bound3=max(9*z/(8*beta),2*kick/smallb,
                max(0,2*beta/smallb-3)*vmax+2*kick/smallb)+5*err
        assert max(bound2,bound3)<8
        # For axis 1 use the first row directly at all three endpoints.
        assert max(3*g/F('.9')+A/F('.9'),3+A/a)+k*vmax/a<8
        early=h*max(vmax,8)+t1*cap(100,t1)
        assert early*2<eps
        pilot=h*8+t1*cap(100,t1)
        assert k*d1+F('.02')+a<F('.125')
        assert g+d1+k<U and U/A<F('.125')/kick
        assert 2*N*E/kick<1
        p1=(1+2*F('.125')/kick)*E/(1-2*N*E/kick)
    assert g+d1+k+N*p1<U and F('1.1')>1+p1
    m1=pilot+3*H*(p1+drift(t2))
    def K(b,X,Y):
        return (1+X/b)/2+max((1+X/b)/2,Y)
    def next_bound(b,prev,X,Y,dt,t):
        E=2*n/dt+drift(t)
        assert prev+E<b
        return K(b,X,Y)*E/(1-(prev+E)/b)
    p2=next_bound(d1,p1,d2,1,H,t2)
    assert g+d2+k+N*p2<U and F('1.1')>1+p2
    m2=m1+3*B*(p2+drift(t3))
    assert 2*m2<eps
    # The commanded prefix goes to (.2*.0999-.004*.2-shift, .2).
    shift=q*a*t3-(d1*H+d2*B)
    assert 0<shift<F('.0001')
    fix=(m2+n)/(x-t3)
    vmax=x/(x-t3)
    slope1=q*a-c*vmax
    assert 0<slope1<q*a and vmax+fix<F('1.02')
    def p3(X,Y):return next_bound(d2,p2,X,Y,B,t3)
    extrap=p3(F('.6'),F('1.02'))
    prefix=p3(F('.11'),F('1.02'))
    # For scalar component y with |y+f|<=U, |y|<=.6, desired d=(q*y-c*Z,Z).
    # Inertia a_source<=1 loses .004*(1-a)*|Z|, paid by the extra load margin.
    assert c*F('1.02')<q*a
    assert (1-q)*a>F('.00005')*F('1.02')+N*(fix+extrap+p3(0,0))
    assert F('.2')*F('.6')+k*F('1.02')+a+N*extrap<U
    assert k*F('.6')+F('.02')*F('1.02')+a+N*extrap<U
    assert F('.6')>q*(U+cut)+c*F('1.02')+fix
    assert F('1.1')>F('1.02')+extrap
    end_x=n+(x-t3)*(prefix+drift(1))
    movement=end_x+(1-x)*(extrap+drift(1))
    assert 2*max(m2,movement)<eps
    assert (a*eta+(1-eta)*(U+cut)+c*x+shift+eps)<F('.4')
    # regression inverse in the L-infinity row norm, three terminal readings
    def distance(sign,u):
        A=F('.6')-sign*cut;C=F('-.04')+sign*F('.04')
        return (q*(A*u+C)-shift)*(1-u)/(1+u)
    G=min(distance(1,turn[0]),distance(-1,turn[1]))
    ja=1/G;jf=1+F('.4')*ja;jb=5*(1+F('.021')*ja+F('.2')*jf)
    # Piecewise linear interpolation of normalized velocity and explicit
    # correction of the c, f, g columns by time integrals of degree <=4.
    interpolation=n+max(cap(100,t1)*h,drift(1))/2
    residual=h4*((48*k+2*g)*interpolation+(64*k+g)*h4)
    # Each row includes at most one c column and one load column, whose
    # coefficients have absolute value <=32*rho^4 and 2*rho^4 respectively.
    # Use the same envelope for the infinity operator perturbation.
    loss=(movement+n)*(ja+jb)+34*h4*max(ja,jf,jb)
    assert loss<1
    b1=(1+k+residual/n)/(1-loss)
    b2=(F('.02')+k+residual/n)/(1-loss)
    bounds=[ja*b1,jb*b2,ja*b2,jf*b1,jf*b2]
    high=max(bounds)
    if verbose:print('ratio',float(high/lower),'bounds',float(lower),float(high),float(baseline))
    assert lower<high<baseline
    return dict(time=float(rho),noise=float(n*rho),minimum_hold=float(h*rho),
         p=[up(z) for z in (p1,p2,prefix,extrap)],m=[up(z) for z in (pilot,m1,m2,end_x,movement)],
         pair=up(2*max(early,m2,movement)/eps),reset=up(fix),shift=up(shift),
         projected=up(delta),det=lo(G),interpolation=up(interpolation),
         correction_residual_fraction=up(residual/n),loss=up(loss),
         lower=lo(lower),upper=up(high),sign_lower=lo(baseline),gap=lo(baseline-high),
         coordinates=[up(y) for y in bounds])
if __name__=='__main__':
    ans=cert(F('.01'),verbose=True)
    Path('results/millisecond.json').write_text(json.dumps(ans,indent=2)+'\n')
    print(ans)
    more=cert(F('.01'),small=F('4.72656e-7'),adaptive=True,verbose=True)
    Path('results/hold.json').write_text(json.dumps(more,indent=2)+'\n')
    print(more)
