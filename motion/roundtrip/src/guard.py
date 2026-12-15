"""Frozen noise ablation and a second set of seeds disjoint from the pilot."""
from experiments import run, np,pd
def main():
    rows=[]
    for L,t,method,K in [(9,.65,'mix',200.),(3.35,.59,'relax',7.)]:
        for n in [1.e-12,1.e-11]:
            for scale in [.999,.995]:
                for s in [8473113,8473114,8473115,8473116,8473117]:
                    for guard in [0,1,2,3]:
                        df,tape=run(L,t,method,K,scale=scale,noise=n,gamma=.001,guard=guard,seed=s)
                        idx=len(rows)
                        np.savez_compressed('results/guard_%03d.npz'%idx,**tape)
                        rows.append(df.assign(nu=n,scale=scale,method=method,idx=idx,guard=guard,seed=s))
    out=pd.concat(rows,ignore_index=True)
    out.to_csv('results/guard_runs.csv',index=False)
    stats=out.groupby(['method','nu','scale','guard','corner']).agg(
        passed=('ok','sum'),total=('ok','size'),max_ratio=('peak','max'),max_risk=('risk','max')).reset_index()
    stats.to_csv('results/guard.csv',index=False)
    for what in ['passed','max_ratio']:
        print(stats.pivot(index=['method','nu','scale','corner'],columns='guard',values=what).to_string())
if __name__=='__main__':main()
