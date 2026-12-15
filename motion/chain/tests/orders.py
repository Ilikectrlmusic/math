"""Independent rational certification of the explicit rule on the whole 15-chain."""
from itertools import product
from fractions import Fraction as Q
from collections import Counter
from schedule import choose,visible,level,witness_condition
from rational import check

def small(w,A):
    q=1/(1+w*w);r=(w-1)/(w*w+w-1)
    m=8;n=15
    d=[A**abs(i-m+1) for i in range(n)]
    cnt=Counter()
    for s in product("HL",repeat=n):
        word=''.join(s)
        plan=choose(word)
        order=plan.ranks
        assert min(order)>=1 and max(order)<=3
        cnt[plan.case]+=1
        if plan.direction:
            for i,j in visible(order):
                a=s[i:j]+s[i+1:j+1]
                assert plan.direction*(q**a.count('H')-r**a.count('L'))<0,(word,order,i,j)
        else:assert check(w,word,d,order,True),(word,order)
    print(w,A,dict(cnt),'exact schedule checks passed',flush=True)


def hard31(w,A):
    m=16;n=31
    d=[A**abs(i-m+1) for i in range(n)]
    cnt=Counter()
    for s in product("HL",repeat=m-2):
        word=''.join(s)+'H'+'L'*m
        if 'LL' in word[:m]:continue
        for word1 in (word,word[::-1]):
            order=choose(word1)
            assert check(w,word1,d,order.ranks,True),(word1,order)
            cnt[order.case]+=1
    print(w,A,dict(cnt),'31-node one-sided cores passed',flush=True)

if __name__=='__main__':
    small(Q(21,10),Q(5))
    small(Q(56,25),Q(600,100))
    hard31(Q(17,8),Q(550,100))
