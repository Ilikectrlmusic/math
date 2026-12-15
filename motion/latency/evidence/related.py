"""Query public DOI records, abstracts and OA PDFs only. Manuscripts outside tree."""
from pathlib import Path
import sys,json,importlib
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'evidence'))
reader=importlib.import_module('open')
reader.D=Path('/tmp/latency-links')
reader.D.mkdir(exist_ok=True)
D=Path(__file__).resolve().parent
codes='00.0 00.1 03.0 07.0 08.1 09.0 09.5 10.2 11.1 12.0 12.1 14.0 15.6 16.1 17.0 20.2 22.4 24.1 24.2 27.0'.split()
codes+='28.0 28.1 28.3 28.4 33.0 34.1 36.3 36.8 36.11 37.3 38.0 42.0 42.1'.split()
codes+='43.10 45.0 50.5 51.0 51.2 52.0 53.0 54.0 55.0'.split()
codes+='57.0 58.0 58.5 59.0 59.1 59.7 62.0 62.5 63.0 63.5 64.3 66.8 68.5'.split()
codes+=['58.0a']
def record(k):
    if k=='58.0a':
        return dict(doi=record('58.0')['doi'].split('/mm1')[0])
    i,j=k.split('.')
    return json.loads((D/'queries'/('q'+i+'.json')).read_text())['records'][int(j)]
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:
        for ans in pool.map(reader.query,[(k,record(k)['doi']) for k in codes if not (reader.D/(k+'.json')).exists()]):
            print(str(ans)[:180],flush=True)
