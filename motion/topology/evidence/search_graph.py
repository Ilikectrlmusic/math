"""Public bibliographic metadata. Cache query results with author supplied titles."""

import sys, json
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parents[1] / "evidence"))
from search import get

qs = [
    "tree depth vertex ranking longest path bounded tree-depth graph algorithm",
    "tree-depth scalable distributed control synchronization multi agent systems performance consensus fundamental limits",
    "graph parameter tree-depth networked control multi agent synchronization decentralised control feedback",
    "bounded tree-depth graphs path length Nesetril Ossona de Mendez height elimination tree",
    "minimax team decision causal graph order information communication coordination bounded uncertainty",
    "scalability robustness performance fundamental limitations consensus path graphs string stability integrator networks",
    "coherence large scale networks fundamental limitations spatially distributed control Bamieh consensus",
    "Euler Lagrange systems multi agent communication consensus sampling period lower bound event triggered uncertain Ruimei Zhang",
    "multi-agent consensus worst case graph synchronization error bounded uncertainties diameter path topology",
    "distributed estimation parameter identification multi agent Euler Lagrange consensus prescribed performance graph",
    "tree depth vertex ranking elimination distance graph searching cops and robber games",
    "robust dynamic programming adversarial graph sequential decision interval uncertainty control",
    "vertex ranking scheduling tree depth parallel rounds graph query adaptive",
    "graph topology multipliers string stability heterogeneous controllers predecessor following path size bounds velocity consensus",
    "active system identification minimax robust control adaptation interval gain finite horizon",
    "control barrier synchronization multi robot system edge constraints robust formation Euler Lagrange",
    "data rate theorem consensus coordination finite capacity channels nonlinear systems network constrained",
    "Euler Lagrange multi-agent systems distributed event-triggered communication synchronization security Ruimei Zhang 2026",
    "vertex ranking control graph bandwidth tree decomposition robot coordination decentralized consensus",
    "consensus scalability platoons asymmetric information spread disturbance propagation unidirectional communication network",
    "connected search price of connectivity path graph search number connected ordering",
    "connected vertex ranking tree-depth connected elimination forest",
    "distributed tree dynamic programming interval constraint propagation message passing robust optimization",
    "adjustable robust optimization endogenous uncertainty multistage adaptive order decision dependent information",
    "cooperative robotic manipulators parameter identification synchronization constraints optimal excitation bounded errors",
    "parallel variable elimination tree-depth inference graphical models rooted tree height scheduling",
    "distributed consensus minimum number communication rounds graph synchronizer worst-case topology",
    "minimum dwell time resource limited identification safety sampling continuous-time multi agent systems",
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
