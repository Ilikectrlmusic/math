"""Independent high precision closed-loop integration for every joint design case.
Read only the plant and additive measurement errors. Do not replay the other solver's
actions. Matrix equations here use LU solves in mpmath at 55 decimal digits.
"""
from pathlib import Path
import mpmath as mp
import csv,json
import numpy as np
import gzip
mp.mp.dps=55
R=mp.mpf
rho=R('1e-7');H=R('1e-8');q=R('.999');c0=R('.004');half=R('.5')
def case(parameters,noise,sub=1):
    # state in normalized time; fixed steps on each smooth arc.
    N=5
    P=[[R(x) for x in row] for row in parameters]
    X=[mp.matrix(4,1) for _ in P]
    impulses=[mp.matrix(2,1) for _ in P]
    anglescale=rho**2
    T=R(0);trace=[];peak=R(0)
    def field(j,Y,U):
        a,b,c,f,g=P[j]
        y,z,v,w=Y
        y*=anglescale;z*=anglescale
        A=mp.matrix([[a,c*mp.cos(y-z)],[c*mp.cos(y-z),b]])
        b1=U[0]-f*mp.cos(y)-c*mp.sin(y-z)*w*w*anglescale
        b2=U[1]-g*mp.cos(z)+c*mp.sin(y-z)*v*v*anglescale
        # adjugate applied through matrix entries
        det=A[0,0]*A[1,1]-A[0,1]**2
        return mp.matrix([v,w,(b1*A[1,1]-b2*A[0,1])/det,(b2*A[0,0]-b1*A[0,1])/det])
    def hold(end,inputs):
        nonlocal T,peak
        points=[]
        assert end>T
        h=(end-T)/sub
        for j,U in enumerate(inputs):
            assert max(map(abs,U))<=half
            Y=X[j]
            for _ in range(sub):
                k1=field(j,Y,U)
                k2=field(j,Y+h*k1/2,U)
                k3=field(j,Y+h*k2/2,U)
                k4=field(j,Y+h*k3,U)
                Y=Y+h*(k1+2*k2+2*k3+k4)/6
            X[j]=Y;impulses[j]=impulses[j]+(end-T)*U
            obs=mp.matrix([Y[2+i]+R(noise[len(trace),j,i]) for i in range(2)])
            points.append((U,Y,obs,impulses[j]))
        peak=max(peak,*[max(Y[k] for Y in X)-min(Y[k] for Y in X) for k in [2,3]])
        trace.append((end,points))
        T=end
    for j,u in enumerate([[half,half],[-half,half],[half,-half]],1):hold(j*H,[mp.matrix(u)]*N)
    coeff=[]
    for j in range(5):
        Z=[];Y=[];prev=mp.matrix(2,1)
        for _,col in trace:
            U,_,obs,_=col[j]
            Z.append([*((obs-prev)/H),1]);Y.append(list(U));prev=obs
        coeff.append((mp.inverse(mp.matrix(Z))*mp.matrix(Y)).T)
    def actual(time,y,z):
        hold(time,[L*mp.matrix([q*y-c0*z,z,1]) for L in coeff])
    actual(R('.2'),R('.1'),1)
    actual(R('.4'),R('.1'),-1)
    split=R('.08749757923536161')
    left=-coeff[0][0,2]<=split
    sign=1 if left else -1
    ctr=(split-sign*R('.4'))/2;rad=R('.3')-sign*split/2
    end=R('.41421356237309503') if left else R('.4942316059396541')
    actual(end,ctr+sign*rad,0)
    actual(R(1),ctr-sign*rad,0)
    err=[];fit=[]
    for j in range(5):
        z=[];p=[]
        for k in (3,5,6):
            s,pts=trace[k]
            z.append([*pts[j][2],s]);p.append(list(pts[j][3]))
        L=(mp.inverse(mp.matrix(z))*mp.matrix(p)).T
        F=[L[0,0],L[1,1],L[1,0],L[0,2],L[1,2]]
        fit.append(F)
        err.append([abs(a-b)*10**15 for a,b in zip(F,P[j])])
    return trace,fit,err,peak*10**5
def txt(v):return mp.nstr(v,45)
def main():
    bounds=json.loads(Path('results/coupled_bound.json').read_text())
    result=[];worst=np.zeros(5)
    with open('results/mp_tape.jsonl.gz','wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as raw:
        for ID in [5,1,9,13]:
            with np.load('results/joint_%02d.npz'%ID) as z:
                P=z['plant'];noise=z['noise'];ref=z['fit'].astype(np.longdouble)
            for i,(plant,E) in enumerate(zip(P,noise)):
                tr,fit,errors,pk=case(plant,E)
                mx=[max(row[k] for row in errors) for k in range(5)]
                diff=abs(ref[i]-np.array([[txt(v) for v in row] for row in fit],dtype=np.longdouble)).max()*10**15
                assert all(t<R(str(b)) for t,b in zip(mx,bounds['coordinate_upper'])) and pk<R(str(bounds['pair']))
                worst=np.maximum(worst,np.asarray(mx,float))
                result.append([ID,i,txt(pk),*map(txt,mx),float(diff)])
                output=dict(id=ID,index=i,fitted=[[txt(x) for x in row] for row in fit],
                     tape=[[txt(s),[[txt(x) for item in row for x in item] for row in pts]] for s,pts in tr])
                raw.write((json.dumps(output,separators=(',',':'))+'\n').encode())
                if i in [0,15]:
                    more=case(plant,E,2)[1]
                    assert max(abs(a-b) for y,z in zip(fit,more) for a,b in zip(y,z))<R('1e-23')
            print('ID',ID,'n',len(P),'worst values so far',worst,flush=True)
    with open('results/mp_check.csv','w') as f:
        w=csv.writer(f);w.writerow('id index v a b c f e precision_diff'.split());w.writerows(result)
    print('trials',len(result),'largest scaled arithmetic change',max(row[-1] for row in result))
if __name__=='__main__':main()
