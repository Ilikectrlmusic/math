"""Symbolic positivity tests for the proposed long-chain obstruction."""
import sympy as sy
from sympy import factor as F
w,x=sy.symbols('w x',positive=True)
q=1/(1+w*w)
r=(w-1)/(w*w+w-1)
B=1/(w-1)
C=(2*w-1)*(w*w-2)/(w*w*(w-1)**2)
Z=(w-1)**2/(w*w+2*w-1)
S=2+2*Z
X=2*Z*C
Y=X-S/2
D=q/(1-q)
half=sy.Rational(15,2)
R0=(1-q)*C-q
sig=r/q
sig1=F(B*(1+sig)-1)
sig2=F(B*sig**2)
sig3=F(B*sig**3)
T=F(r*r*R0/q)
alpha=F((r-q*B)/(r-q))
tau=2*q*q/(1-q*q)
p=3*r/4
g=F((1-p*p/q-(1-q)/(4*Z)*p/q*(4-(1+p)*S/(1-p)))/(1-p*p))
t=F(p*p/(q*(1-p*p)))
def pos(name,f,a=3,b=None):
    u=x+a if b is None else (a+b*x)/(1+x)
    expr=sy.cancel(F(f).subs(w,u))
    num,den=expr.as_numer_denom()
    A,B1=(sy.Poly(obj,x).all_coeffs() for obj in (num,den))
    if den.subs(x,0)<0:A,B1=[-v for v in A],[-v for v in B1]
    ok=min(A)>=0 and min(B1)>=0 and A[-1]>0 and B1[-1]>0
    print(name,len(A)-1,len(B1)-1,'OK' if ok else 'failed',flush=True)
    if not ok:print(F(f),A,B1,flush=True)
    return ok
def h_H(m,b):return F((S-(1-m)*(b-Y))/(4*Z))
def l_L(m,b):return F(((1-m)*(Y-b)-m*S)/(4*Z))
def equalities():
    d,mu=sy.symbols("d mu")
    def H(u,v):return 2+4*Z*u*(1-d)/(1-q)*v
    def L(u,v):return -2+4*Z*u*(1-d)/(1-q)*v
    h=h_H(p,H(-1,q/p))
    l=l_L(p,L(-1,p)).subs(d,q*d+mu)
    for name,f in [
        ("H+",h_H(q,H(1,q))-q*d),
        ("H-",h_H(r,H(-1,q/r))-((1-r)*C-B*d)),
        ("H- full",h_H(q,H(-1,1))-(1+q-d)),
        ("L+",l_L(r,L(1,q/r))-B*d),
        ("L-",l_L(q,L(-1,q))-R0-q*(1-d)),
        ("reflection criterion",h-l-((1-p)*q*(1-p*p)/(p*(1-q)))*(g+t*mu-d)),
        ("h minimum",h.subs(d,1)-q-(p-q)*(2-Y)/(4*Z)),
        ("l maximum",l_L(p,L(-1,p)).subs(d,0)-(1-p)*C+h_H(p,H(1,p)).subs(d,0)),
        ("fixed-point correspondence",1/((1-q)/q*B+1)-r)
        ]:
        assert sy.cancel(f)==0,(name,F(f))
        print(name,'identity OK',flush=True)
def main():
    equalities()
    out=[]
    for name,f in [
        ('Y<2',2-Y),('hplus_p',h_H(p,2+4*p*Z/(1-q))),('C<1',1-C),('C positive',C),('lmin',R0-q*(1+C)),
        ('p>q',p-q),('Hmax',C*(1-r)-B),('alpha q < C',C-alpha*q),('tau',tau-alpha*q*q),
        ('sig2',sig2-1),('sig1',sig1-tau),
        ('3-term',sig1+sig2-2/(1-q*q)),
        ('4-term',sig1-tau+sig2-1+sig3-1-1-C),
        ('at k=4',sig1-tau+sig2-1+sig3-1+B*sig**4-1-4-C),
        ('growth',B*sig**5-2),
        ('J3',r**3*R0-q**3*C),('t',B/q-t),('sig1<1',1-sig1),
        ('B-sig1',B-sig1),('ell_r0',B),('gap g',g)]:
        out.append(pos(name,f))
    out.append(pos('full second arm',sig1*g+T-g-q*C,3,half))
    out.append(pos('smaller interval second arm',sig1*g+T-C+B*(1+q-g),half))
    assert all(out)
if __name__=='__main__':main()
