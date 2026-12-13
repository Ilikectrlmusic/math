"""Public bibliographic lookup. No simulator imports, no credentials."""
from pathlib import Path
import sys,json
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'evidence'))
from search import get
questions=[
'event triggered consensus Euler Lagrange communication time delay intermittent information exchange',
'Ruimei Zhang Euler Lagrange event triggered delay sampled data DoS consensus multiple attacks',
'event based control network delay communication cost lower bound information timing',
'event triggered control latency fundamental limitations delay rate stability data rate',
'communication complexity delay tradeoff multiagent control distributed coordination lower bounds',
'decentralized adaptive consensus manipulators time varying delays communication system identification',
'event triggered distributed control communication cost lower bounds time delays data rate nonlinear systems',
'joint communication delay actuator scheduling asynchronous wireless control lower bounds actuation',
'joint identification control minimum actuator switches system identification bounded noise cost',
'worst case optimal experiment design bounded errors system identification optimal recovery input constraints linear models',
'exact optimal experiment design bounded error linear regression extreme points minimax optimal inputs',
'optimal input design l infinity minimax parameter identification bounded error measurements vertices',
'optimal design experiments set membership estimation bounded errors information radius input design',
'worst case parameter identification optimal input bounded additive noise Chebyshev estimation',
'optimal experiment design bounded noise identification dynamic models set membership Chebyshev radius',
'optimal input signal worst case identification unit hypercube bounded errors FIR systems',
'optimal excitation trajectory robotic manipulator bounded uncertainty deterministic parameter identification worst case',
'robot dynamics identification inertial parameters time integral regression velocity integral torque acceleration free',
'safe exploration system identification deterministic bounded noise robot tracking parameter estimation robust excitation',
'cooperative robot manipulators excitation trajectories distributed parameter identification consensus delayed communication',
'finite sample parameter identification bounded noise persistent excitation robotic arms condition number trajectory',
'short time optimal experiment design nonlinear system identification small noise minimax rates',
'optimal recovery linear functionals uniform norm measurement errors feasible set bounded errors',
'delay-dependent communication complexity distributed computing information transfer message delays minimum broadcast cost',
'set membership identification optimal input worst case error linear dynamic systems bounded uncertainty 2025 2026',
'optimal design deterministic bounded noise identification radius information hypercube vertices linear parametric models',
'delay compensation event triggered state predictor multi agent Euler Lagrange delayed communication consensus',
'minimum transmission interval delay networked control system event triggered time varying delays',
'zero error capacity worst case estimation bounded control systems channels with memory state',
'zero error capacity networked control estimation bounded noise channels confusability graph',
'zero error feedback capacity stabilization bounded disturbances data rate worst case control',
'zero error channel capacity continuous parameter estimation worst case remote estimation quantization',
'optimal experiment design input amplitude bounded error identification worst case actuator constraints',
'distributed control communication complexity common information quantized actions decentralized optimal control',
'common information decentralized control asymmetric delayed information sharing team decision',
'distributed parameter identification actuator constraints communication limited control optimal excitation experiment design',
'worst case system identification unknown bounded noise optimal input design time domain ramp trajectory',
'worst case minimax identification bounded noise robot manipulator dynamic parameters constrained experiment design',
'nonstochastic information theory control worst case estimation zero error capacity channels erasures',
'bounded burst erasures zero error capacity sliding window channels state estimation',
'system identification bit rate limited communication worst case parameter estimation control design',
'optimal input bounded control estimation linear regression unknown nuisance parameter design minimax',
'Ruimei Zhang secure consensus multiple Euler Lagrange DoS attacks',
'one bit delayed information control optimal quantizer dual effect decentralized minimax control optimal experiment design',
'causal coding communication constrained control zero error quantization control weighted cost trajectory planning',
'deterministic information structure common information nonstochastic estimation zero error control worst case overlapping partition',
'delay constrained worst-case system identification experiment design input restrictions actuator amplitude set membership',
'delayed quantized information optimal inputs system identification multiple agents zero-error decentralized experiment design',
'one bit quantizer asymmetric prior symmetry breaking optimal quantization estimation controlled experiments',
'causal tree codes zero-error capacity anytime control delayed communication decentralized systems',
'nonstochastic common information multiple agents distributed state estimation worst case zero error',
'robust optimal control affine uncertainty multistage finite adaptability K adaptability observation decisions',
'A nonstochastic information theory for communication and state estimation Nair',
'K adaptability in two-stage robust binary programming Hanasusanto',
'zero error information theory channel Shannon capacity noisy graphs 1956',
'decentralized stochastic control partial history sharing common information Nayyar',
'worst case optimal experiment design for constrained linear systems Fagiano identification',
'maximal admissible sampling period uncertain gain robust sampled data state constraints',
'minimum inter event time optimal event triggered consensus uncertain Euler Lagrange multi agent systems',
'maximizing minimum inter execution time uncertain control safety periodic event triggered stabilization',
'safe learning minimax adaptive control unknown input gain bounded disturbances worst case identification',
'robust adaptive control scalar systems unknown input gain worst case minimax dual control',
'worst case dual control active learning safety bounded uncertainty sampled switched systems',
'worst case dynamic teams decentralized control sequential information nested minimax decentralized control',
'two stage robust optimization decision dependent uncertainty nonanticipative observation decisions adaptive constraints',
'set membership control invariant sets adaptive MPC bounded unknown gain safe input design',
'safe system identification optimal input worst case bounded disturbances adaptive safety constraints',
'minimax control uncertain system unknown control direction two step gain adaptive worst case',
'maximum allowable transmission interval sampled data safety consensus synchronous asynchronous actuator delay'
]
def one(item):
    n,q=item
    mode='query.bibliographic' if n%3 else 'query.title'
    u='https://api.crossref.org/works?'+urlencode({mode:q,'rows':20})
    try:
        items=json.loads(get(u))['message']['items']
        data=[dict(doi=x['DOI'].lower(),title=x.get('title',[''])[0],
             year=x.get('published',{}).get('date-parts',[[None]])[0][0]) for x in items]
        (Path(__file__).parent/'queries'/f'q{n:02d}.json').write_text(json.dumps(dict(url=u,q=q,records=data,date='2026-12-13'),indent=1,ensure_ascii=False))
        return n,data[0]['title'][:65]
    except Exception as e:return n,str(e)
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:
        for item in pool.map(one,[(n,q) for n,q in enumerate(questions) if not (Path(__file__).parent/"queries"/f"q{n:02d}.json").exists()]):print(item,flush=True)
