"""Step refinement, history consistency, empirical differences and out-of-domain cases."""
import csv
from pathlib import Path
import numpy as np
from .lift import design


def main():
    _,table,_,_,_,_,gamma,S = design()
    data = np.load('results/arms.npz',allow_pickle=False)
    rows = list(csv.DictReader(Path('results/arms.csv').open()))
    assert len(rows)==72
    assert data['k'].shape==(128,5,1) and data['xi'].shape==(128,5,2)
    assert data['k'].min()>=.1 and data['k'].max()<=1 and abs(data['xi']).max()<=1
    print('plane,h,peak_diff_8_16,peak_diff_16_32,max_terminal,max_k_error,above_affine_S,ring_lower,ring_higher,paired_mean_delta,rank_changes')
    for row in rows:
        if row['steps']!='32' or row['method']!='ring':
            continue
        g,h=row['plane'],row['h']

        def value(k,method='ring',n=32):
            return data[f'{g}_{h}_{method}_{n}_{k}']

        for method in ['ring','silent']:
            for resolution in (8,16,32):
                assert value('input',method,resolution).max()<=2000
                assert value('ideal',method,resolution).max()<=float(S-(gamma if method=='ring' else 0))+1e-12
                assert value('end_difference',method,resolution).max()<1e-10
                assert value('shooting',method,resolution).max()<1e-12
                assert value('terminal',method,resolution).max()<1e-8
        for ranks,bits in zip(value('rank'),value('bit')):
            state=0
            for i,layer in enumerate(table):
                assert ranks[i]==layer[state]['rank']
                if i<4:
                    state=layer[state]['send'][bits[i]]
        small,med,peak=[value('peak',n=n) for n in (8,16,32)]
        diff = peak-value('peak','silent')
        if float(h) < .001:
            assert peak.max()<float(S)-1e-8
        print(g,h,abs(small-med).max(),abs(med-peak).max(),value('terminal').max(),
              value('ident').max(),sum(peak>float(S)),sum(diff < -1e-12),
              sum(diff>1e-12),diff.mean(),np.sum(value('rank',n=8)!=value('rank')),sep=',')


if __name__=='__main__':
    main()
