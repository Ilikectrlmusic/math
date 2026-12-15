"""Exact polynomial checks for the uniform upper obstruction, 2 < w <= 3."""
from identities import w,q,r,B,C,Z,S,R0,alpha,tau,sig,sig1,sig2,sig3,F,pos,sy
Q=sy.Rational
x=w-2
s=sig1
delta=F(1+q-(1-q)*C)
f=F(1-B/sig+q*(B/sig-q))
e2=s+sig2-2
e3=e2+sig3-1
gap= (sig**3-1)*q*R0-q*delta/(1-q)
u=Q(43,20);v=Q(23,10)

def main():
    checks=[]
    for name,expr in [
        ('mixed return',C-F(q*(1-B)/(r-q))),
        ('H/L invariance',(1-r)*C-B),
        ('C_max_slope',(Q(3,2)-C)/x),
        ('negative L',R0-q*(1+C)),
        ('R positive',R0),
        ('q alpha',C-alpha*q),
        ('tau2',Q(1,10)-q*q*alpha),
        ('s exceeds tau2',s-Q(1,10)),
        ('B/q',B/sig-q),
        ('sigma',F((sig-1)/x)-Q(79,100)),
        ('b2',F((sig2-1)/x)-Q(1,2)),
        ('e3',F((e3-delta/(1-q))/x)-Q(7,10)),
        ('half d2',F((e2/2+gap)/x)-Q(1,100)),
        ('gap positive',F(gap/x)-Q(1,100)),
        ('positive pref slope',B-q*q),
        ('cap ratio', (1+q)/(1-q)-q*(1-B)/(r-q)),
        ('alpha positive',alpha),
        ('s<1',(1-s)/x),
        ('t(q) upper',B/q-q/(1-q*q)),
        ('gap/small d2',F((e2*q+gap)/x)-Q(1,100))]:
        checks.append(pos(name,F(expr),2,3))
    checks.append(pos('all d2',F((e2+gap)/x)-Q(1,100),u,3))
    checks.append(pos('a=1 full H2',r*r*R0/q-q*C-(1-s)*delta/(1-q*q),v,3))
    for z,wmax in [(Q(1,2),u),(Q(1,1),v)]:
        checks.append(pos('reflection H1 '+str(z),z*q-delta-q*q*(q*z+C)/B,2,wmax))
        checks.append(pos('joint flip '+str(z),f*z*q-delta-Q(1,250),2,wmax))
    assert all(checks)

if __name__=='__main__':main()
