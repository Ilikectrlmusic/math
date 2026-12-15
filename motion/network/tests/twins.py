"""Continuous indistinguishability for a specified arm-2 input, with rational enclosures."""
from certify import I,F,trig,mag,c,X,Y,Z,S,x,y,v,w,g,r,cases,inputs,calculate,ceilq,Path,json
def rounded(t):
    return I(-ceilq(-t.l,10**23),ceilq(t.r,10**23))
def ball(r):return I(-r,r)
def cos_sin0(t):return (rounded(trig(t,0)),rounded(trig(t,1)))
orig=[cos_sin0(t) for t in (x,y,x+y)]
def cs(j,h):
    a,b=orig[j];k=ball(mag(h)**2/2)
    return rounded(a-b*h+k),rounded(b+a*h+k)
def matrix(P,z):
    a,b,d,f,e=P
    i,j,p,q=z
    C=cs(0,i-x)[0];D,L=cs(1,j-y);N=cs(2,i+j-x-y)[0]
    return (a+b+2*d*D,b+d*D,I(b),-d*L*(2*p*q+q*q)+g*f*C+g*e*N,d*L*p*p+g*e*N)
def rhs(P,z,U):
    i,j,k,t,u=matrix(P,z)
    r=U[0]-t;s=U[1]-u
    det=i*k-j*j
    return [rounded((k*r-j*s)/det),rounded((i*s-j*r)/det)]
def integrate(P,z,U,h,J,K):
    # Midpoint quadrature, enclosing midpoint state by its tangent and a derivative bound.
    deriv=z[2:]+rhs(P,z,U)
    zm=[rounded(q+h*d/2+ball(l*h*h/8)) for q,d,l in zip(z,deriv,[8,8,J,J])]
    fm=zm[2:]+rhs(P,zm,U)
    return [rounded(q+h*d+ball(l*h**3/24)) for q,d,l in zip(z,fm,[J,J,K,K])]
def main():
    case=cases[3]
    nu,steps,amax=inputs(case)
    proof=calculate(nu,steps,amax)
    assert proof['passed']
    term=proof['terminal']
    A,J,F2=term['accel'],term['jerk'],term['F2']
    K=proof['inv']*(3*proof['c']*((F('.557')**2+A)*A+2*F('.557')*J)+F2)
    assert A<8 and J<112 and K<3000
    J,K=F(112),F(3000)
    nominal=c['theta'][1]
    center=list(map(F,['2.55956','1.96857','.50403','.77031','.3804']))
    # Picked using a frozen linear program. Only these rational points enter the proof.
    scale=[F(t) for t in ['16.78','1.85742','-1.19717','-.45452','.52746']]
    half=[t*F('1e-4') for t in scale]
    params=[[xx+sg*dd for xx,dd in zip(center,half)] for sg in (-1,1)]
    for p in params:assert all(abs(a-b)<=r*b for a,b in zip(p,nominal))
    s=I('1.732050807568877','1.732050807568878')
    assert s.l**2<3<s.r**2
    W=[(3,0),(-F(3,2),F(3,2)*s),(-F(3,2),-F(3,2)*s)]
    state=[[I(a) for a in [x,y,v,w]] for _ in params]
    i,j,k,f,e=matrix(nominal,state[0])
    h0=steps[0];H=sum(steps[1:])
    history=[];t=0
    last=[0]*4;peak=[0]*4
    for a,dt,n in [(0,h0,1),(1,h0,1),(2,H+h0,32),(0,H,32),(1,H,32)]:
        u,b=W[a]
        U=[rounded(i*u+j*b+f),rounded(j*u+k*b+e)]
        h=dt/n
        for _ in range(n):
            state=[integrate(p,z,U,h,J,K) for z,p in zip(state,params)]
            diff=[mag(low-high)/2 for low,high in zip(*state)]
            local=[max(a,b)+l*h*h/8 for a,b,l in zip(last,diff,[8,8,J,J])]
            assert max(local)<nu
            peak=[max(a,b) for a,b in zip(peak,local)]
            last=diff;t+=h
            history.append(dict(t=str(t),end_ratios=[float(q/nu) for q in diff],
                      normalized_upper=[float(ceilq(q/nu)) for q in local]))
    assert t==F('36e-6')
    report=dict(root=2,parameters=[[str(x) for x in p] for p in params],
                absolute_lower=str(max(half)),scaled_lower=str(max(scale)),
                normalized_upper=[float(ceilq(q/nu)) for q in peak],history=history)
    print({k:v for k,v in report.items() if k!='history'})
    Path('results/twins.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
