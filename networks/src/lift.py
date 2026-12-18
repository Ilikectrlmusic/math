"""Two-link certificate for a finite holding time. Exact decimal input, rational bounds."""
from fractions import Fraction as Q
from pathlib import Path
import json
from .check_chain import verify, params, envelope
from .check_order import check


def data():
    path = Path('results')
    cert = next(o for o in map(json.loads,(path/'chain.jsonl').read_text().splitlines())
                if o['kind']=='ring' and o['n']==5 and o['L']==10 and not o['common'])
    table = json.loads((path/'ring.json').read_text())
    assert cert['word']==[i for i,_ in table['word']]
    assert cert['edges']==table['edges']
    check({tuple(e) for e in table['edges']},table)
    verify(cert)
    th = json.loads((Path(__file__).resolve().parents[2] / 'motion' / 'config.json').read_text(),parse_float=Q)['theta']
    assert len(th)==5
    return cert,table,th


def design():
    cert,table,th = data()
    q,Z,S = params(10)
    theta = Q(1,32)
    gamma = theta*Q(cert['lower'])
    G = S-gamma
    ym = 2+(4*q*Z-S)/(1-q)
    z = [theta*Q(x)+(1-theta)*Z for x in cert['z']]
    u = [2*x/(1-q) for x in z]
    lo = [theta*Q(x)+(1-theta)*ym for x in cert['low']]
    hi = [envelope(q,z[i],x) for i,x in zip(cert['word'],lo)]
    assert max(u)<1 and max(map(abs,lo+hi)) < 3
    assert all(h <= l+G for h,l in zip(hi,lo[1:]))
    assert max(hi)-min(lo) <= 2*G
    for i,j in cert['edges']:
        assert 2+z[i]+z[j]+(1+q)*abs(z[i]-z[j])/(1-q) <= G
    # (4-2u d)d <= K(2q+d) on the entire real line by negative discriminant.
    K = 2*G-max(hi)+min(lo)
    assert K>0 and all((4-K)**2 < 16*x*q*K for x in u)
    return th,table['table'],u,lo,hi,min(lo)+G,gamma,S


def residual(b,h,vert):
    return 400*b**3*h**4+600*b*vert*h**2


def certificate():
    th,_,_,_,_,_,gamma,S = design()
    for a,b,d,m,n in th:
        assert min(a,b,d,m,n) > 0 and a*b>d*d
        assert (a+2*b+3*d)/(a*b-d*d) < 3
        assert d <= Q(53,100) and Q(98,10)*(m+2*n) < 32
    print('case,h,coarse_R,refined_R,ideal_gain,silent_lower,policy_upper,normalized_margin,physical_margin')
    for vert,h in [(1,Q(4,10**7)),(0,Q(25,10**5))]:
        coarse,R = [residual(b,h,vert) for b in [2001,8]]
        assert 4*coarse < Q(6,100)
        assert S+4*coarse < Q(27,10)
        assert R < Q(1,10**9)
        wait = Q(1,10**10)
        excitation = Q(1,10**12)
        low = S-4*R
        high = S-gamma+10*R+20*wait+2*excitation
        assert low-high>Q(1,10**8)
        print('vertical' if vert else 'horizontal',
              *[format(float(a),'.15g') for a in (h,coarse,R,gamma,low,high,low-high,h*(low-high))],
              sep=',')


if __name__=='__main__':
    certificate()
