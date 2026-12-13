"""Sharp hold-time converse on the TCYB parameter boxes and a matching
whole-window construction. All comparisons before printing use rationals.
"""
from box import (F,I,c,table,cap,tables,T,sv,rho,eps,nu,remainder,r,ceilq,
                 terminal,physical_norms,floats,one_norm,inverse,gain,ceiling,target_set)
from first_hold import X,Y,Z,g,C1,C2,prove
from pathlib import Path
from itertools import product
import json

def radii():
    out=[]
    for a,b,k,f,e in c['theta'][3:]:
        x=a*(1-r);y=b*(1-r);z=k*(1+r)*Y
        out.append((g*r*((y+z)*f*X+(x+z)*e*Z)/(x*y-z*z)).l)
    return out
def no_hold(t):
    # Source-independent rate of change of the difference of two remainders.
    R=radii()
    lost=[]
    for i,rad in enumerate(R,3):
        q=tables[i];inv=q['inv'];d=q['c'];l=q['grav']
        L=inv*(3*d*t*(sv+rho)+3*d*t*(sv+rho*(1+sv*t))+
                (3*d*sv**2+l)*t*t/2+6*d*sv*t)
        drift=inv*2*r*l*sv*t*t/2
        assert L<1
        # The first acceleration component of either centered force has
        # magnitude <=.70 by first_hold, second <=.82.
        z=(2*F('.82')*t+drift)/(1-L)
        lost.append(L*z+drift)
    return (sum(R)*t-sum(lost)/2)/eps

def force(pts,dd,mu):
    force=[]
    for j,(p0,p1) in enumerate(zip(pts,pts[1:])):
        dt=p1[2]-p0[2]
        dx,dy=[(p1[k]-p0[k])/dt for k in (0,1)]
        worst=F(0)
        for ia,(a,b,k,f0,e) in enumerate(c['theta']):
            for sa,sb,sc in product((-1,1),repeat=3):
                aa,bb,cc=[x*(1+r*t) for x,t in zip((a,b,k),(sa,sb,sc))]
                off=bb+cc*Y
                u1=(aa+bb+2*cc*Y)*dx+off*dy+cc*C1+g*(f0*X+e*Z)
                u2=off*dx+bb*dy+cc*C2+g*e*Z
                err=g*r*(f0*X.r+e*Z.r)+tables[ia]['norm']*(dd[j]+dd[j+1])/dt
                worst=max(worst,max(abs(u1.l),abs(u1.r),abs(u2.l),abs(u2.r))+err)
        force.append(ceiling(worst))
    return force

def motion(h=F('.65458'),w=F('1.5'),z=F('16'),last=F('99.5')):
    prove()
    rr=json.loads(Path('results/first_hold.json').read_text())
    upper=lambda k:F(rr[k][1],rr[k][2])
    R=max(upper('r4'),upper('r5'))
    assert F('.7')<R<F('.82')
    beta=upper('beta')
    n=nu/eps;D=cap['dev'];K=cap['binv']
    r1=remainder(h*eps,eps)/eps
    r2=remainder(2*h*eps,eps)/eps
    first=h*beta+2*r1
    second=2*(D*(h*R)+(1+D)*(n+r1))
    # Stage one observes x1, zeroes at t2; then use the new intercept estimate.
    p=target_set(-w,[3*h,4*h,5*h])
    m=target_set(-z,[F('4.4'),F('5.8'),F('7')])
    f=[(last*x,last*y,F(t)) for (x,y),t in zip([(1,1),(-1,-1),(-1,1),(1,-1)],
                     ['13.3','26.0','30.7',36])]
    A,B=inverse(p),inverse(m)
    p0=remainder(5*h*eps,3*eps)/eps
    p1=remainder(m[-1][2]*eps,(z+1)*eps)/eps
    p2=remainder(T,rho)/eps
    bias=(D*second+(1+D)*(n+r2))/(2*h)
    d0=D*w+5*h*bias
    k0=gain(A)*K
    delta=(n+p0)*k0
    assert delta<1
    alpha=(k0*(z+m[-1][2]*bias)+m[-1][2]*sum(map(abs,A[2])))/(1-delta)
    d1=alpha*(n+p0)
    delta1=(d1+p1+n)*gain(B)
    assert delta1<1
    mul=max(one_norm(pt,B) for pt in f)/(1-delta1)
    d2=mul*(n+p1)
    pair=max(h*beta+2*r2,2*(max(second,d0)+p0),2*(max(d0,d1)+p1),2*(max(d1,d2)+p2))
    print('feasibility metrics',*[round(float(q),9) for q in
       (first,second,r1,r2,bias,d0,d1,d2,p0,p1,p2,pair)],flush=True)
    # Targets join zero,zero,zero, pilot triangle, second triangle and terminal pairs
    assert pair<1 and h*R+r2<1 and w+max(second,d0)+p0<3 and last+max(d1,d2)+p2<100
    pts=[(F(0),F(0),F(0)),(F(0),F(0),h),(F(0),F(0),2*h)]+p+m+f
    dd=[F(0),h*R,second]+[d0]*3+[d1]*3+[d2]*4
    dt=[b[2]-a[2] for a,b in zip(pts,pts[1:])]
    assert min(dt)==h and last>z>w
    A0=max((max(abs(q[k]-p[k]) for k in (0,1))+e+g0)/s
           for p,q,e,g0,s in zip(pts,pts[1:],dd,dd[1:],dt))
    O=max(q['inv']*(3*q['c']*sv*T*A0+(3*q['c']*sv**2+q['grav'])*sv*T+
                    6*q['c']*sv*rho) for q in tables)
    peaks=force(pts,dd,mu=n)
    return dict(first=first,cross=h*beta+2*r2,second=second,rems=[r1,r2,p0,p1,p2],
             bias=bias,pivots=[delta,delta1],amplification=[alpha,mul],d=[d0,d1,d2],
             hmin=h*eps,hmax=max(dt)*eps,terminal=d2+p2,velocity=pair,torque=max(peaks),force=peaks,
             vabs=(last+max(d1,d2)+p2)/100,position=T*eps*pair/F('3e-8'),qabs=T,
             last=last,times=[q[2] for q in pts[1:]],acc=A0+O)
def main():
    t=F('.65465')*eps
    upper=no_hold(t)
    assert upper>1
    m=motion()
    result=dict(motion=m,terminal=terminal(m,physical_norms()),infeasible_time=t,
                 required_pair_lower=-ceiling(-upper),gap_ppm=ceiling((t/m['hmin']-1)*10**6))
    print(json.dumps(floats(result),indent=2))
    Path('results/full_hold.json').write_text(json.dumps(floats(result),indent=2)+'\n')
if __name__=='__main__':main()
