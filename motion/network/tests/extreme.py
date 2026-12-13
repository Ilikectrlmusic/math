"""All 64 sign patterns at three observed corners on a nearly worst interior root.
Uses the exact same policy for all nine readout methods. These are deterministic checks.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from plant import TH,Run,np
from certified import run,inputs,cases,pd
from estimators import fit_record
from fractions import Fraction as F
from policies import steps
from itertools import product

class Extremes(Run):
    def __init__(self,seeds,n,eps,nu,style,sub):
        super().__init__(seeds,n,eps,nu,style,sub)
        levels=n//3-1
        self.P[:]=TH
        self.P[:,1]*=1+np.array([.049,.049,-.049,0.,0.])
        self.errors.fill(0.)
        # Six scalar velocity errors on arm 2. Extension by linear interpolation is admissible.
        signs=np.array(list(product([-1,1],repeat=6))).reshape(64,3,2)
        for k in range(3):
            self.errors[:,3+levels*(k+1),1,2:]=signs[:,k]*nu
        self.obs.fill(0.)
def main():
    data=[]
    for k in range(4):
        eps=10.**(-6-3*k)
        rho=eps**(2/3)
        nu=eps/(100*(1+k))
        if not k:case=cases[3]
        else:
            h0=.195*eps
            n=int(np.ceil(np.log((.12*rho-h0)/h0)/np.log(.04*eps/nu)))
            hs=steps(eps,nu,kappa=.195,window=.36,levels=n)
            case=('sign',F(str(nu))*10**9,0,[F(str(t))*10**6 for t in hs])
        df,z=run(case,range(64),1,style='clean',make_sim=Extremes,eps=eps)
        assert df[['v','p','vabs','pabs']].to_numpy().max()<1
        np.savez_compressed('results/signs_%02d.npz'%k,**z)
        out=fit_record(z)
        r=pd.DataFrame({name:abs(v-z['plants']).max(axis=(1,2))*rho/nu for name,v in out.items()})
        print('eps',eps,'nu',nu,'levels',df.levels[0],'peak v',df.v.max(),
              'worst', {j:round(t,6) for j,t in r.max().items()})
        r['pattern']=np.arange(64);r['eps']=eps;r['nu']=nu;r['levels']=df.levels[0]
        r['v']=df.v;r['vabs']=df.vabs
        data.append(r)
    pd.concat(data).to_csv('results/signs.csv',index=False)
if __name__=='__main__':main()
