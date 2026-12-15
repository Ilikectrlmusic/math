"""Exact finite projection on a chain, schedules fixed after the labels.
Infinite bounds are never multiplied by a variable. Use positive slopes only.
"""
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
inf=float("inf")
def model(w,word,d):
    q=1/(w*w+1)
    r=(w-1)/(w*w+w-1)
    B=1/(w-1)
    return [(q,-q*di) if i=='H' else (1/r,B*di/r) for i,di in zip(word,d)]

def compose(f,g):
    a,b=f;c,d=g
    return a*c,a*d+b
def app(f,x):return f[0]*x+f[1]
def inv(f,x):return (x-f[1])/f[0]
def mul(incoming,outgoing):
    a,b=compose(incoming,outgoing)
    if a==1:return (-inf,inf) if b<0 else (inf,-inf)
    k=b/(1-a)
    return (k,inf) if a<1 else (-inf,k)

def pareto(lst,x):
    if any(all(a<=b for a,b in zip(t,x)) for t in lst):return
    lst[:]=[t for t in lst if not all(a>=b for a,b in zip(t,x))]
    lst.append(x)
class Fixed:
    def __init__(self,F):
        self.F=F;self.n=n=len(F)
        self.P=P={}
        for i in range(n):
            for step in (-1,1):
                p=(1,0)
                for j in range(i+step,n if step>0 else -1,step):
                    p=compose(F[j-step],p)
                    P[i,j]=p
        self.cy={(i,j):mul(P[j,i],P[i,j]) for i,j in P}
        self.calls=0
        self.boxes=lru_cache(None)(self._boxes)
    def _boxes(self,i,j,R,tie=False):
        # (lower-left, -upper-left, lower-right, -upper-right, order string)
        if j==i+1:return [(-inf,-inf,-inf,-inf,'')]
        if not R:return []
        if j-i<=2**(R-int(tie)):
            def med(m,r):
                if not m:return ''
                return med(m//2,r-1)+str(r)+med(m-1-m//2,r-1)
            return [(-inf,-inf,-inf,-inf,med(j-i-1,R-int(tie)))]
        self.calls+=1
        ans=[]
        for k in range(i+1,j):
            for a,b,l,h,u in self.boxes(i,k,R-1):
                for e,f,c,d,v in self.boxes(k,j,R,True):
                    L=max(l,e);U=-max(h,f)
                    if not L<U:continue
                    A,B,C,D=a,b,c,d
                    if i>=0:
                        A=max(A,app(self.P[k,i],L));B=max(B,-inv(self.P[i,k],U))
                        if tie:
                            low,high=self.cy[i,k]
                            A=max(A,low);B=max(B,-high)
                            if A>=-B:continue
                    if j<self.n:
                        C=max(C,app(self.P[k,j],L));D=max(D,-inv(self.P[j,k],U))
                    x=(A,B,C,D,u+str(R)+v)
                    if max(A,B,C,D)==-inf:return [x]
                    if any(all(a<=b for a,b in zip(t[:4],x)) for t in ans):continue
                    ans[:]=[t for t in ans if not all(a>=b for a,b in zip(t[:4],x))]
                    ans.append(x)
        if tie:
            # May also skip this level when there is no earliest vertex sharing i's slot.
            for x in self.boxes(i,j,R-1,False):
                if any(all(a<=b for a,b in zip(t[:4],x)) for t in ans):continue
                ans[:]=[t for t in ans if not all(a>=b for a,b in zip(t[:4],x))]
                ans.append(x)
        return ans
    def win(self,R):
        res=self.boxes(-1,self.n,R)
        return None if not res else res[0][-1]
if __name__=='__main__':
    from time import perf_counter
    for R in (2,3,4):
        n=2**(R+1)-1
        word="H"*(n//2)+"L"*(1+n//2)
        for w in [2.00001,2.01,2.1,2.2,2.3,2.5,2.7,3.,4.,10.]:
            t=perf_counter()
            p=(1+w*w)*.9999999
            d=[p**abs(i-n//2) for i in range(n)]
            s=Fixed(model(w,word,d));order=s.win(R)
            print(n,w,order,s.calls,s.boxes.cache_info().currsize,round(perf_counter()-t,3),flush=True)
            s.boxes.cache_clear()
