from causal import *
for i in [3,3.45,4,4.65,5,5.5,9,100]:
    for m in range(1,6):
        q=Fraction(100,round(i*100)); c=peak(q,2*m+1)
        u=bridge(q,m);b=[(1,q)]*(m-1)+[(0,q)]*m+[(Fraction(1,2),q)]
        v=(1+u,1+q*u)
        err=[float(frontier(b,c,y-c)-y) for y in v]
        if max(err)>0:print('bridge fail',i,m,err)
        n=m
        for n in range(m,6):
            g=value(q,m,n);u=block(q,m,n)
            b=[(1,q)]*(m-1)+[(0,q)]*n
            v=(1+u,1+q*u)
            err=[float(frontier(b,g,y-g)-y) for y in v]
            if max(err)>0:print('block fail',i,m,n,err)
    print('done',i,flush=True)
