"""Read-only release check. Invoke from motion/roundtrip after all runs."""
from pathlib import Path
from zipfile import ZipFile
import re
import numpy as np
import pandas as pd

def main():
    for path in Path('.').rglob('*.md'):
        if path.parts[0].startswith('.'):continue
        s=path.read_text()
        for dest in re.findall(r'\]\(([^)]+)\)',s):
            if dest.startswith(('http:','https:')):continue
            assert (path.parent/dest.split('#')[0]).exists(),(path,dest)
        for line in s.splitlines():assert line.count('$')%2==0,(path,line[:60])
        assert s.count(r'\[')==s.count(r'\]'),path
    paths=[p for top in ['results','logs'] for p in Path(top).rglob('*.npz')]
    for p in paths:
        with ZipFile(p) as data:assert data.testzip() is None,p
    print('local links and math delimiters ok, checked archives',len(paths))
    for name,pre,key,width,count in [('runs','trace_','id',2,91),('noise_runs','noise_','idx',2,56),
                                     ('guard_runs','guard_','idx',3,160)]:
        d=pd.read_csv('results/'+name+'.csv')
        assert len(d)==count*192 and d[key].nunique()==count
        for j,g in d.groupby(key):
            assert len(g)==192
            with np.load('results/'+pre+str(j).zfill(width)+'.npz') as tr:
                assert np.max(abs(tr['peaks'][-1].max(1)-g.peak))<1.e-11
                assert np.max(abs(np.sum(abs(tr['force']),axis=-1).max((0,2))-g.torque))<1.e-10
                assert np.array_equal(tr['state'][...,2:]+tr['noise'],tr['obs'])
        print(name,len(d),'matched to trajectories')
if __name__=='__main__':main()
