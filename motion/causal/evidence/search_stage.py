"""Public bibliographic metadata. Cache query results with author supplied titles."""

import sys, json
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parents[1] / "evidence"))
from search import get

qs = [
    "robust optimization endogenous decision dependent order of information discovery multistage adaptive switching uncertainty",
    "robust multi-stage optimization adjustable decision dependent information discovery order decisions observation sequence minimax",
    "adaptive robust optimization variable order decisions preference elicitation decision dependent information sequential probes",
    "adjustable robust optimization exact affine policies one dimensional systems scalar uncertainty interval control",
    "multi stage robust control unknown parameters interval reachability explicit solution backward viability scalar",
    "multiagent consensus minimax optimal contraction rate robust agreement range reduction bounds worst case common signals",
    "double exponential error decay feedback communication control decentralized team sequential double exponentially consensus",
    "optimal speed limit consensus approximate agreement contraction lower bounds number agents worst case",
    "multiagent Euler Lagrange adaptive synchronization event triggered under intermittent communication Ruimei Zhang minimum update delayed consensus torque uncertainty",
    "finite time synchronization multi robot identification safe exploration guaranteed parameter error consensus bounded uncertainty Euler Lagrange",
    "fundamental limitations decentralized adaptive control system identification unknown scalar gain minimax optimal switching",
    "robust optimization minimax number of switches identification safe interval unknown input gain linear system dual control exploration",
    "backward reachability interval game dynamic programming minimax adaptive control viable scalar adjustable robust optimization",
    "optimal information structure asymptotic team size minimax decentralized teams private independent uncertainties actions agents dynamic decision making",
    "Euler Lagrange consensus minimum control update intervals event triggered leaderless lagrangian systems intermittent communication distributed Zhang 2026",
    "simultaneous stabilization and identification networked nonlinear Euler Lagrange multi agent synchronization bounded error identification safe learning",
    "star graph versus complete graph worst case consensus bounds limited communication convergence time optimal coordination star network",
    "star network Euler Lagrange multi agent event triggered consensus control synchronized robot actuator dwell time leader following",
    "prescribed performance consensus Euler Lagrange networks output constraints",
    "multi-agent synchronization consensus finite number of bits quantized event triggered Euler Lagrange parameter estimation communication limits",
    "robust optimal worst case network control minimax consensus star pairwise edge constraints disagreement diameter team decentralized",
    "robust adaptive control unknown gain minimax scalar system identification set membership communication bit complexity control bounds",
]


def query(item):
    n, q = item
    target = root / "queries" / ("%02d.json" % n)
    if target.exists():
        return n, "cached"
    url = "https://api.crossref.org/works?" + urlencode(
        {"query.bibliographic": q, "rows": 20}
    )
    try:
        rows = json.loads(get(url))["message"]["items"]
        hits = [
            dict(
                doi=j["DOI"].lower(),
                title=(j.get("title") or [""])[0],
                year=j.get("published", {}).get("date-parts", [[None]])[0][0],
            )
            for j in rows
        ]
        target.write_text(
            json.dumps(
                dict(url=url, date="2026-12-14", query=q, records=hits),
                ensure_ascii=False,
                indent=1,
            )
            + "\n"
        )
        return n, len(hits), hits[0]["title"][:85]
    except Exception as e:
        return n, str(e)


if __name__ == "__main__":
    (root / "queries").mkdir(exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        for row in pool.map(query, enumerate(qs)):
            print(*row, flush=True)
