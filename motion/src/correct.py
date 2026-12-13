from trials import *
def run():
    rows=[]; traces={}
    with TemporaryDirectory() as d:
        D=library(d)
        for kind,rule in [('full','synchronous'),('full','direct'),('full','table'),('pair','pivot'),('replicas','pivot')]:
            for eps in c['eps']:
                H=T/np.ceil(T/(c['Hfactor']*eps**(1/3)))
                c['lambda']=.22/H
                for cuts in ([8,24] if eps in (1e-4,1e-6,1e-8) and kind!='replicas' else [8]):
                    row,tr=trial(D,kind,rule,eps,cuts,3)
                    key='better%03d'%len(rows);row['archive_key']=key
                    row['gain']=c['lambda']
                    rows.append(row);traces[key]=tr
                    print(kind,rule,eps,cuts, *[round(row[k],5) for k in ['vel','pos','vtask','qtask','scaled']],row['sample_feasible'],flush=True)
    pd.DataFrame(rows).to_csv('results/correct.csv',index=False)
    np.savez_compressed('results/correct.npz',**traces)
if __name__=='__main__':run()
