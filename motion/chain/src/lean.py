"""One sign certificates using only strict products; diagnostic."""
from functools import lru_cache
from test_valley import hard

@lru_cache(None)
def trial(w,R):
    n=len(w)
    if not n:return ''
    if R==0:return None
    # tie indices where the sum over the intervening edges is positive
    dp=[(-1,'')]
    for j in range(n):
        for i,a in reversed(dp):
            if i>=0 and (w[i]+w[j]+2*sum(w[i+1:j]))<=0:continue
            b=trial(w[i+1:j],R-1)
            if b is None:continue
            c=a+b+str(R)
            dp.append((j,c))
            d=trial(w[j+1:],R-1)
            if d is not None:return c+d
            break
    return None
def get_order(s,R,A=101,B=100):
    for sg in [1,-1]:
        o=trial(tuple(sg*(A if a=='H' else -B) for a in s),R)
        if o is not None:return o,sg
    return None,0
def bad(R,A=101,B=100):return [s for s in hard(2**(R+1)-1) if not get_order(s,R,A,B)[0]]
if __name__=='__main__':
    for R in (2,3):
        u=bad(R)
        print(R,len(u))
        print(*u,sep='\n')
