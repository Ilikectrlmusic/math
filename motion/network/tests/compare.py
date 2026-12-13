"""Reproducibility check against another rerun directory. Runtime is not data."""
from pathlib import Path
import pandas as pd
import sys,hashlib
other=Path(sys.argv[1])
def hashes(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    checked=0
    for q in sorted(list(Path('results').glob('*'))+list(Path('figures').glob('*'))):
        if q.name in ['batch.csv','summary.csv']:
            a=pd.read_csv(q).drop(columns='elapsed_batch')
            b=pd.read_csv(other/q).drop(columns='elapsed_batch')
            pd.testing.assert_frame_equal(a,b,check_exact=True)
            print(q,'exact equality except elapsed_batch')
        else:
            assert hashes(q)==hashes(other/q),q
            checked+=1
    print('SHA-256 matches',checked)
if __name__=='__main__':main()
