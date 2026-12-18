"""RUP replay with just the Python standard library. Rebuild clauses directly from sign masks."""
from collections import defaultdict
from itertools import combinations
from pathlib import Path
import gzip


class Checker:
    def __init__(self):
        self.watch=defaultdict(list)
        self.units=[]
        self.additions=0

    def add(self,clause):
        assert clause and all(clause)
        if len(clause)==1:
            self.units.append(clause[0])
        else:
            assert len(set(clause))==len(clause)
            for literal in clause[:2]:
                self.watch[literal].append(clause)
        self.additions+=1

    def contradiction(self,candidate):
        todo=[-v for v in candidate]+self.units
        assigned=set()
        while todo:
            val=todo.pop()
            if -val in assigned:
                return True
            if val in assigned:
                continue
            assigned.add(val)
            checking=self.watch[-val]
            i=0
            while i<len(checking):
                c=checking[i]
                if c[1]!=-val:
                    c[0],c[1]=c[1],c[0]
                assert c[1]==-val
                if c[0] in assigned:
                    i+=1
                    continue
                for j in range(2,len(c)):
                    if -c[j] not in assigned:
                        c[1],c[j]=c[j],c[1]
                        self.watch[c[1]].append(c)
                        checking[i]=checking[-1]
                        checking.pop()
                        break
                else:
                    if -c[0] in assigned:
                        return True
                    todo.append(c[0])
                    i+=1
        return False


def check(p,cap):
    n=2**(p-1)
    s=Checker()
    # Number the strict comparisons one coordinate at a time, largest index outermost.
    less={}
    counter=0
    for k in range(p):
        for j in range(n):
            for i in range(j):
                counter+=1
                less[k,i,j]=counter
                less[k,j,i]=-counter
        for a,b,c in combinations(range(n),3):
            for i,j in ((a,b),(b,a)):
                s.add([-less[k,i,j],-less[k,j,c],less[k,i,c]])
    for j in range(1,n):
        s.add([less[0,0,j]])

    def positive(a,k):
        plus=k==0 or bool((a%n)>>(p-1-k)&1)
        return plus if a<n else not plus

    meets={}
    for b in range(2*n):
        for a in range(b):
            counter+=1
            meets[a,b]=counter
            for k in range(p):
                if positive(a,k)==positive(b,k):
                    continue
                i,j=(a%n,b%n) if positive(a,k) else (b%n,a%n)
                if i==j:
                    s.add([-counter])
                    break
                s.add([-counter,less[k,i,j]])
    for C in combinations(range(2*n),cap+1):
        s.add([meets[edge] for edge in combinations(C,2)])
    initial=s.additions
    path=Path(f'results/obstruction{p}-{cap}.rup.gz')
    with gzip.open(path,'rt') as proof:
        for lineno,line in enumerate(proof,1):
            if line.startswith('d '): # learned facts remain true even when the solver drops them
                continue
            *c,zero=map(int,line.split())
            assert zero==0 and all(0<abs(l)<=counter for l in c)
            assert s.contradiction(c), (lineno,c)
            if not c:
                print('verified p',p,'cap',cap,'variables',counter,'initial',initial,
                      'RUP including empty',s.additions-initial+1)
                return
            s.add(c)
    raise ValueError('No empty clause')


if __name__=='__main__':
    assert __debug__
    for p in range(2,5):
        check(p,p)
