"""A posteriori analytic verification for the inverse-interpolation policy.
Uses exact Fractions plus rational enclosures of sin, cos and sqrt(3).
The previous-stage helpers read config.json in the current working directory.
"""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tests'))
from first_hold import F,I,trig,c,x,y,v,w,X,Y,Z,S,g,r,C1,C2
from itertools import product

def ceilq(x,d=10**7):return F(-((-x*d)//1),d)
def mag(x):return max(abs(x.l),abs(x.r)) if isinstance(x,I) else abs(x)
def hi(x):return x.r if isinstance(x,I) else x
def bernstein(P):
    # For true a,b,f,e the det and all numerators are separately affine.
    # For true c their dependence is at most quadratic. Bound all ratios
    # by the largest ratio of corresponding Bernstein coefficients.
    a0,b0,c0,f0,e0=P
    j0=b0+c0*Y; h0=a0+b0+2*c0*Y
    out=[]
    for signs in product((-1,1),repeat=4):
        a,b,f,e=[z*(1+r*s) for z,s in zip([a0,b0,f0,e0],signs)]
        def poly(z):
            d=c0*(1+r*z)
            J=b+d*Y;H=a+b+2*d*Y; det=a*b-d*d*Y*Y
            v1=(c0-d)*C1+g*X*(f0-f)+g*Z*(e0-e)
            v2=(c0-d)*C2+g*Z*(e0-e)
            return [det,b*h0-J*j0-det,b*j0-J*b0,-J*h0+H*j0,-J*j0+H*b0-det,b*v1-J*v2,-J*v1+H*v2]
        lo,mi,up=[poly(i) for i in (-1,0,1)]
        mid=[2*m-(l+h)/2 for m,l,h in zip(mi,lo,up)]
        for det,d11,d12,d21,d22,f1,f2 in (lo,mid,up):
            assert det.l>0
            out.append((max(mag(d11)+mag(d12),mag(d21)+mag(d22))/det.l,max(mag(f1),mag(f2))/det.l))
    return tuple(max(items) for items in zip(*out))

from functools import lru_cache
@lru_cache(None)
def table(P):
    a,b,d,f,e=P
    ah,bh,dh,fh,eh=[u*(1+r) for u in P]
    al,bl,dl=[u*(1-r) for u in P[:3]]
    def off(A,B,D,det):
        # |(matrix(A,B,D))^{-1} (M_true-M_nom)| by columns
        z=D*Y;J=B+z;H=A+B+2*z
        A1=(B*a+mag(z)*b+mag(B-z)*Y*d)*r/det
        A2=(mag(z)*b+B*Y*d)*r/det
        A3=(J*a+(A+z)*b+mag(A-B)*Y*d)*r/det
        A4=((A+z)*b+J*Y*d)*r/det
        return [hi(z) for z in (A1,A2,A3,A4)]
    o=off(a,b,d,a*b-d*d*Y*Y)
    binv=1+max(o[0]+o[1],o[2]+o[3],o[0]+o[2],o[1]+o[3])
    dev,bias=bernstein(P)
    inv=(ah+2*bh+3*dh)/(al*bl-dh**2)
    norm=ah+2*bh+3*dh
    return dict(dev=dev,binv=binv,bias=bias,inv=inv,norm=norm,grav=g*(fh+2*eh),c=dh)

def terminal(M,nu,T,rho,H,hmin,hmax,acc,worst,Om):
    # Bounds for the actual measured six-by-five regression in plant.rows.
    dev,binv,bias,inv,norm,grav,d=M.values()
    sv=F('.557')
    assert sv+nu<1
    A=acc+Om
    J=inv*(9*d*sv*A+(3*d*sv**2+grav)*sv)
    F2=3*d*((sv**2+A)*sv**2+4*sv**2*A+2*A**2+2*sv*J)+grav*(2*sv**2+A)
    quadr=3*d*(A**2/8+(sv**2+A)*A/24+sv*J/12)+F2/12
    endpoint=(2*norm+3*d*sv*H)*nu/H
    readings=(3*d*(A+2*nu/hmin)+3*d+grav+6*d)*nu
    residual=endpoint+readings+quadr*hmax**2
    # Ideal design, columns in order (a,b,c,f,e), infinity error vs l2 residual.
    s2,s6,s15=F('1.415'),F('2.45'),F('1.225')
    assert s2**2>2 and s6**2>6 and s15**2>F(3,2)
    assert F('3.67')**2<F(27,2) and F('1.732')**2<3
    cm=binv/F('3.67')
    cf=1/F('1.732')+s2*bias*cm
    cc=s15*cm/Y.l
    ct=max(2*cm,cc,(s2*cf+(mag(C1)+mag(C2))*cc)/(g*X.l),
           (cf+mag(C2)*cc)/(g*Z.l))
    da=(2*worst+2*nu)/H+Om
    dq=sv*T+nu
    eta=s6*(cm*da+ct*(3*dq*(A+2*nu/hmin)+(3+3*g)*dq+6*(rho+nu)))
    if eta>=1:return dict(eta=eta,ok=False)
    bound=ct*s6*residual/(1-eta)
    assert F('2.237')**2>5
    return dict(accel=A,jerk=J,F2=F2,quad=quadr*hmax**2,coeff=quadr,
            endpoints=endpoint,readings=readings,residual=residual,cm=cm,cf=cf,cc=cc,ct=ct,
            da=da,eta=eta,error=bound,scaled=bound*rho/nu,smin_lower=(1-eta)/(F('2.237')*ct),ok=True)

def calculate(nu,steps,Amax=F(12)):
    eps=F('1e-6');rho=F('1e-4')
    h0=steps[0];H=sum(steps[1:]);T=3*(h0+H)
    assert T==F('36e-6')
    assert max(v,w)+rho<F('.557')
    allm=[table(tuple(p)) for p in c['theta']]
    M={k:ceilq(max(row[k] for row in allm)) for k in allm[0]}
    dev,binv,bias,inv,norm,grav,d=M.values()
    s3lo=F('1.732050807568877');s3=F('1.732050807568878')
    assert s3lo**2<3<s3**2
    # Max frozen acceleration of a single pilot or root.
    Aref=3*(1+dev)+bias
    def drift(A,dt=T,rh=rho):
        # max |v_j|<=.557 on the enlarged tube. Derivatives of C(v)v are bounded there.
        qmax=F('.557')*dt
        return max(ceilq(m['inv']*(3*m['c']*A*qmax+
               (3*m['c']*F('.557')**2+m['grav'])*qmax+6*m['c']*F('.557')*rh)) for m in allm)
    Om=drift(Amax)
    # The short initial triangle has at most three pulses and zero sum.
    pilot_drift=drift(Aref,3*h0,rho)
    early=[h0*(3*dev+j*(bias+pilot_drift)) for j in (1,2)]
    p_end=3*h0*(bias+pilot_drift)
    pmax=max(*early,p_end)+h0*pilot_drift/2
    # finite velocity reading errors accumulate only at endpoints for the average slope
    db=2*nu/(3*h0)+pilot_drift
    ds=2*nu/h0+pilot_drift
    # Sum by parts in the velocity errors, maximize the 2x2 infinity norm over signs.
    # z consists of projections of the three directions on a sign vector with zeros appended.
    # use the exactly known initial velocity, hence no j=0 end contribution
    z=I(s3lo,s3)
    var=max(sum(mag(zz[j+1]-zz[j]) for j in range(1,4)) for sg in (1,-1)
            for zz in [[0,3,F(3,2)*(-1+sg*z),F(3,2)*(-1-sg*z),0]])
    dB=F(2,27)*var*nu/h0+F(2,9)*(2+s3)*pilot_drift
    assert binv*dB<1
    hat_inv=binv/(1-binv*dB)
    beta=dB*hat_inv
    # root tracking tube, using the order [3,1,2] after the initial simplex
    root_peak=p_end+H*(3*(1+dev)+3*(bias+Om))+H*Om/2
    peak=2*pmax;worst=0
    rec=[];end=2*p_end
    for leg in range(3):
        prev=None
        for j,h in enumerate(steps[1:],start=1):
            old=end
            if j==1:
                arg=2*(3*dev+bias+ds)+(old+2*nu)/h
                frozen=Aref+2*ds+(old+2*nu)/h+beta*arg
                end=2*nu+h*(2*ds+beta*arg+2*Om)
            else:
                R=h/steps[j-1]
                # preceding true mean differs from the frozen relative slope by <=2*Om
                frozen=Aref+(old+2*nu)/h+2*Om+4*nu/steps[j-1]+beta*((old+prev+4*nu)/steps[j-1]+(old+2*nu)/h)
                end=beta*((1+R)*old+R*prev)+2*nu*(1+beta)*(1+2*R)+4*h*Om
            prev=old
            end=ceilq(end,10**17)
            # linear interpolation remainder, two arms
            mid=max(old,end)+h*Om
            peak=max(peak,(max(2*p_end,2*end)+2*h*Om) if (j==1 and leg==0) else 2*mid)
            worst=max(worst,mid)
            rec.append(dict(leg=leg+1,j=j,acc=frozen,end=end/eps,mid=mid/eps))
    acc=max([z['acc'] for z in rec]+[Aref])
    position=peak*T/F('3e-8') # stricter than 10^-7.5
    vabs=max(h0*3*(Aref+pilot_drift),root_peak+worst)
    movement=bool(acc<Amax and peak<eps and position<1 and vabs<rho and T<1)
    term=terminal(M,nu,T,rho,H,min(steps[1:]),max(steps[1:]),Amax,worst,Om) if movement else None
    return dict(**M,Aref=Aref,Om=Om,db=db,ds=ds,dB=dB,beta=beta,
                acc=acc,velocity=peak/eps,position=position,vabs=vabs/rho,
                qabs=T*vabs/rho,pilot=2*pmax/eps,rec=rec,nu=nu,
                passed=movement,terminal=term,steps=steps,Amax=Amax,pilot_drift=pilot_drift,worst=worst)

def floats(x):
    if isinstance(x,dict):return {k:floats(v) for k,v in x.items()}
    if isinstance(x,list):return [floats(t) for t in x]
    if isinstance(x,F):return float(x)
    return x


# Exact rational inputs. Readings at t=0 are replaced by the known initial state.
cases=[
    ("early",3,7,[".08",".4","2","9.52"]),
    ("failed_bound",10,12,[".08",".4","2","9.52"]),
    ("refined4",10,8,[".18",".4","1.15","2.97","7.3"]),
    ("refined3",10,7,[".195",".9","2.50","8.405"]),
    ("failed_high",12,7,[".195",".9","2.50","8.405"])]
def inputs(case):
    label,noise,amax,ticks=case
    return F(noise,10**9),[F(t)/10**6 for t in ticks],F(amax)
if __name__=='__main__':
    report={}
    for z in cases:
        t=calculate(*inputs(z))
        report[z[0]]=floats(t)
        b=report[z[0]]
        print(z[0],b['velocity'],b['vabs'],b['acc'],b['passed'],b['terminal'])
    Path('results/certificate.json').write_text(json.dumps(report,indent=2)+'\n')
