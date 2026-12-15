"""Floating-point proposal search for bounded feedback. No proof relies on these decisions."""
from online import sweep
from schedule import choose
from itertools import product
from time import perf_counter
def sweep_all(w=2.1,b=5,R=3,extra=.001):
    n=2**(R+1)-1
    d=[b**abs(i-n//2) for i in range(n)]
    lo=0;hi=1
    t0=perf_counter()
    last=[]
    for s in product('HL',repeat=n):
        if s>s[::-1]:continue
        word=''.join(s)
        oo=choose(word)
        while not sweep(word,w,d,extra,hi,oo.ranks,False):
            lo=hi;hi*=2
            last.append([word,oo.case,lo])
            if hi>1e50:
                print('infeasible or numeric failure',w,b,extra,word,oo.case,flush=True)
                return
    print('full',w,b,extra,hi,last[-3:],round(perf_counter()-t0,2),flush=True)
if __name__=='__main__':
    for w,b in [(2.1,5),(2.05,5),(2.2,5.5),(2.15,5.5),(2.22,6),(2.24,6)]:
        for extra in [0.01,0.001,0.000001]:
            sweep_all(w,b,3,extra)
