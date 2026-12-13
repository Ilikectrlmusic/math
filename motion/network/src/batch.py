from channels import Channel,graph,route,verify_by_cut
from plant import N,cfg
from policies import run,pd,np
import time

def schedule():
    for L in [4,3,2,5]:
        for root in [-1,*range(N)]:
            yield dict(group='main',root=root,levels=L)
        yield dict(group='pool',root=-1,levels=L,mode='pooled')
    for mode in ['nominal','no_feedback','no_reset']:
        yield dict(group='ablation',root=0,mode=mode)
    for style in ['fixed','alternating','corners']:
        for root in [-1,0,4]:
            yield dict(group='sensing',root=root,style=style)
    for nu in [1e-9,2e-8,4e-8]:
        for root in [-1,0,4]:
            yield dict(group='amplitude',root=root,nu=nu)
    for root in [-1,0,4]:
        yield dict(group='fine',root=root,sub=32)
    for root in [0,4]:
        for loss in ['staggered','clear','single']:
            yield dict(group='channel',root=root,loss=loss)
        for kind in ['bus','pair','hybrid']:
            yield dict(group='route',root=root,kind=kind)
    for eps in [1e-4,1.e-5,1.e-7,1.e-8]:
        for root in [-1,0]:
            yield dict(group='scale',root=root,eps=eps,nu=eps*.01)
    for lev in [6,8]:
        for root in [0,-1]:
            yield dict(group='scale',root=root,eps=1e-8,nu=1e-10,levels=lev)

def main():
    out=[]
    for idx,task in enumerate(schedule()):
        g=task.pop('group');loss=task.pop('loss','periodic');kind=task.pop('kind','ring')
        root=task['root']
        n=cfg['n'] if g in ['main','pool','ablation','channel','sensing','amplitude'] else 48
        p={k:cfg[k] for k in ['eps','nu','kappa','levels','window']}
        p.update(task)
        link=Channel(graph(kind,k=2),root,loss,copies=(loss!='single')) if root>=0 else None
        seeds=range(cfg['seed_start'],cfg['seed_start']+n)
        then=time.perf_counter()
        d,z=run(seeds,delivery=link,**p)
        elapsed=time.perf_counter()-then
        d['id']=idx;d['group']=g;d['topology']=kind if link else 'none'
        d['channel']=loss if link else 'none'
        d['attempts']=len(link.attempts) if link else 0
        d['gaps']=np.sum(link.gaps) if link else 0
        d['joint']=d.feasible&(d.scaled<=cfg['threshold'])
        d['elapsed_batch']=elapsed
        if link:
            z.update(attempts=link.attempts,gaps=link.gaps,delivered=np.array(link.output),path=link.path)
        # Always store histories including failed runs. The input allows independent replay.
        np.savez_compressed('results/raw_%02d.npz'%idx,**z)
        out.append(d)
        print(idx,g,root+1,d.levels[0],d.channel[0],d.writes[0],d.attempts[0],d.gaps[0],
              d.feasible.sum(),d.joint.sum(),len(d),*(round(float(x),5) for x in
              [d.v.max(),d.vabs.max(),d.scaled.median(),d.scaled.max()]),flush=True)
    df=pd.concat(out,ignore_index=True)
    df.to_csv('results/batch.csv',index=False)
    print('total',len(df),flush=True)
if __name__=='__main__':main()
