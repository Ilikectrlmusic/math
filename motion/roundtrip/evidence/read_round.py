"""Public metadata / open author copies only, outside the research repository."""
from pathlib import Path
import json,sys,importlib
from concurrent.futures import ThreadPoolExecutor
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parents[1]/'evidence'))
reader=importlib.import_module('open')
reader.D=Path('/tmp/roundtrip-reading')
reader.D.mkdir(exist_ok=True)
codes='00.0 00.1 02.0 03.1 03.3 04.3 06.1 07.3 10.0 10.2 11.1 12.0 12.3 13.0 15.0 15.3 17.3 17.5 18.0 19.4 20.2 21.2 21.5 23.6 25.0 25.3 26.2 27.0 28.2 29.0 29.1'.split()
def source(k):
    n,i=k.split('.')
    return json.loads((base/'queries'/(n+'.json')).read_text())['records'][int(i)]
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:
        for ans in pool.map(reader.query,[(k,source(k)['doi']) for k in codes if not (reader.D/(k+'.json')).exists()]):
            print(str(ans)[:180],flush=True)
