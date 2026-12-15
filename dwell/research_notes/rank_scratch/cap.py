import sympy as s
w=s.symbols('w')
q=1/(w*w+1); B=1/(w-1); r=(w-1)/(w*w+w-1); Z=(w-1)**2/(w*w+2*w-1)
S=2+2*Z
C=Z;D=1/w**2; E=D*(2/r-1)
gmax=4*q*C*(1-B)/(1+q+2*B*(1-q))
for P,g in [(q*C,0),(q*C/B,0),(q*C+(1-q)*gmax/2,gmax)]:
 T=S-4*C+4*P+(4*B*P-4*q*C+(1+q)*g)/(r-q)
 for diff in [T-2*g,T-(g+4*B*P)/r-(g+4*E*P)**2/(16*D*(Z-P))-g]:
  x=s.factor(diff)
  n,d=s.fraction(x)
  print(x)
  print('abs coeff',s.Poly(n.subs(w,w+2),w).all_coeffs(),min(s.Poly(d.subs(w,w+2),w).all_coeffs()))
