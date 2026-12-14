from explore import solve,F,np
from scales import value
from itertools import combinations,permutations
for q in [F(1,4),F(1,9),F(1,3),F(1,2)]:
    D=float((1-q)/(1+q))
    for N in range(3,7):
        print('q,N',q,N)
        for m in range(1,N//2+1):
            obs={}
            for h in combinations(range(N),m):
                key=''.join('H' if i in h else 'L' for i in range(N))
                obs[key]=solve([float(s=='H') for s in key],[D]*N,range(N))
            print(m,float(value(q,m,N-m)),min(obs.values()),min(obs,key=obs.get),max(obs.values()),max(obs,key=obs.get))
            if q==F(1,4) and N<=4:print(obs)
