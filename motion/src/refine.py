from trials import *
from tempfile import TemporaryDirectory

def check():
    out=[]
    with TemporaryDirectory() as tmp:
        D=library(tmp)
        for eps in [1e-4,1e-6,1e-7,1e-8]:
            H=T/np.ceil(T/(c['Hfactor']*eps**(1/3)))
            for mult in [.035,.1,.22,.35]:
                c['lambda']=mult/H
                for key,rule in [('full','table'),('pair','pivot')]:
                    row,tr=trial(D,key,rule,eps,4)
                    row['mult']=mult
                    out.append(row)
                    print(key,eps,mult,*[round(row[k],4) for k in ['vel','pos','scaled']],flush=True)
    pd.DataFrame(out).to_csv('results/refine.csv',index=False)
if __name__=='__main__':check()
