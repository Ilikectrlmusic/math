"""Grid-aware finite startup for a fixed affine plant, using exact rational kinematics."""
from device import Device,Q
from online import decide
from replay import text_gzip
from fractions import Fraction
from random import Random
from pathlib import Path
from time import perf_counter
import gzip,csv

class Grid(Device):
    def __init__(self):
        super().__init__()
        self.step=Q(1,2**46)
        self.probe=tuple(self.round(u) for u in self.probe)
        self.G=self.S-Q(5,2)*self.step
        self.actual=self.S-self.step/4
        self.small=Q(1,10**18)
        self.noise=Q(1,10**40)
        assert self.line.cache_info().currsize==0
        assert Q(1,3)<min(self.probe)<=max(self.probe)<1
        e,g=self.noise,self.small
        assert self.G + 2*(184*e+self.step) + 2*(2*e+2*e/g) + 512*g < self.actual
        assert 3*e+32*e/(self.q*self.step)+self.step/2<Q(1,2)
        for group in self.boxes.values():
            assert all(-1<self.Y+4*self.scale*lo<=self.Y+4*self.scale*hi<0 for lo,hi in group)
    def round(self,z):
        return round(z/self.step)*self.step
    def gridrun(self,k,xi,rng,noise=None,delay=None,with_trace=False):
        n=self.n;step=self.step;U=self.probe
        g=self.small if delay is None else delay
        e=self.noise if noise is None else noise
        err=lambda: rng.choice((-e,e))
        a=[z*u-v for z,u,v in zip(k,U,xi)]
        s=[min(1+U[i],max(self.q*U[i]-1,a[i]+2*err())) for i in range(n)]
        label=''.join('H' if 2*v>=self.Y else 'L' for v in s)
        program,box,lines=self.plan(label)
        x=[None]*n;reply=[None]*n;du=[None]*n;tau=[None]*n
        T=2+4*g
        for h,batch in enumerate(program):
            for i,*_ in batch:tau[i]=1+2*h*g
            decide(batch,x,reply)
            for i,*_ in batch:
                lo=max(self.q,(s[i]-1)/U[i]);hi=min(Q(1),(s[i]+1)/U[i])
                t=self.Y+4*self.scale*x[i]
                v=(t-2*s[i])/(lo if t>2*s[i] else hi)
                z=self.round(v)
                du[i]=z if z else (-step if v<0 else step)
            for i,*_ in batch:
                estimate=s[i]+a[i]+du[i]*k[i]+(err()-err())/g
                reply[i]=int(estimate>self.X)
        def velocity(t):
            return [a[i]*t+k[i]*du[i]*max(0,t-tau[i]) for i in range(n)]
        def diff(q):return max(abs(x-y) for x,y in zip(q,q[1:]))
        ts=sorted(set([0]+tau+[T]))
        speeds=[velocity(t) for t in ts]
        last=speeds[-1]
        reset=[]
        errors=[]
        for i in range(n):
            vT=last[i]+err()
            v0=a[i]*tau[i]+err()
            gain=min(Q(1),max(self.q,((vT-v0)/(T-tau[i])-s[i])/du[i]))
            errors.append(abs(gain-k[i]))
            reset.append(self.round(U[i]-(vT+s[i])/gain))
        end=[last[i]+reset[i]*k[i]-xi[i] for i in range(n)]
        ts.append(T+1);speeds.append(end)
        peak=max(map(diff,speeds))
        amp=max(max(map(abs,reset)),max(abs(z+y) for z,y in zip(U,du)),max(U))
        if e<=self.noise and g==self.small:
            assert peak<=self.actual and max(errors)<=4*e/step and max(map(abs,end))<Q(1,2)
        assert amp<=200/self.q and all((t/step).denominator==1 for t in [*U,*du,*reset])
        result=[float(peak-self.actual),float(peak-self.S),int(peak>self.actual),
                int(peak>self.S),float(amp),float(max(errors)),float(max(map(abs,end)))]
        return result if not with_trace else (result,ts,speeds,tau,du,reset)
def main():
    grid=Grid();start=perf_counter()
    count=0
    with gzip.open('data/parameters.csv.gz','rt') as g,text_gzip('data/grid.csv.gz') as f:
        reader=csv.reader(g);next(reader)
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['group','seed','rep','time_exp','noise_exp','diff_target','diff_S','violates_target','violates_S','max_torque','gain_error','reset_speed'])
        for line in reader:
            group,seed,rep=line[:3]
            k=list(map(Q,line[3:18]));xi=list(map(Q,line[18:33]))
            for i,j in [(18,40),(18,34),(18,30),(15,30),(12,24),(9,18)]:
                rng=Random(int(seed)*100000+int(rep))
                st=grid.gridrun(k,xi,rng,noise=Q(1,10**j),delay=Q(1,10**i))
                writer.writerow([group,seed,rep,i,j]+st)
                count+=1
            if count%2688==0:print(count,'runs',round(perf_counter()-start,2),'s',flush=True)
    print('done',count)
if __name__=='__main__':main()
