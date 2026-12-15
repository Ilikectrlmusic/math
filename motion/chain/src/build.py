"""Freeze a finite certificate. Changing the planner cannot change what the checker accepts."""
from fit import trial,varied
from tune import *
from pathlib import Path
from collections import Counter
import csv
from time import perf_counter

def build():
    p=json.load(open("results/front.json"))['improvements'][-1]
    w=p['w'];d=p['d'];eta=.099;scale=2e-13
    start=perf_counter()
    orders,bad=trial(w,d,scale,eta,labels(15),full=True)
    print(w,d,scale,eta,round(perf_counter()-start,3),len(orders),len(bad),bad[:10],flush=True)
    assert len(orders)==16512 and not bad
    print(Counter((k,e) for e,k,o in orders.values()))
    with open("results/schedules.csv","w",newline="") as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow(['label','order','box'])
        boxes={}
        for s,(e,kind,o) in sorted(orders.items()):
            name=f"{kind}_{e}"
            boxes[name]=varied(d,e,kind)
            out.writerow([s,o,name])
    data=dict(w=str(w),d=[str(x) for x in d],scale='1/5000000000000',extra='49/500',boxes=boxes)
    Path("results/design.json").write_text(json.dumps(data,indent=1)+'\n')
if __name__=='__main__':build()
