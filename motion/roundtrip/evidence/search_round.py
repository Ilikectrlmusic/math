"""Crossref title and bibliographic discovery for the long feedback stage."""
from pathlib import Path
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'evidence'))
from search import get
qs=[
'event triggered coordination Euler Lagrange systems time delay synchronization control communication delay Ruimei Zhang',
'maximum allowable delay networked sampled data consensus minimum inter event time bound asymmetric',
'worst case decentralized control partial history sharing nonstochastic minimax information states delay',
'nonstochastic control delayed sharing asymmetric delays worst case information structure',
'minimum inter event times feedback delays dwell time robust event triggered control uncertain actuators',
'minimax adaptive control unknown input gain resource constraints worst case identification saturation',
'robust adaptive control peak input constraint safety system identification set membership input design',
'worst case sampled data control maximum sampling period actuator saturation nonlinear state constraints',
'dual control timing communication delayed information exchange dynamic teams signaling uncertain systems',
'control system delay round trip delay asymmetry stability sampled input actuator limit',
'robust active model discrimination optimal input design bounded uncertainty switched control',
'distributed control multi agent time delays consensus uncertain Euler Lagrange adaptive torque saturation minimum time',
'optimal input design for guaranteed fault diagnosis using set membership constraints bounded uncertainty',
'optimal experiment design adaptive decision rules multistage robustness bounded errors control',
'decentralized minimax teams dynamic programming nonstochastic information state partially nested uncertain disturbances',
'Euler Lagrange systems secure consensus adaptive event triggered intermittent denial of service Ruimei Zhang 2026']
dest=Path(__file__).resolve().parent/'queries'
dest.mkdir(exist_ok=True)
def fetch(nq):
    n,q=nq
    out=dest/('%02d.json'%n)
    if out.exists():return (n,'cached')
    url='https://api.crossref.org/works?'+urlencode({'query.bibliographic':q,'rows':20})
    try:
        items=json.loads(get(url))['message']['items']
        rows=[dict(doi=j['DOI'].lower(),title=(j.get('title') or [''])[0],
                  year=j.get('published',{}).get('date-parts',[[None]])[0][0]) for j in items]
        out.write_text(json.dumps(dict(url=url,date='2026-12-14',query=q,records=rows),ensure_ascii=False,indent=1)+'\n')
        return n,len(rows),rows[0]['title'][:73]
    except Exception as exc:return n,str(exc)
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:
        for line in pool.map(fetch,enumerate(qs)):print(line,flush=True)

if __name__=='__main__':
    extra=[
        'round complexity approximate agreement consensus lower bounds message delay diameter information propagation',
        'asynchronous approximate agreement contraction diameter consensus lower bounds rounds dynamic networks',
        'nonstochastic team decision minimax delayed information sharing finite memory worst case Dave',
        'information propagation limitations decentralized control communication delay locality lower bounds consensus',
        'communication speed limits distributed control networks time varying information propagation delay feedback control',
        'resilient consensus lower bounds propagation adversarial communication delays Euler Lagrange 2025 event triggered',
        'universal speed limits collective synchronization delay networks time optimal convergence minimum sampling control',
        'fundamental limits information structure delayed sharing control teams worst case networked control minimax actuator performance']
    with ThreadPoolExecutor(3) as pool:
        for line in pool.map(fetch,enumerate(extra,len(qs))):print(line,flush=True)

if __name__=='__main__':
    path_queries=[
        'minimax team decision games all other observations guessing hats continuous bounded errors optimal worst case strategy',
        'team decision problem estimating others private observations minimax nonclassical information structure worst case cost',
        'multiagent consensus speed limits communication delay feedback uncertain control diameter contractivity lower bounds',
        'difference constraints graph minimum cycle ratio feasible potentials minimum cost time ratio combinatorial optimization',
        'bounded errors Chebyshev approximation minimax additive functions rectangle path duality closed paths Diliberto Straus',
        'optimal recovery continuous functions partial information product spaces approximation sums of functions fewer variables projection cycles']
    with ThreadPoolExecutor(3) as pool:
        for line in pool.map(fetch,enumerate(path_queries,24)):print(line,flush=True)
