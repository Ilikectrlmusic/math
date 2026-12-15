"""Infimum peak force retaining H=1/2. Symmetric one-way bound 0<=p<=1."""
import math

def critical(L,p):
    assert L>=1 and 0<=p<=1
    if L<=3:return L,'parallel'
    if p==0:
        if (L-1)**2>4*L+1.e-12:return math.inf,'excluded'
        return max(L,2*L*(L-3)/(L-1)),'instant'
    if (L-2)**2<=3-2*p+1.e-13:
        return 2*L,'early'
    s=max(1,2*p)
    if s*(L-1)**2>2*L+1.e-13:return math.inf,'excluded'
    y=(s*(L-1)-2)/(s-p)
    z=1+p-s
    k=(L*y-s*(L-1)+z)/(L*z)
    return 2*L*max(1.,y,k),('first','second','extension')[[1.,y,k].index(max(1.,y,k))]
