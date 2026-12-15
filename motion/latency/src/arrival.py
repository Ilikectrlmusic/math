"""Fixed rational times implemented in extended precision. One reliable bit,
available at 40 percent of the normalized observation window. Local integration."""
from single import np,pd,r,data,U,e,n,t,shrink,Path
import json
def late(z,noise,method):
    g=r('.4');z=z.astype(r)
    m=np.stack([r('.95')+r('.05')*z[:,0],r('.15')+r('.05')*z[:,2]],1)
    f=np.stack([g*z[:,1],r('.1')*z[:,3]],1)
    hist=[];times=[];s=r(0)
    v=np.zeros_like(m);P=v.copy();pos=v.copy()
    def hold(u,end):
        nonlocal s,pos,v,P
        u=np.broadcast_to(u,m.shape)
        acc=(u-f)/m;dt=end-s
        assert np.min(dt)>0
        pos=pos+dt*(v+dt*acc/2)
        v=v+dt*acc
        P=P+dt*u
        obs=v+noise[:,len(hist),:]*n
        hist.append(np.stack([u,acc,v,obs,pos,P],-1))
        times.append(np.broadcast_to(end,(len(v),1)));s=end
        return obs,P
    y1,_=hold(U,t);y2,_=hold(-U,2*t)
    a0=(2*U*t)/(2*y1-y2);f0=-a0*y2/(2*t)
    level=r('.08749757923536161') if method in ('biased','threshold') else r(0)
    prefix=r('.1') if method in ('biased','prefix') else r(0)
    hold(f0+a0*shrink*prefix,r('.4'))
    left=(-f0[:,0:1]<=level)
    direction=np.where(left,r(1),r(-1))
    center=(level-direction*g)/2
    half=r('.3')-direction*level/2
    if method=='biased':
        u=np.where(left,r('.41421356237309503'),r('.4942316059396541'))
    else:
        A=2*half;B=r('.4')*(abs(prefix-center)-half)
        u=np.maximum(r('.4'),np.sqrt(2*(1-B/A))-1)
    y,p=hold(f0+a0*shrink*(center+direction*half),u)
    yend,Pend=hold(f0+a0*shrink*(center-direction*half),r(1))
    ma=(p-u*Pend)/(y-u*yend);fb=Pend-ma*yend
    hist=np.array(hist);v=hist[...,2]
    table=pd.DataFrame(dict(scaled=np.maximum(abs(ma-m),abs(fb-f)).max(1)/n,
            v=abs(v[:,:,0]-v[:,:,1]).max(0)/e,absolute=abs(v).max((0,2)),
            tau=abs(hist[...,0]).max((0,2))/U,bit=left[:,0].astype(int)),dtype=float)
    table['method']=method
    assert table[['v','absolute','tau']].max().max()<=1
    if method=='biased':assert table.scaled.max()<json.loads(Path('results/late_finite.json').read_text())['explicit_upper']
    return table,dict(plant=np.stack([m,f],2),times=times,trace=hist,noise=noise*n,
          sent=left,fit=np.stack([ma,fb],2),pilot=np.stack([a0,f0],2))
def main():
    frames=[];seed=np.arange(3321000,3321256)
    for j,case in enumerate(('uniform','positive','negative')):
        z,noise=data(seed,j!=0)
        if j:
            z[:,0]=1-2e-5
            z[:,1]=.5 if j==1 else -.5
        for k,method in enumerate(('centered','threshold','prefix','biased')):
            df,bundle=late(z,noise,method)
            df['case']=case;df['id']=4*j+k;df['index']=np.arange(256) if j else seed
            frames.append(df)
            np.savez_compressed('results/arrival_%02d.npz'%(4*j+k),
                    **{k:np.asarray(x,dtype=r).astype('U36') for k,x in bundle.items()})
    tab=pd.concat(frames,ignore_index=True);tab.to_csv('results/arrival.csv',index=False)
    print(tab.groupby(['case','method']).scaled.agg(['mean','std','max']))
if __name__=='__main__':main()
