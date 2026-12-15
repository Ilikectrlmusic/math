from linear import *
def check(w,n,ds,checkall=False):
    e=path(n)
    words=sorted([s for s in profiles(n) if s<=s[::-1]],key=lambda y:sum(a!=b for a,b in zip(y,y[1:])))
    for word in words:
        left=set(ds)
        for order in sorted(masks(n),key=sum,reverse=True):
            cuts=eliminate(w,word,e,order)
            if cuts is None: continue
            left={d for d in left if not valid(cuts,d)}
            if not left:break
        if left:
            ds=[d for d in ds if d not in left]
            print(w,n,word,len(left),'missed',len(ds),'left',flush=True)
            if not ds:return
    print('win',w,n,len(ds),ds[:6],flush=True)
for w in [3,4,8]:
 L=1+w*w
 for n in [7,8,9]:
    ds=[]
    for a,b in product((1,L-1,(6*L)//10),(1,L-1,(6*L)//10)):
        for c in [1,L-1,L//2,2]:
            p=[a*b*c,b*c,c,1]
            if n==9:p=[L*p[0]-1]+p
            ds.append(tuple(p+p[:n//2][::-1]))
    check(w,n,ds)
