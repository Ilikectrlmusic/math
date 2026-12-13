"""Search bibliographic metadata with reproducible query strings."""
import sys
from pathlib import Path
import json
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"evidence"))
from search import get
ROOT=Path(__file__).parent/'queries'
qs=[
    'communication complexity distributed control consensus message lower bounds',
    'event triggered control independent sensor actuator communication Euler Lagrange systems',
    'distributed system identification communication complexity lower bound',
    'communication complexity distributed control information structure',
    'message complexity broadcast silence distributed computing synchronous',
    'communication tradeoff control effort distributed consensus resource allocation',
    'silent communication message passing lower bounds silence information',
    'actuation communication co-design event-triggered distributed control',
    'optimal actuator scheduling trade-off communication sensing control',
    'quantized control event-triggered systems timing information',
    'event-triggered communication coordination lower bound communication consensus',
    'minimum energy broadcast directed hypergraph arborescence broadcast cost',
    'information flow communication complexity distributed function computation',
    'decentralized adaptive control lower bounds communication nonlinear systems',
    'event triggered control communication control updates asynchronous separate triggering',
    'distributed adaptive tracking multiple Euler Lagrange systems sampled event triggered leader follower',
    'consensus communication complexity lower bounds distributed estimation networks',
    'communication efficient distributed system identification linear dynamical systems',
    'distributed online estimation intermittently communicating heterogeneous agents',
    'message complexity lower bound consensus information propagation networks',
    'communication-enabled distributed combined control actuation cost tradeoff',
    'minimum energy broadcast wireless ad hoc networks',
    'zero-error information theory silence event triggered control',
    'joint communication and control resource allocation distributed adaptive control',
    'minimum number of control updates event triggered actuator synchronization communication',
    'optimal sampling and actuation with separate costs',
    'actuation updates communication triggers separate multi-agent control',
    'switching cost adaptive control system identification sample complexity',
    'unreliable communication packet dropouts event triggered control robot manipulators',
    'lower bound communication complexity consensus distributed control silent rounds']
def item(i):
    q=qs[i]
    payload={'query.title' if i in [3,5,10,16,17,20,21,22,25,27] else 'query.bibliographic':q,'rows':20}
    u='https://api.crossref.org/works?'+urlencode(payload)
    try:
        r=json.loads(get(u))['message']['items']
        rows=[dict(title=d.get('title',[''])[0],doi=d['DOI'].lower(),year=d.get('published',{}).get('date-parts',[[None]])[0][0]) for d in r]
        (ROOT/('q%02i.json'%i)).write_text(json.dumps(dict(query=q,url=u,date='2026-12-13',records=rows),ensure_ascii=False,indent=1))
        return i,rows[0]['title'][:82]
    except Exception as exc:return i,str(exc)
if __name__=='__main__':
    with ThreadPoolExecutor(3) as p:
        for r in p.map(item,range(len(qs))):print(r,flush=True)
