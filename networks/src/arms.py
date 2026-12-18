"""Finite-time numerical stress test, distinct from the analytic certificate.

Normalized time, displacement and velocity. Relative angles avoid subtracting pi/2.
The controller sees generalized momentum increments, not the true k or xi.
"""
import json
from pathlib import Path
import numpy as np
from .lift import design

SEED = 20261216
N = 128
WAIT = 1e-10
READ = WAIT/8


def fixtures():
    rng = np.random.default_rng(SEED)
    k = rng.uniform(.1,1,(N,5,1))
    xi = rng.uniform(-1,1,(N,5,2))
    # All endpoint gain patterns paired with sign patterns, then each directed
    # edge and component forced to attain the first-segment peak.
    b = ((np.arange(32)[:,None] >> np.arange(5))&1)[:,:,None]
    k[:32] = .1+.9*b
    xi[:32] = np.where(np.concatenate((b,1-b),axis=2),-1,1)
    k[32:64] = .1+.9*b
    xi[32:64] = np.where(np.concatenate((b,1-b),axis=2),1,-1)
    s = 64
    for i in range(5):
        for a,c in [(i,(i+1)%5),((i+1)%5,i)]:
            for axis in (0,1):
                k[s,a],k[s,c] = 1.,.1
                xi[s,a,axis],xi[s,c,axis] = -1.,1.
                s += 1
    return k,xi


def norm(x):
    return np.max(np.abs(x),axis=tuple(range(1,x.ndim)))


def mul(M,x):
    a,b,c=M
    return np.stack((a*x[...,0]+b*x[...,1],b*x[...,0]+c*x[...,1]),axis=-1)


def solve(M,x):
    a,b,c=M
    return mul((c,-b,a),x)/(a*c-b*b)[...,None]


class Arms:
    def __init__(self,h,g,n,theta,k,xi):
        self.h2,self.g,self.n = h*h,g,n
        self.a,self.b,self.d,self.m,self.r=theta.T
        self.M0=(self.a+self.b+2*self.d,self.b+self.d,self.b)
        self.k,self.xi=k,xi

    def mass(self,x):
        co = self.d*np.cos(self.h2*x[...,1])
        return self.a+self.b+2*co,self.b+co,self.b

    def gravity(self,x):
        both = -self.g*self.r*np.sin(self.h2*x.sum(axis=-1))
        return np.stack((both-self.g*self.m*np.sin(self.h2*x[...,0]),both),axis=-1)

    def rhs(self,state,drive):
        x,v = state[...,:2],state[...,2:4]
        u,w = v[...,0],v[...,1]
        sn = self.h2*self.d*np.sin(self.h2*x[...,1])
        coriolis = np.stack((-sn*(2*u*w+w*w),sn*u*u),axis=-1)
        f = coriolis+self.gravity(x)
        mdotv = np.stack((-sn*w*(2*u+w),-sn*w*u),axis=-1)
        return np.concatenate((v,solve(self.mass(x),drive-f),f-mdotv),axis=-1)

    def integrate(self,initial,U,duration,steps):
        # Integrate in increments to retain information during the tiny readout.
        drive = mul(self.M0,self.k*U-self.xi)
        dt = np.asarray(duration)/steps
        inc = np.zeros((*initial.shape[:-1],6))
        base = inc.copy()
        base[...,:4] = initial
        path = []
        for _ in range(steps):
            a = base+inc
            k1 = self.rhs(a,drive)
            k2 = self.rhs(a+.5*dt*k1,drive)
            k3 = self.rhs(a+.5*dt*k2,drive)
            k4 = self.rhs(a+dt*k3,drive)
            inc += dt*(k1+2*k2+2*k3+k4)/6
            path.append(initial+inc[...,:4])
        return np.array(path),inc

    def observe(self,start,inc,duration):
        # Uses only states and quadrature of (C - Mdot)v + gravity.
        x = start[...,:2]
        delta = self.h2*inc[...,1]
        dc = -2*self.d*np.sin(self.h2*x[...,1]+.5*delta)*np.sin(.5*delta)
        impulse = (mul(self.mass(x+inc[...,:2]),inc[...,2:4])
                   +mul((2*dc,dc,0.),start[...,2:4])+inc[...,4:])
        return solve(self.M0,impulse)/duration

    def run(self,policy):
        table,pilot,low,high,cut = policy
        initial = np.zeros_like(np.concatenate([self.xi,self.xi],axis=-1))
        U0 = np.broadcast_to(pilot[None,:,None],self.xi.shape)
        first,inc = self.integrate(initial,U0,1.,self.n)
        alpha = self.observe(initial,inc,1.)
        delays = (WAIT if len(low)>1 else 0.)*np.arange(5)[None,:,None]/4
        moved,_ = self.integrate(first[-1],U0,delays,1)
        start = moved[-1]
        al = np.clip(alpha,.1*U0-1,U0+1)
        a = np.maximum(.1,((al-1)/U0).max(axis=-1,keepdims=True))
        b = np.minimum(1.,((al+1)/U0).min(axis=-1,keepdims=True))
        D = np.zeros_like(alpha)
        khat = np.zeros_like(self.k)
        states = np.zeros((N,5),dtype=int)
        ranks = np.zeros_like(states)
        bits = np.zeros_like(states)
        y = np.zeros_like(alpha)
        for j,layer in enumerate(table):
            idx = states[:,j]
            r = np.array([row['rank'] for row in layer])[idx]-1
            ranks[:,j] = r+1
            center = .5*(low[r,None]+high[r,None])
            raw = 2*(center-2*al[:,j])/(a[:,j]+b[:,j])
            D[:,j] = raw
            tiny = np.max(abs(raw),axis=1)<1e-12
            D[tiny,j,0] = 1e-12
            # Parallel plant array, but only agent j's observation is used.
            _,probe = self.integrate(start,U0+D,READ,1)
            diff = self.observe(start,probe,READ)[:,j]-alpha[:,j]
            est = (diff*D[:,j]).sum(axis=-1)/(D[:,j]**2).sum(axis=-1)
            khat[:,j,0] = np.clip(est,.1,1.)
            y[:,j] = 2*alpha[:,j]+khat[:,j]*raw
            bits[:,j] = y[:,j].max(axis=1)>cut
            if j<4:
                states[:,j+1] = np.array([row['send'] for row in layer])[idx,bits[:,j]]
        xihat = khat*U0-alpha
        U1 = U0+D
        second,_ = self.integrate(start,U1,1.,self.n)
        # Deterministic shooting with estimated parameters only.
        model = Arms(self.h2**.5,self.g,self.n,np.array([self.a,self.b,self.d,self.m,self.r]).T,khat,xihat)
        accel = -second[-1,...,2:].copy()
        for _ in range(12):
            U2 = (accel+xihat)/khat
            trial,_ = model.integrate(second[-1],U2,1.,self.n)
            res = trial[-1,...,2:]
            if np.max(abs(res))<5e-14:
                break
            accel -= res
        third,_ = self.integrate(second[-1],U2,1.,self.n)
        U3 = (xihat+solve(self.M0,self.gravity(third[-1,...,:2])))/khat
        hold,_ = self.integrate(third[-1],U3,1.-delays,self.n)
        # Audit all commands on one common grid, including exact switching instants.
        commands = np.array([U0,U1,U2,U3])
        values = [initial]
        switches = np.arange(1.,4.)[:,None]+delays[0,:,0]
        times = np.unique(np.r_[np.arange(4*self.n+1)/self.n,switches.ravel()])
        for t,u in zip(times,times[1:]):
            phase = (t>=switches).sum(axis=0)
            command = commands[phase,:,np.arange(5),:].transpose(1,0,2)
            x,_ = self.integrate(values[-1],command,u-t,1)
            values.append(x[-1])
        traj = np.stack(values,axis=1)
        vel = traj[...,2:]
        edge = np.abs(vel-np.roll(vel,-1,axis=2))
        peak = norm(edge)
        iv = np.stack((self.k*U0-self.xi,2*(self.k*U0-self.xi)+self.k*D),axis=1)
        ideal = norm(iv-np.roll(iv,-1,axis=2))
        out = dict(peak=peak,ideal=ideal,terminal=norm(vel[:,-1]),
                   shooting=norm(res),end_difference=norm(hold[-1]-traj[:,-1]),
                   ident=norm(khat-self.k),bias=norm(xihat-self.xi),
                   input=norm(commands.swapaxes(0,1)),
                   torque=norm(mul(self.M0,commands).swapaxes(0,1)),
                   commands=commands.swapaxes(0,1),rank=ranks,bit=bits,
                   at_peak=times[edge.max(axis=(2,3)).argmax(axis=1)],
                   min_probe=np.min(abs(D).max(axis=-1),axis=1),
                   response_error=norm(second[-1,...,2:]-iv[:,1]-delays*alpha))
        assert all(np.isfinite(v).all() for v in out.values())
        return out


def policies():
    t,table,u,lo,hi,cut,gamma,S = design()
    z = float((S-2)/2)
    silent = 2*z/.9
    ym = 2+(4*.1*z-float(S))/.9
    return np.array(t,float), dict(
        ring=(table,np.array(u,float),np.array(lo,float),np.array(hi,float),float(cut)),
        silent=([[{'rank':1,'send':[0,0]}] for _ in range(5)],np.full(5,silent),
                np.array([ym]),np.array([ym+float(S)]),ym+float(S)/2))


def main():
    th,ctrl = policies()
    k,xi = fixtures()
    folder = Path('results')
    raw = dict(theta=th,k=k,xi=xi)
    print('plane,h,method,steps,peak,ideal,abs_peak_diff,response_error,terminal,ident,bias,shooting,grid_end_error,max_input,max_torque,min_probe')
    for g,plane,tiny in [(9.8,'vertical',4e-7),(0.,'horizontal',.00025)]:
        for h in [.05,.025,.0125,.00625,.001,tiny]:
            for name,policy in ctrl.items():
                for n in (8,16,32):
                    o = Arms(h,g,n,th,k,xi).run(policy)
                    prefix = f'{plane}_{h}_{name}_{n}'
                    raw.update({f'{prefix}_{key}':v for key,v in o.items()})
                    p,i = o['peak'],o['ideal']
                    line = [p.max(),i.max(),abs(p-i).max()]+[o[key].max() for key in
                        ('response_error','terminal','ident','bias','shooting','end_difference','input','torque')]
                    line.append(o['min_probe'].min())
                    print(plane,h,name,n,*map(lambda x:format(x,'.15g'),line),sep=',',flush=True)
    np.savez_compressed(folder/'arms.npz',**raw)


if __name__=='__main__':
    main()
