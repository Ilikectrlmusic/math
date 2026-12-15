"""Check the small-delay expansion symbolically and at high precision."""
import sympy as s
import mpmath as m
import csv
x,a,A=s.symbols('x a A',positive=True)
r=s.sqrt(2)-1;k=s.expand(r**2);q=s.sqrt(2)/4
C=a*x/r-2*q*a*a*x*x/(k*A)
phi=lambda u,v:3*u-v-2*s.sqrt(2*u*(u-v))
def vanishes(y):
    for i in range(3):assert s.simplify(s.diff(y,x,i).subs(x,0))==0
vanishes(k*(A-C)-phi(A+C,-2*a*x))
vanishes(k*(A-C)-phi(A,-a*x)-q*a*a*x*x/A)
print('symbolic checks through order 2: passed')
m.mp.dps=65
r=m.sqrt(2)-1;k=r*r;q=m.sqrt(2)/4
phi=lambda u,v:3*u-v-2*m.sqrt(2*u*(u-v))
rows=[]
for h in map(m.mpf,['.01','.05','.10','.15','.20','.24']):
    a=h/2;A=.5+a;g=.5-a
    for eta in map(m.mpf,['1e-10','1e-7','1e-4','.01','.05','.1','.2','.3','.4']):
        T=phi(A,-a*eta)
        if not (eta<r and T>2*a*eta and A-T/k<g-2*a):continue
        c=m.findroot(lambda u:k*(A-u)-phi(A+u,-2*a*eta),(0,a))
        best=k*(A-c)
        assert 0<c<a and best>T and eta<m.sqrt(2*(1+2*a*eta/(A+c)))-1<1
        rel=1-T/best;coef=q*a**2/(k*A*A)
        if eta<m.mpf('1e-9'):
            assert abs(rel/(eta**2*coef)-1)<m.mpf('1e-8')
        rows.append(list(map(float,[h,eta,c,1/best,1/T,rel,rel/eta**2,coef])))
with open('results/symmetry.csv','w') as f:
    w=csv.writer(f);w.writerow('h eta threshold optimum sign saving normalized limit'.split());w.writerows(rows)
print('points satisfying sufficient conditions',len(rows))
for row in rows:
    if row[0]==.2:print(row)
