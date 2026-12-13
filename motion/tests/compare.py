"""Compare the offline 'new' run from a second folder. Only timing fields are ignored."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

other=Path(sys.argv[1])
for name in ['holdout','budget','stress','costs','replay']:
    p=Path('results')/(name+'.npz')
    with np.load(p) as x,np.load(other/p) as y:
        assert set(x.files)==set(y.files)
        for k in x.files:
            assert np.array_equal(x[k],y[k],equal_nan=True),(p,k)
        print(p,len(x.files),'array matches')
for name in ['holdout','budget','stress','window','scaling','grid_difference','pairs','summary','centre']:
    p=Path('results')/(name+'.csv')
    x=pd.read_csv(p,float_precision='round_trip').drop(columns='elapsed_main',errors='ignore')
    y=pd.read_csv(other/p,float_precision='round_trip').drop(columns='elapsed_main',errors='ignore')
    pd.testing.assert_frame_equal(x,y,check_exact=True)
    print(p,len(x),'rows matched excluding elapsed_main')
for name in ['costs','first_hold','checks']:
    p=Path('results')/(name+'.json')
    assert p.read_bytes()==(other/p).read_bytes(),p
    print(p,'byte match')
