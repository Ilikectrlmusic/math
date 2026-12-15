"""Paired exact-breakpoint runs; append-only separation of base and secondary objectives."""
from pathlib import Path
import argparse,json,time
from fractions import Fraction as F
from src.plant import Tree,inputs,simulate
from src.policy import Library
from .helpers import records,trace_row,input_row


def run(a):
    conf=json.loads(a.config.read_text())
    lib=Library(a.data)
    count=0
    t0=time.monotonic()
    names=conf['methods']+conf['extensions']
    violations=[]
    with records(a.data/'study_inputs.csv.gz') as param_save, \
            records(a.data/'study_runs.csv.gz') as save, \
            records(a.data/'study_nodes.csv.gz') as detail:
        for i,(L,d,kind) in enumerate(conf['cases']):
            tree=Tree.make(d,kind)
            policies=[lib.policy(L,d,name) for name in names]
            for m,mode in enumerate(conf['modes']):
                wins=0
                max_diff=0.
                changed=0
                for k in range(conf['repeats']):
                    seed=conf['seed0']+(i*len(conf['modes'])+m)*conf['repeats']+k
                    key=dict(case=i,L=L,d=d,topology=kind,mode=mode,seed=seed)
                    par=inputs(1./L,len(tree.depth),mode,seed)
                    for j,point in enumerate(par):
                        param_save(input_row(key,tree,j,point))
                    by_name={}
                    for pol in policies:
                        meta=dict(**key,method=pol.name)
                        summary,traces=simulate(pol,tree,par)
                        by_name[pol.name]=(summary,traces)
                        save(dict(**meta,**summary))
                        for j,tr in enumerate(traces):
                            detail(trace_row(meta,j,tr))
                        count+=1
                        if pol.name in ['free_bit','common_bit','free_energy','free_center','free_constrained','silent','silent_energy','silent_center','silent_constrained']:
                            if summary['peak']>pol.S+2.e-10 or summary['unexcited'] or summary['clipped'] or summary['late']:
                                violations.append((meta,summary))
                        if pol.rule=='energy':
                            old=by_name['silent' if pol.mode=='silent' else 'free_bit'][1]
                            for j,(tr,raw) in enumerate(zip(traces,old)):
                                max_diff=max(max_diff,tr.energy-raw.energy)
                                if raw.sent!=tr.sent or tr.energy>raw.energy+1.e-8*max(raw.energy,1.):
                                    violations.append((meta,j,raw.sent,tr.sent,raw.energy,tr.energy))
                            changed+=summary['changed']
                    wins+=by_name['free_bit'][0]['peak']<by_name['silent'][0]['peak']-1e-10
                print(f"{L:2d} d{d} {kind:6s} {mode:7s} wins={wins} secondary changed={changed} max_node_increase={max_diff:.3g} exceptions={len(violations)}",flush=True)
    (a.data/'study_exceptions.json').write_text(json.dumps(violations,indent=2)+'\n')
    print(f"total {count}, runtime {time.monotonic()-t0:.2f} s, exceptions {len(violations)}")
    assert not violations,violations[:2]


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--config',type=Path,default=Path('configs/study.json'))
    p.add_argument('--data',type=Path,default=Path('data'))
    run(p.parse_args())

