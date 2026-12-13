"""Independent Python ODE and controller. No use of the C++ solver or its event path."""
from pathlib import Path
import json, numpy as np, pandas as pd
from scipy.integrate import solve_ivp

config=json.loads(Path('config.json').read_text())
V=np.mean(config['x0'],0); Q=np.mean(config['y0'],0); T=config['T']
P=np.asarray(config['theta'])
g=config['g']

def mechanical(theta,q,v):
    a,b,d,m,n=theta
    C=np.cos(q[1]);S=np.sin(q[1])
    M=np.array([[a+b+2*d*C,b+d*C],[b+d*C,b]])
    friction=d*S*np.array([[-v[1],-v[0]-v[1]],[v[0],0.]])
    gravity=g*np.array([m*np.cos(q[0])+n*np.cos(q.sum()),n*np.cos(q.sum())])
    return M,friction@v+gravity

def terms(theta,q,v,acc,jerk):
    # Complex directional differentiation of the inverse dynamics, versus analytic code in held.cpp.
    i=1.e-18j
    M,F=mechanical(theta,q+i*v,v+i*acc)
    F=F+M@(acc+i*jerk)
    d=F.imag/1.e-18
    return M.real,F.real,d,np.linalg.solve(M.real,d)

def rhs(t,x,tau,theta):
    M,b=mechanical(theta,Q+t*V+x[:2],V+x[2:])
    return np.r_[x[2:],np.linalg.solve(M,tau-b)]

def bound(v,m,u):
    e=max(abs(v),abs(m))
    if abs(u)>0:
        s=(m-v+6*u)/(12*u)
        if 0<s<1:e=max(e,abs((1-s)*v+s*m+6*s*(1-s)*u))
    return e

def verify(eps=1.e-4):
    K=int(np.ceil(T/(config['Hfactor']*eps**(1/3))))
    H=T/K;gain=.22/H
    table=np.loadtxt('results/centre.csv',delimiter=',',skiprows=1)
    B=np.stack([np.interp(np.linspace(0,T,K+1),table[:,0],r) for r in table[:,1:3].T],axis=1)
    Y=np.zeros((5,4));counts=np.zeros(5,int)
    velocity=0.;pos=0.;local=[]
    for k in range(K):
        # Polynomial coefficients in physical time.
        d1=-H*H*B[k]/12; d2=H*(2*B[k]+B[k+1])/12; d3=-(B[k]+B[k+1])/12
        def ref(z):
            return np.array([z*(d1+z*(d2+z*d3)),d1+z*(2*d2+z*3*d3),2*d2+z*6*d3,6*d3])
        def quantities(theta,z):
            q,v,a,j=ref(z)
            return terms(theta,q+Q+V*(k*H+z),v+V,a,j)
        knots=[]
        for i,theta in enumerate(P):
            mag=np.max(np.abs([quantities(theta,z)[3] for z in (0,H/2,H)]))
            w=max(config['frequency_floor'],np.sqrt(mag/(6*(1-config['margin']))))
            m=max(1,int(np.ceil(w*H/np.sqrt(eps))))
            z=np.linspace(0,H,m+1)
            a=quantities(theta,0)[3]*(H/m)**2/12
            rr=ref(0)
            target=-(Y[i,:2]-rr[0])*gain-a
            risk=max(bound(*u) for u in zip(Y[i,2:]-rr[1],target,a))
            if not k or risk>(1-.5*config['margin'])*.5*eps:z=np.insert(z,1,H/(2*m))
            knots.append((z,H/m))
        grid=np.unique(np.concatenate([a for a,_ in knots]))
        times=np.unique(np.concatenate([np.linspace(l,r,37) for l,r in zip(grid,grid[1:])]))
        path=np.zeros((5,4,len(times)))
        for i,(z,h) in enumerate(knots):
            for low,high in zip(z,z[1:]):
                t=k*H+low;dt=high-low
                M,F,d,A=quantities(P[i],low)
                r=ref(low);e=Y[i]-np.hstack(r[:2])
                target=-gain*e[:2]-h*h*A/12
                u=F+dt*d/2+M@((target-e[2:])/dt)
                a=solve_ivp(rhs,(t,k*H+high),Y[i],method='DOP853',rtol=1.e-11,atol=2.e-15,
                            args=(u,P[i]),dense_output=True)
                assert a.success
                ok=(times>=low)&(times<=high)
                path[i][:,ok]=a.sol(k*H+times[ok])
                Y[i]=a.y[:,-1]
                counts[i]+=1
        extent=np.ptp(path,axis=0)
        dv=np.max(extent[2:])/eps; dp=np.max(extent[:2])/eps**1.25
        velocity=max(velocity,dv); pos=max(pos,dp)
        local.append([k,(k+1)*H,dv,dp,*counts])
    base=pd.read_csv('results/correct.csv')
    row=base[(base.kind=='full')&(base.rule=='table')&(base.cuts==24)&(base.eps==eps)].iloc[0]
    report=dict(counts=counts.tolist(),total=int(counts.sum()),vel=velocity,pos=pos,
                vel_cpp=float(row.vel),pos_cpp=float(row.pos))
    print(report)
    assert counts.tolist()==[int(row[f'arm{i+1}']) for i in range(5)]
    assert abs(velocity-row.vel)<.002 and abs(pos-row.pos)<.002
    Path('results/independent.json').write_text(json.dumps(report,indent=2))
    np.savetxt('results/independent.csv',local,header='block,t,v_ratio,p_ratio,n1,n2,n3,n4,n5',delimiter=',',comments='')

if __name__=='__main__':verify()
