"""Outbound secant length drives a noise-delay tradeoff. Fixed decision and dwell.
The h reduction is measured from the ideal, noise-free limit for each controller.
"""
from experiments import run,np,pd
def main():
    rows=[]
    for L,t,method,K in [(9,.65,'mix',200.),(3.35,.59,'relax',7.)]:
        for n in [1.e-16,1.e-14,1.e-12,1.e-11]:
            for g in [1e-6,1.e-5,1.e-4,3.e-4,1.e-3,3.e-3,1.e-2]:
                df,tape=run(L,t,method,K,scale=.999,noise=n,gamma=g)
                idx=len(rows)
                np.savez_compressed('results/noise_%02d.npz'%idx,**tape)
                rows.append(df.assign(nu=n,gamma=g,method=method,idx=idx))
    out=pd.concat(rows,ignore_index=True)
    out.to_csv('results/noise_runs.csv',index=False)
    stats=out.groupby(['idx','method','nu','gamma']).agg(passed=('ok','sum'),max_ratio=('peak','max'),
                                                max_effort=('effort','max')).reset_index()
    stats.to_csv('results/noise.csv',index=False)
    for what in ['passed','max_ratio']:
        print(stats.pivot(index=['method','nu'],columns='gamma',values=what).to_string())
if __name__=='__main__':main()
