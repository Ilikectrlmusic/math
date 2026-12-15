"""Exact elimination for the last-edge reduction. All polynomial coefficients are integers."""
import sympy as s
import json
from pathlib import Path
import argparse


def checks():
    w,x = s.symbols('w x',positive=True)
    q = 1/(w*w+1)
    B = 1/(w-1)
    r = (w-1)/(w*w+w-1)
    Z = (w-1)**2/(w*w+2*w-1)
    S = 2+2*Z
    D = 1/w**2
    E = D*(2/r-1)
    K = (1+q)/(1-q)
    ym = 2+(4*q*Z-S)/(1-q)
    yp = ym+S
    assert s.factor(yp-4*q*Z/(1-q)-(K*S-2)-8*(w-2)/(w*w+2*w-1))==0
    assert s.factor(4-(1+q)*K*S-4*(2*w**3-4*w**2+2*w-5)/((w*w+1)*(w*w+2*w-1)))==0
    assert min(s.Poly((2*w**3-4*w**2+2*w-5).subs(w,x+s.Rational(21,10)),x).all_coeffs())>0
    c=4*((1-q)*B-(1-r)*q)/(1-q*r)
    assert s.factor(c-4*w/(w**2-1))==0
    div=(w+1)*(w**2+1)*(w**2+2*w-1)
    bound=c*(1+q)*Z/r
    assert s.factor(bound-S-4*w*(w-2)/div)==0
    poly=4*w**4-2*w**3-w**2-4*w-6
    assert s.factor(bound-(2*K+1)*S+8-4*poly/div)==0
    assert min(s.Poly(poly.subs(w,x+2),x).all_coeffs())>0
    p2=2*w**6-2*w**5+w**4-6*w**3-5*w**2-6*w-5
    p3=2*w**7-4*w**6+4*w**5-5*w**4-3*w**2+2*w+5
    den=(w+1)*(w**2+1)**2*(w*w+2*w-1)
    for poly,offset,div0,fac in [(p2,s.Rational(41,20),den,1+1/r+q/r),
                                (p3,2,den*(w-1),(1+1/r)*(1+q/r))]:
        assert s.factor(2*K*S-4-S-c*q*Z*fac+4*poly/div0)==0
        assert min(s.Poly(poly.subs(w,x+offset),x).all_coeffs())>0
    for d,q0 in [(1,s.Rational(100,541)),(2,s.Rational(400,2081))]:
        assert 8*(1-q0)/(3-q0+(1+q0)*q0**d) < 2+2*q0/(1+2*q0)
    V = s.symbols('V')
    z0,p0,g0=s.symbols("z0 p0 g0")
    # Verify the expansion at the silent optimum, then check the displacement separately.
    base=V*ym+(1-V)*(-2+4*D*Z*V)
    assert s.factor(base-yp+4*D*Z*(V-1/r)**2)==0
    assert s.factor((V*g0-4*D*(1-V)*V*p0).subs(V,z0+1/r)
                    -(g0+4*B*p0)/r-(g0+4*E*p0)*z0-4*D*p0*z0**2)==0
    gmax = 4*q*Z*(1-B)/(1+q+2*B*(1-q))
    assert s.factor((r-q)-r*(1-q)*(1-B)) ==0
    result=[]
    for i,(C,P,g) in enumerate([(0,0,0),(Z,q*Z,0),(Z,q*Z/B,0),(Z,q*Z+(1-q)*gmax/2,gmax)]):
        T=S-4*C+4*P+(4*B*P-4*q*C+(1+q)*g)/(r-q)
        # Complete the concave B-branch square on the whole real line.
        maximum=yp+(g+4*B*P)/r+(g+4*E*P)**2/(16*D*(Z-P))
        for branch,diff in [('A',T-2*g),('B',yp+T-g-maximum)]:
            # A denominator with positive coefficients cannot vanish for x=w-2>0.
            expr=s.factor(diff)
            n,d=s.fraction(expr)
            row=dict(vertex=i,branch=branch,margin=str(expr))
            for kind,val in [('num',n),('den',d)]:
                co=s.Poly(val.subs(w,x+2),x).all_coeffs()
                assert all(c.is_Integer and c>0 for c in co)
                row[kind]=[int(c) for c in co]
            print(i,branch,*(f'{k}: deg={len(row[k])-1} min={min(row[k])}' for k in ['num','den']))
            result.append(row)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=Path('results'))
    args=p.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    result=checks()
    (args.out/'symbolic.json').write_text(json.dumps(result,indent=2)+'\n')

