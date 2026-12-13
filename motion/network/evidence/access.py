from pathlib import Path
import sys,importlib
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'evidence'))
reader=importlib.import_module('open')
reader.D=Path('/tmp/motion-links')
reader.D.mkdir(exist_ok=True)
doi={
 'actions':'10.1109/tac.2012.2192357','systems':'10.1137/060664720',
 'broadcast':'10.1109/infcom.2001.916310','tree':'10.1145/513814.513815',
 'timing':'10.1109/tac.2019.2919107','async':'10.1109/cdc.2011.6160582',
 'qasync':'10.1016/j.automatica.2018.04.045','scaled':'10.1007/s11432-020-3046-8',
 'sample':'10.23919/wiopt71098.2026.11568226',
 'direct':'10.3390/math12070942','delay':'10.1016/j.ifacol.2020.12.936',
 'message':'10.1145/31846.32978','lower':'10.1007/978-3-319-09620-9_2',
 'zhang':'10.1109/tcyb.2026.3721396',
 'discrete':'10.1007/978-981-99-8170-0_4',
 'event':'10.1109/smc.2018.00454',
 'drop':'10.1109/tac.2022.3202088'}
def run(d):
    with reader.ThreadPoolExecutor(3) as p:
        for o in p.map(reader.query,d.items()):print(str(o)[:190],flush=True)
if __name__=='__main__':run(doi)
