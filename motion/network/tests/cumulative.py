"""Exact rational bound for the symmetry-adjusted cumulative estimator.
Does not import the numerical policy or use any numerical experimental outputs.
"""
from certify import F,I,c,r,X,Y,Z,C1,C2,g,mag,ceilq,product,inputs,calculate,cases,floats,Path,json
from functools import lru_cache

def bound(x):
    if isinstance(x,I):return I(-ceilq(-x.l,10**11),ceilq(x.r,10**11))
    return I(x)
def addv(a,b):return [x+y for x,y in zip(a,b)]
def scale(s,v):return [s*x for x in v]
def rows():
    c1,c2,x,y,z=map(bound,(C1,C2,X,Y,Z))
    a=[1,-1,-1,1,0,0]
    b=[0,0,0,1,0,0]
    d=scale(I(1)/y,[0,1,0,-1,0,0])
    f=scale(I(1)/(g*x),addv([0,0,0,0,1,-1],scale(c2-c1,d)))
    e=scale(I(1)/(g*z),addv([0,0,0,0,0,1],scale(-c2,d)))
    skew=[0,1,-1,0,0,0]
    return [[bound(u) for u in addv(row,scale(-F(weight),skew))]
             for row,weight in zip([a,b,d,f,e],['.66','-.345','.90','.033','-.0044'])]

def factors():
    # Columns B^{-1}, B^{-1} b at the 32 vertices, separately for each root.
    c1,c2,x,y,z=map(bound,(C1,C2,X,Y,Z))
    for a,b,d,f,e in c['theta']:
        H=a+b+2*d*y;J=b+d*y;det=a*b-d*d*y*y
        for s in product((-1,1),repeat=5):
            aa,bb,dd,ff,ee=[q*(1+r*t) for q,t in zip([a,b,d,f,e],s)]
            m=aa+bb+2*dd*y;n=bb+dd*y
            f1=(d-dd)*c1+(f-ff)*g*x+(e-ee)*g*z
            f2=(d-dd)*c2+(e-ee)*g*z
            yield [tuple(map(bound,[(b*l-J*h)/det,(-J*l+H*h)/det]))
                   for l,h in [(m,n),(n,bb),(f1,f2)]]
def projected(pair,theta):
    # Triangle bound for the independent follower box, retaining cancellation
    # within each physical coefficient; the same bound includes the root.
    R,S=pair
    a,b,d=theta[:3]
    u=a*R;v=b*(R+S);w=d*(2*R+S);z=d*R
    return mag(u+v+w)+mag(v+z)+r*(mag(u)+2*mag(v)+mag(w)+mag(z))
@lru_cache(None)
def left(tau):
    s=I('1.732050807568877','1.732050807568878')
    assert s.l**2<3<s.r**2
    k=1/(3+tau)
    phi=[[-F(1,3),F(1,3),-k/3],scale(I(1)/(3*s),[-1,-1,(3+2*tau)*k]),[0,0,k]]
    coeff=rows()
    targets=[[a,b,bound(d*Y)] for a,b,d,*_ in c['theta']]
    ma=[0]*5;mb=[0]*5;mh=0;number=0
    for x,y,b in factors():
        number+=1
        def line(t):return addv(scale(t[0],phi[0]),scale(t[1],phi[1]))
        K=[[bound(h) for h in row] for row in [line(x),line(y),addv(phi[2],scale(-1,line(b)))]]
        mh=max(mh,sum(mag(t) for row in K[:2] for t in row))
        for j,row in enumerate(coeff):
            pairs=[tuple(bound(sum(row[2*i+a]*K[i][p] for i in range(3))) for a in (0,1))
                          for p in range(3)]
            ma[j]=max(ma[j],sum(mag(z) for pair in pairs for z in pair))
            mb[j]=max(mb[j],max(sum(projected(pair,t) for pair in pairs) for t in targets))
    assert number==160
    return [ceilq(x) for x in ma],[ceilq(x) for x in mb],ceilq(mh)

def certify(z):
    nu,steps,amax=inputs(z)
    q=calculate(nu,steps,amax)
    assert q['passed']
    u=q['terminal']
    H=sum(steps[1:]);T=F('36e-6');tau=3*steps[0]/H
    sv=F('.557');rho=F('.0001');d=q['c']
    ma,mb,mh=left(tau)
    # Total velocity offset from the frozen root, divided by one leg.
    err=(q['Om']*T+q['worst']+nu)/H
    delta=mh*err
    assert delta<1
    A=u['accel']+2*nu/min(steps)
    # Perturbation from the measured frozen design, one row in infinity operator norm.
    dq=sv*T+nu
    size=(T/H)*(3*dq*A+(3+3*g)*dq+6*(rho+nu))
    eta=max(ma)*size/(1-delta)
    assert eta<1
    # Eliminate the leading M(Q) endpoint error, use summation by parts on the remainder.
    rem=(6*d*sv*T)*nu/H+(T/H)*(u['readings']+u['quad'])
    # The previous reading bound used min(follower h). Add the shorter pilot correction.
    rem+=(T/H)*3*d*nu*2*nu*(1/min(steps)-1/min(steps[1:]))
    assert max(steps)==max(steps[1:])
    base=[(ai*rem+bi*nu/H)/(1-delta) for ai,bi in zip(ma,mb)]
    error=max(base)/(1-eta)
    comp=[y+ai*size*error/(1-delta) for ai,y in zip(ma,base)]
    scaled=error*rho/nu
    return dict(l_unweighted=ma,l_inertia=mb,firstrows=mh,err=err,delta=delta,
        size=size,eta=eta,rem=rem,scaled=scaled,error=error,component=comp,
        exact_ceiling_1e7=int(ceilq(scaled)*10**7),velocity=q['velocity'],
        vabs=q['vabs'],qabs=q['qabs'],position=q['position'])
if __name__=='__main__':
    out={}
    for i in (3,2,0):
        case=cases[i]
        b=certify(case)
        assert b['scaled']<32
        out[case[0]]=floats(b)
        print(case[0],out[case[0]],flush=True)
    Path('results/cumulative.json').write_text(json.dumps(out,indent=2)+'\n')
