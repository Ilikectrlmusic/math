"""Construct and check long cycle LP profiles. Integer powers and rational inequalities.
Logarithms choose the integer indices but are not used to test feasibility.
"""
import math
from fractions import Fraction as F
try:
    from gmpy2 import mpq as Q
except ImportError:
    Q=F

from .order import protocol
from .chain import network
from .order import horizon


def numbers(w):
    q=1/(1+w*w)
    r=(w-1)/(w*w+w-1)
    B=1/(w-1)
    a=(B+q*r)/(1-q*r)
    sigma=q*(1+B)/(B+q*r)
    assert q < r < sigma and sigma*sigma < q
    return q,r,B,a,sigma


def split(w):
    q,r,B,a,sigma = numbers(w)
    A,R,C=[-math.log(float(v)) for v in (q,r,sigma)]
    j0=R/A-.5
    h0=(3*R-A-(A-C)*j0)/(R+C)
    j=j0 if h0<1 else (2*R-A-C)/(A-C)
    h=min(1.,h0)
    assert 0 < j < h <= 1
    assert abs(A*(1+j)+C*(h-j)-R*(3-h))<1e-10
    return j,h,R*(3-h),4*A*R/(A+R)


def witness(w,N):
    n=N+2
    q,r,B,a,sig=numbers(w)
    j,h,rate,common = split(w)
    J,H=math.ceil(j*N),math.floor(h*N)
    if not J < H:
        return None
    T=q**(N+J)
    P=T*sig**(H-J)
    c=1/(a*(1-sig))
    eps=min(Q(1,100),(sig-q)/(4*(1-q)*(c+2)),(1-q)/(4*(c+2)))
    g=eps*P
    # Two sweeps on a doubled cycle compute the graph-distance envelope.
    b=[Q(0)]*n
    for k in range(J,H+1):
        b[k+1]=T*sig**(k-J)-(2+c)*g
    for t in (1,-1):
        for k in range(2*n):
            i=(t*k)%n
            b[i]=max(b[i],q*b[(i-t)%n])
    b=[s+2*g for s in b]
    for k in range(J,H+1):
        assert b[k+1]==T*sig**(k-J)-c*g
    edges=network('ring',n)
    # Verify the word independently by the insertion algorithm.
    word=[i for i,history in protocol(horizon(n,edges))['word']]
    assert len(word)==4*N+3
    x=[-(a+3)*q**k+g/(1-q) for k in range(N+J)]
    x.extend(-a*b[i+1] for i in range(J,H))
    x.append(Q(0))
    for i in word[N+H:]:
        x.append((x[-1]+B*b[i])/r+g)
    bound=max(Q(1),max(map(abs,x)),max(b))
    assert min(b)>0 and len(x)==len(word)+1
    for i,l in edges:
        assert min(b[i]-q*b[l],b[l]-q*b[i])>=2*(1-q)*g
    for i,l,u in zip(word,x,x[1:]):
        assert u >= max(q*(l-b[i]),(l+B*b[i])/r)+g
    return J,H,float(bound),rate,common,float(g/(bound*r**(3*N-H)))


def log_interval(v,terms=50):
    """Rational enclosure via atanh series at positive rational v>=1."""
    x=(v-1)/(v+1)
    assert 0 <= x < 1
    s=2*sum(x**(2*k+1)/(2*k+1) for k in range(terms))
    e=2*x**(2*terms+1)/((2*terms+1)*(1-x*x))
    return s,s+e


def transition():
    # Bracket in w, not in L. The tolerance of the log enclosure is checked.
    result=[]
    for sign,w in [(1,Q('237557980028')/10**11),(-1,Q('237557980029')/10**11)]:
        q,r,_,_,sigma=numbers(w)
        (al,au),(rl,ru),(cl,cu)=[log_interval(1/v,75) for v in [q,r,sigma]]
        lower=rl-au/2-au*cu/(au+cu)
        upper=ru-al/2-al*cl/(al+cl)
        assert (lower>0 if sign==1 else upper<0) and lower<=upper
        result.append((float(1+w*w),float(lower),float(upper)))
    return result


if __name__=='__main__':
    import sys
    print('transition (L,lower,upper)',transition(),file=sys.stderr)
    print('L,n,J,H,normalization,free_exponent,common_exponent,feasible_g_over_r_power')
    for w in [Q(21,10),Q(23,10),Q(237,100),Q(238,100),Q(5,2),Q(3),Q(4),Q(8),Q(32)]:
        for N in [16,32,64,128,256,512,1024]:
            x=witness(w,N)
            if x:
                print(float(w*w+1),N+2,*x,sep=',',flush=True)
