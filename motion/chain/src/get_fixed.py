from test_valley import *
from pathlib import Path
import json
def run(R,w,A):
    n=2**(R+1)-1
    d=[A**abs(i-n//2) for i in range(n)]
    assert 1<A<1+w*w
    orders={}
    for word in hard(n):
        t=Fixed(model(w,word,d))
        o=t.win(R)
        assert o,(word,d)
        orders[word]=o
        t.boxes.cache_clear()
    # Integer A, exact verification done independently.
    v=dict(R=R,w=str(w),d=d,orders=orders)
    Path('results/critical.json').write_text(json.dumps(v,indent=1)+'\n')
    print('orders',len(orders),'R',R,'w',w,'A',A)
if __name__=='__main__':run(3,2.1,5)
