from itertools import product
from fixed import *
from fractions import Fraction as Q
def hard(n):
    return [''.join(s) for s in product("HL",repeat=n) if s<=s[::-1] and sum(a==b=="L" for a,b in zip(s,s[1:]))==n//2]
def check(R,w,A,verbose=True):
    m=2**R
    n=2*m-1
    d=[A**abs(i-m+1) for i in range(n)]
    hs=hard(n)
    bad=[]
    for s in hs:
        test=Fixed(model(w,s,d))
        win=test.win(R)
        if not win:bad.append(s)
        test.boxes.cache_clear()
    if verbose:print(n,float(w),float(A),len(hs),len(bad),*bad[:8],flush=True)
    return bad
if __name__=='__main__':
    import sys
    R=int(sys.argv[1])
    for w in ([Q(k,100) for k in [201,205,210,230,250,260,270,275,280,290,300]] if R==2 else [2.01,2.1,2.25]):
        check(R,w,(1+w*w)*(Q('0.9999999') if R==2 else .9999999))
