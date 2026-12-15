from test_valley import *
from time import perf_counter
def trial(w,R):
    k=2**R-1
    L=w*w+1
    n=2*k+1
    edge_cases=['L'+'H'*(k-1)+'L'*(k+1),'H'*k+'L'*(k+1),'HLH'+'H'*(k-3)+'L'*(k+1)]
    for x in ([.2,.35,.5,.65,.75,.85,.92,.96,.98,.995,.99999] if R<=3 else [0.96,.99999]):
        A=x*L
        d=[A**abs(i-k) for i in range(n)]
        ok=[Fixed(model(w,s,d)).win(R) for s in edge_cases]
        if all(ok):print(w,R,'first',A,ok,flush=True);return
    print(w,R,'failed',flush=True)
def search7(w):
    L=1+w*w
    seq=sorted(hard(7),key=lambda s:(s!='LHHLLLL',s!='HHHLLLL'))
    for i in [L-1e-5,L*.95,L*.85,L*.7,2,1,1/L+.001]:
        for j in [L-1e-5,L*.95,L*.85,L*.7,2,1,1/L+.001]:
            for k in [L-1e-5,L*.95,L*.85,L*.7,2,1,1/L+.001]:
                d=[i*j*k,i*j,i,1,i,i*j,i*j*k]
                if all(Fixed(model(w,s,d)).win(2) for s in seq):
                    print(w,d,flush=True);return
    print(w,'no 7',flush=True)
if __name__=='__main__':
    for w in [2.01,2.05,2.1,2.2,2.25,2.3,2.4,3.0]:
        search7(w)
        trial(w,3)
    for w in [2.01,2.05,2.1,2.2]:
        trial(w,4)
