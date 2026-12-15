"""Finite converse and implementable bound for the two scalar Lagrangians.
All comparisons use Fractions. L=0 denotes a single real payload.
"""
from fractions import Fraction as F
from itertools import product
from math import isqrt
import csv
from pathlib import Path
import sympy as sp
S=10**19
x=F(isqrt(2*S*S),S);assert x*x<2<(x+F(1,S))**2
kl=6-4*(x+F(1,S));kh=6-4*x
e=F('0.0001');n=F('1e-13');U=F('.5')
t=e/50;lag=e/100;t0=2*t+lag;w=F('.0001');mu=F('1e-6')
def cert(h,L):
    g=U*(1-h)
    d=U-g/L if L else U
    # Converse from two messages or a single centered force range.
    a=1-mu
    ds=d+mu/L if L else d
    rad=kh*ds/a+2*e if L else kh*U/a
    shift=n*a/(rad+n)
    assert shift<mu and mu<g
    lo=shift/n
    # Explicit pilot, measurement errors and implemented commands.
    E=3*n/t
    A=E/(1-E)
    B=U*A+n/(2*t*(1-E))
    assert A+2*B < w*U*h
    v=10*(A+B)
    assert (12*t0+2*v)<e
    err=7*t0+v
    assert U+kh*U/2+err<1
    first=(1-w)*kl*d-err-n
    assert first>0
    up=1/first
    assert 1+(U+kh*U/2+err+n)*up<up
    assert lo < 1/(kh*d) and 1/(kl*d)<up
    floor=lambda q:(10**9*q//1)/1.e9
    ceil=lambda q:-floor(-q)
    return dict(h=float(h),L=L,lower=floor(lo),limit=float(1/(kl*d)),upper=ceil(up),
          ratio=ceil(up/lo),pair=ceil((12*t0+2*v)/e),absolute=ceil(U+kh*U/2+err),
          det_lower=floor(first),A=ceil(A),B=ceil(B))
def colors(n,L):
    # Exhaust every partition of n ordered points into <=L unlabeled classes,
    # including nonconsecutive cells. Restricted growth strings, no symmetry copies.
    def generate(code,maxcode):
        if len(code)==n:
            yield code
        else:
            for b in range(min(maxcode+2,L)):
                yield from generate(code+[b],max(b,maxcode))
    best=n;total=0
    for code in generate([0],0):
        total+=1
        best=min(best,max(n-1-code.index(i)-code[::-1].index(i) for i in set(code)))
    assert best==(n-1)//L
    return n,L,total,best
def main():
    z=sp.Symbol('z')
    f=2*z*(1-z)/(1+z)
    assert sp.simplify(sp.diff(f,z).subs(z,sp.sqrt(2)-1))==0
    assert sp.simplify(f.subs(z,sp.sqrt(2)-1)-(6-4*sp.sqrt(2)))==0
    assert sp.simplify(sp.diff(f,z,2)+8/(1+z)**3)==0
    print('calculus checks',f,sp.simplify(sp.diff(f,z,2)))
    for L in (1,2,3,4,5):
        print('unlabeled partitions: n,L,total,best spread',*colors(10,L))
    rows=[cert(h,L) for h,L in product(map(F,['.05','.2','.5','.8']),(1,2,3,4,8,16,0))]
    print('widest certified ratio',max(d['ratio'] for d in rows))
    with Path('results/alphabet.csv').open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
    for d in rows:
        if d['h']==.2:print(d['L'],d['lower'],d['limit'],d['upper'])
if __name__=='__main__':main()
