"""Development seeds. Preserve both failed assignments and common-duration variants."""
from policies import run,pd,np
import plant
def main():
    plant.G=9.81 # exact legacy comparison to the previous stage
    df=[];raw={}
    for window in [None,.36]:
        for nu in [1e-9,1e-8,2e-8]:
            for i in range(-1,5):
                a,z=run(range(821000,821024),1e-6,nu,i,window=window)
                a['window']='legacy' if window is None else 'fixed'
                a['id']=len(df)
                df.append(a)
                for k,f in z.items():raw[str(a.id[0])+'_'+k]=f
                print(window,nu,i+1,a.levels[0],a.writes[0],a.frames[0],a.feasible.sum(),*(round(x,6) for x in (a.v.max(),a.vabs.max(),a.scaled.max(),a.relerr.median(),a.torque.max())))
    pd.concat(df).to_csv('results/development.csv',index=False)
    np.savez_compressed('results/development.npz',**raw)
    df=[]
    for nu in [1.e-9,1.e-8,2.e-8]:
        for levels in [1,2,3,4,5,6,8]:
            for i in (-1,0,4):
                a,z=run(range(821000,821024),1e-6,nu,i,window=.36,levels=levels)
                df.append(a)
    d=pd.concat(df)
    d.to_csv('results/sweep.csv',index=False)
    print(d.groupby(['noise','levels','root']).agg(passed=('feasible','sum'),v=('v','max'),vabs=('vabs','max'),error=('scaled','max')).to_string())
if __name__=='__main__':main()
