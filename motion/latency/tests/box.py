"""Real-arithmetic enclosures for the five physical boxes, using rational endpoints.
All decimal comparisons are made before conversion to printed floating point.
Run from motion/latency. See notes/box.md. No numerical ODE library is used.
"""
from pathlib import Path
import sys,json
from itertools import product
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'network'/'tests'))
from certify import F,I,c,table,X,Y,Z,C1,C2,g,r,mag,ceilq,floats,v,w
from sympy import Matrix
rho=F('1e-4');eps=F('1e-6');nu=F('1e-8');T=36*eps
sv=F('.557');cf=F('.325')
assert max(v,w)+2*rho<sv
tables=[table(tuple(p)) for p in c['theta']]
cap={k:ceilq(max(h[k] for h in tables)) for k in tables[0]}
def ceiling(q):return ceilq(q,10**13)
def trunc(q):return I(-ceiling(-q.l),ceiling(q.r)) if isinstance(q,I) else I(q)
def physical_norms():
    # A linear extension of the inverse physical map off the symmetric subspace.
    C0=[[1,-1,-1,1],[0,0,0,1],[0,I(1)/Y,0,-I(1)/Y]]
    skew=[0,1,-1,0]
    C=[[trunc(q-F(l)*t) for q,t in zip(row,skew)] for l,row in zip(['.3','-.4','.82'],C0)]
    maxima=[]
    for a,b,k,f,e in c['theta']:
        acc=[F(0)]*5
        for signs in product((-1,1),repeat=3):
            aa,bb,kk=[p*(1+r*s) for p,s in zip((a,b,k),signs)]
            z=trunc(kk*Y)
            m=[[aa+bb+2*z,bb+z],[bb+z,I(bb)]]
            for j,row in enumerate(C):
                # row-sum unit ball for each row of D=M^{-1} delta M.
                A=[[sum(row[2*l+i]*m[i][k] for i in (0,1)) for l in (0,1)] for k in (0,1)]
                val=sum(max(mag(x) for x in col) for col in A)
                if j==0:
                    # Preserve exact cancellation of off-diagonal terms in the active coefficients.
                    # Each row k chooses column k; their sum is exactly aa.
                    if (all(A[k][k].l>=mag(A[k][1-k]) for k in (0,1))):
                        assert (A[0][0]+A[1][1]).l<=aa<=(A[0][0]+A[1][1]).r
                        val=aa
                acc[j]=max(acc[j],val)
            acc[3]=max(acc[3],hi((aa+2*z)/cf))
            acc[4]=max(acc[4],hi((2*bb+z)/cf))
        acc[3]=(acc[3]+(mag(C1)+mag(C2))*acc[2])/(g*X.l)
        acc[4]=(acc[4]+mag(C2)*acc[2])/(g*Z.l)
        maxima.append([ceiling(q) for q in acc])
    assert max(map(max,maxima))==F('2.562')
    return maxima
def hi(x):return x.r if isinstance(x,I) else x
def remainder(t,dis):
    # Integrated equation divided on the left by initial inertia.
    return max(q['inv']*(12*q['c']*sv*t*dis+
            (3*q['c']*sv**2+q['grav'])*sv*t*t/2) for q in tables)
def low():
    # Arbitrary controller, arbitrary finite torques. No acceleration cap.
    a,b,k,f,e=c['theta'][1];a=F('2.56174')
    lam=F('.9989')*nu/rho
    de=-k*C2/(g*Z);df=k*(C2-C1)/(g*X)
    P=[a,b,k,f,e];direction=[a,b,k,df,de]
    for x,h,p in zip(P,direction,c['theta'][1]):
        assert abs(x-p)+lam*mag(h)<r*p
    q=tables[1]
    d0=q['c'];l=q['grav']
    assert g*(mag(df)+2*mag(de))<l
    # Difference of remainders for states within twice the tube.
    L=q['inv']*(3*d0*T*(sv+2*rho)+3*d0*T*(sv+2*rho*(1+sv*T))
            +(3*d0*sv**2+l)*T*T/2+6*d0*sv*T)
    assert L<1-lam
    bound=lam*(rho+remainder(T,rho))/(1-lam-L)
    assert bound<nu and T<1
    return dict(center=P,direction_last_upper=[ceiling(mag(df)),ceiling(mag(de))],lambda_value=lam,
        incremental=L,reading_fraction=bound/nu,scaled_lower=lam*a*rho/nu)

def target_set(a,t):
    return [(a*x,a*y,s) for (x,y),s in zip([(1,1),(1,-1),(-1,0)],t)]
def inverse(points):
    Z=Matrix(points).inv()
    return [[F(int(x.p),int(x.q)) for x in row] for row in Z.tolist()]
def one_norm(z,A):
    return sum(abs(sum(x*y for x,y in zip(z,col))) for col in zip(*A))
def gain(A):
    return max(one_norm((x,y,0),A) for x,y in product((-1,1),repeat=2))

def motion(first=F(1),second=F(10),last=F('99.5'),revised=False):
    # Time in microseconds and velocity in units of eps for the three small matrices.
    p=target_set(first,[F('.06'),F('.15'),F('.285')])
    q=target_set(second,[F(1),F('2.3'),F('3.8')])
    f=[(last*x,last*y,F(t)) for (x,y),t in zip([(1,1),(-1,-1),(1,-1),(-1,1)],[12,20,29,36])]
    if revised:
        flip=lambda i,t:[(-x,-y,F(a)) for (x,y,_),a in zip(i,t)]
        p=flip(p,['.07','.15','.285'])
        q=flip(q,['1.15','2.3','3.8'])
        f=[(last*x,last*y,F(t)) for (x,y),t in zip([(1,1),(-1,-1),(-1,1),(1,-1)],['11.6','25.25','30.25',36])]
    A,B=inverse(p),inverse(q)
    n=nu/eps
    r0=remainder(p[-1][2]*eps,F(2)*eps)/eps
    r1=remainder(q[-1][2]*eps,(second+1)*eps)/eps
    r2=remainder(T,rho)/eps
    d0=cap['dev']*first+cap['bias']*p[-1][2]
    # d0,d1,d2 bound affine (not actual) velocity offsets from the polygon.
    k0=gain(A)*cap['binv']
    e0=(n+r0)*k0
    assert e0<1
    alpha=(k0*(second+q[-1][2]*cap['bias'])+
        q[-1][2]*sum(map(abs,A[2])))/(1-e0)
    d1=alpha*(n+r0)
    e1=(d1+r1+n)*gain(B)
    assert e1<1
    beta=max(one_norm(z,B) for z in f)/(1-e1)
    d2=beta*(n+r1)
    delta=[d0,d1,d2];rems=[r0,r1,r2]
    vbound=[max(ds)+rem for ds,rem in zip(([d0],[d0,d1],[d1,d2]),rems)]
    movement=max(vbound)
    assert 2*movement<1 and first+vbound[0]<2 and vbound[1]<1 and last+vbound[2]<100
    assert T*eps<F('3e-8') and last>second>first
    pts=[(F(0),F(0),F(0))]+p+q+f;dd=[F(0)]+3*[d0]+3*[d1]+4*[d2]
    dt=[j[-1]-i[-1] for i,j in zip(pts,pts[1:])]
    A0=max((max(abs(q[k]-p[k]) for k in (0,1))+e+g0)/h
           for p,q,e,g0,h in zip(pts,pts[1:],dd,dd[1:],dt))
    O=max(h['inv']*(3*h['c']*sv*T*A0+(3*h['c']*sv**2+h['grav'])*sv*T+
                    6*h['c']*sv*rho) for h in tables)
    tau=cap['norm']*A0+cap['grav']+3*cap['c']*sv**2
    # Direct envelope of the input, using signed M*(target difference)/dt+F.
    # The first three holds are nominal, and the remaining holds use a
    # bounded perturbation from each frozen endpoint.
    force=[]
    for j,(p0,p1,dt0) in enumerate(zip(pts,pts[1:],dt)):
        dx,dy=[(p1[k]-p0[k])/dt0 for k in (0,1)]
        worst=F(0)
        for ia,(a,b,k,f0,e) in enumerate(c['theta']):
            for sa,sb,sc in product((-1,1),repeat=3) if j>=3 else [(0,0,0)]:
                aa,bb,cc=[x*(1+r*t) for x,t in zip((a,b,k),(sa,sb,sc))]
                off=bb+cc*Y
                u1=(aa+bb+2*cc*Y)*dx+off*dy+cc*C1+g*(f0*X+e*Z)
                u2=off*dx+bb*dy+cc*C2+g*e*Z
                err=(g*r*(f0*X.r+e*Z.r)+tables[ia]['norm']*(dd[j]+dd[j+1])/dt0) if j>=3 else 0
                worst=max(worst,max(mag(u1),mag(u2))+err)
        force.append(ceiling(worst))
    assert cf<=(f[2][-1]+f[3][-1])/200
    return dict(first=first,second=second,last=last,times=[z[-1] for z in pts[1:]],pivots=[e0,e1],
       remainder=rems,amplification=[alpha,beta],offset=delta,velocity=2*movement,vabs=(last+vbound[2])/100,
       position=eps*2*movement*T/F('3e-8'),qabs=T,terminal=d2+r2,acc=A0+O,torque=min(tau,max(force)),force=force,
       hmin=min(dt)*eps,hmax=max(dt)*eps)
def terminal(m,norms):
    A=ceiling(m['acc']);d=cap['c'];inv=cap['inv'];grav=cap['grav']
    hmin,hmax=m['hmin'],m['hmax']
    J=inv*(9*d*sv*A+(3*d*sv**2+grav)*sv)
    F2=3*d*((sv**2+A)*sv**2+4*sv**2*A+2*A**2+2*sv*J)+grav*(2*sv**2+A)
    quadr=3*d*(A**2/8+(sv**2+A)*A/24+sv*J/12)+F2/12
    noise=inv*(6*d*sv*T+T*(3*d*(A+2*nu/hmin)+9*d+grav+quadr*hmax*hmax/nu))
    a,b,k,f,e=[max(z[j] for z in norms) for j in range(5)]
    ku=inv*T/rho*(3*k*(sv*T+nu)*(A+2*nu/hmin)+
       (3*k+g*(f+2*e))*(sv*T+nu)+6*k*(rho+nu))
    tilt=(m['terminal']*eps+nu)/rho
    loss=ku+tilt
    gain0=max(100/m['last'],F(1))
    assert gain0*loss<1
    factor=gain0*(1+noise)/(1-gain0*loss)
    return dict(acc=A,jerk=J,quadrature=quadr,noise=noise,tilt=tilt,physical=ku,
            inverse_perturb=gain0*loss,factor=factor,scaled_upper=ceilq(F('2.562')*factor))
def main():
    norms=physical_norms()
    lower=low()
    m=motion()
    up=terminal(m,norms)
    summary=dict(model=cap,component=norms,lower=lower,movement=m,upper=up,
             ratio=ceilq(up['scaled_upper']/lower['scaled_lower']))
    alt=motion(revised=True)
    summary['revised']=dict(movement=alt,upper=terminal(alt,norms))
    print(json.dumps(floats(summary),indent=1))
    Path('results/box.json').write_text(json.dumps(floats(summary),indent=2)+'\n')
if __name__=='__main__':main()
