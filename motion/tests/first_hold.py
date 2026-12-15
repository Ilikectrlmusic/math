"""Exact rational interval arithmetic. No use of the simulation or of a floating-point LP.
Certify a first-action minimax value and a finite-epsilon two-sided feasibility test.
"""
from fractions import Fraction as F
from math import factorial
from itertools import product
from pathlib import Path
import json
def iv(x):
    return x if isinstance(x,I) else I(x)

class I:
    def __init__(self,l,r=None):
        self.l=F(l)
        self.r=self.l if r is None else F(r)
        assert self.l<=self.r
    def __neg__(self):return I(-self.r,-self.l)
    def __add__(self,y):
        y=iv(y)
        return I(self.l+y.l,self.r+y.r)
    __radd__=__add__
    def __sub__(self,y):return self+(-iv(y))
    def __rsub__(self,y):return -self+iv(y)
    def __mul__(self,y):
        y=iv(y)
        z=[a*b for a in (self.l,self.r) for b in (y.l,y.r)]
        return I(min(z),max(z))
    __rmul__=__mul__
    def __truediv__(self,y):
        y=iv(y)
        assert y.l>0
        return self*I(1/y.r,1/y.l)

def trig(t,k):
    assert 0<t<1 and k in [0,1]
    f=lambda j:(-1)**j*t**(2*j+k)/factorial(2*j+k)
    a=sum(f(i) for i in range(13))
    return I(a+f(13),a)

def fixed(x,n=12):
    z=iv(x);s=10**n
    # integer endpoints / scale, outward rounded.
    return [(z.l*s)//1,-((-z.r*s)//1),s]

c=json.loads(Path('config.json').read_text(),parse_float=F)
x,y=[sum(a)/5 for a in zip(*c['y0'])]
v,w=[sum(a)/5 for a in zip(*c['x0'])]
X,Y,Z,S=trig(x,0),trig(y,0),trig(x+y,0),trig(y,1)
g=c['g'];r=F(1,20);pm=[-1,1]
C1=-S*(2*v*w+w*w);C2=S*v*v
rho=F(1,10000);eps=F(1,10**6);Hlo=F(650,10**9);Hhi=F(660,10**9)

def prove():
    positive=[];zeros=0;R=[]
    for ix,(a0,b0,c0,f0,e0) in enumerate(c['theta']):
        al,bl,cl,ch=a0*(1-r),b0*(1-r),c0*(1-r),c0*(1+r)
        ah,bh=a0*(1+r),b0*(1+r)
        assert al*bl>ch*ch and ch<=F('.56')
        invmax=(ah+2*bh+3*ch)/(al*bl-ch*ch)
        assert invmax<4 and 3*ch+g*(f0+2*e0)*(1+r)<34
        j0=bl+ch*Y;i0=al+bl+2*ch*Y
        rad=(j0*g*r*f0*X+(i0-j0)*g*r*e0*Z)/(i0*bl-j0*j0)
        if ix in (3,4):
            R.append(rad)
            assert rad.l>F('.70')
        for sa,sb,sf,se,k,sign in product(pm,pm,pm,pm,range(2),pm):
            K=rad if (k==1 and ix>=3) else I('.7')
            a,b=a0*(1+r*sa),b0*(1+r*sb)
            def poly(q):
                t=cl+(ch-cl)*q
                j=b+t*Y;i=a+b+2*t*Y
                # Command equals F(c+,f0,e0) evaluated on the starting state.
                U1=(ch-t)*C1-X*g*f0*r*sf-Z*g*e0*r*se
                U2=(ch-t)*C2-Z*g*e0*r*se
                num=b*U1-j*U2 if k==0 else i*U2-j*U1
                return K*(i*b-j*j)-sign*num
            z0,zh,z1=poly(0),poly(F(1,2)),poly(1)
            zmid=2*zh-(z0+z1)/2
            if ix>=3 and k==1 and sa==sb==-1 and sf==sign and se==-sign:
                # Algebraic identity at c=c+: K*det = j*g*r*f0*X + (i-j)*g*r*e0*Z
                # and sign * num is exactly the same expression.
                assert z1.l<=0<=z1.r
                zeros+=1
                positive.extend([z0.l,zmid.l])
            else:
                positive.extend([z0.l,zmid.l,z1.l])
    assert zeros==4 and len(positive)+zeros==960
    assert min(positive)>0
    beta=R[0]+R[1]
    rem=lambda h:4*(12*F('.56')*rho+17*h)
    low=Hlo*(beta+2*rem(Hlo))/eps
    high=Hhi*(beta-2*rem(Hhi))/eps
    assert low.r<1 and high.l>1
    # First-exit bootstrap for the feasible command, then integrate pair velocities.
    assert Hlo*(max(t.r for t in R)+rem(Hlo))<rho
    assert Hlo*eps<F('3e-8') and Hlo<1
    report=dict(format='[lower numerator, upper numerator, common denominator]',
        beta=fixed(beta),coefficient=fixed(I(1)/beta),r4=fixed(R[0]),r5=fixed(R[1]),
        eps=str(eps),rho=str(rho),finite_feasible_ns=650,finite_impossible_ns=660,
        relative_upper_650=fixed(low),relative_lower_660=fixed(high),
        positive=len(positive),identical_zeros=zeros,min_positive=fixed(min(positive)))
    Path('results/first_hold.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,ensure_ascii=False,indent=1))
if __name__=='__main__':prove()
