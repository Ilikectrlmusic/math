from access import run
import json
from pathlib import Path
ids={'ortho':(44,1),'multi':(46,0),'setexp':(48,0),'calibrate':(50,1),'workspace':(50,3),
     'noise':(51,0),'asym':(51,1),'least':(51,2),'fir':(51,3),'smi':(53,0),'hammer':(53,3)}
picked={name:json.loads((Path(__file__).parent/'queries'/f'q{k}.json').read_text())['records'][j]['doi'] for name,(k,j) in ids.items()}
if __name__=='__main__':run(picked)
