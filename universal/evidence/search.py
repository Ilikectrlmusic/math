"""Metadata only. No source manuscripts included."""

import subprocess, json, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode
from collections import Counter

Q = {
    "curve": "approachability repeated games convergence rates bounded cumulative loss smooth sets",
    "energy": "multidimensional energy games bounded average energy objectives finite-memory strategies",
    "mean": "multi-dimensional mean-payoff games memory requirements generalized energy games",
    "window": "window mean payoff games strategies bounded windows multi weighted games",
    "upper": "upper capacity bounds finite memory energy mean payoff games strategy synthesis",
    "littlestone": "minimum worst-case errors predicting sequence Littlestone dimension tree rank online learning",
    "strahler": "Strahler number branching prefix tree Vapnik dimension online prediction deterministic mistake bounds",
    "repair": "regular repair languages sequential transducers Hamming cost streaming asymptotic cost",
    "shield": "minimal deviation shielding mean payoff games quantitative enforcement online controllers",
    "cocycle": "ergodic optimization matrix cocycles joint spectral radius almost additive measure",
    "extremal": "positive matrices joint spectral radius switching games Barabanov norm extremal antinorm",
    "game": "matrix multiplication games entropy games minimax spectral radius positive matrices",
    "control": "switched systems stabilization joint spectral radius switching cost constrained switching",
    "stochastic": "approachability target convex sets bounded cumulative regret differential games state constraints",
    "lagrange": "strong duality constrained deterministic games Lagrangian multiobjective mean-payoff games",
    "vector": "approachability vector payoffs repeated stochastic games convergence rates finite state",
    "lag": "regret with switching costs optimal tradeoff worst-case adversary full information",
    "late": "control scheduling weakly hard stabilization switched systems transient gain",
    "gamma": "Peierls barrier double well subaction phase transition symbolic dynamics Aubry sets",
    "calib": "ergodic optimization subaction bounded discrepancy rotation sets maximizing measures",
    "bounded": "bounding games infinite-state energy games mean-payoff finite memory",
    "stability": "input output gain discrete time linear switching systems constrained joint spectral radius peak transient",
    "pde": "risk sensitive dynamic programming nonexpansive Shapley operator additive eigenvector deterministic games",
    "approach": "bounded approachability online learning deterministic adversary response repeated games polytope",
    "coercive": "thermodynamic formalism zero temperature measure selection double well symbolic potentials Peierls",
    "stable": "worst case loss online control optimal switching dwell-time stability performance",
    "drift": "Lyapunov optimization deterministic sample path drift plus penalty bounded queue size",
    "add": "almost additive sequences bounded distortion Lyapunov exponent joint spectral radius constrained products",
    "structure": "subshifts topological entropy tree winning sets branching independence sets",
    "bit": "channel coding zero error feedback capacity constrained errors liar games online repair",
    "power": "networked control event triggered communication minimum data rate stabilization repeated games",
    "jumps": "switched linear systems joint spectral radius memory polynomial stability guarantees scheduling",
}
OUT = Path(__file__).parent / "queries"


def get(url):
    for i in range(2):
        r = subprocess.run(
            ["curl", "-fLsS", "--max-time", "20", url], capture_output=True
        )
        if not r.returncode and r.stdout:
            return r.stdout
        time.sleep(1)
    raise RuntimeError(str(r.returncode))


def fetch(pair):
    name, query = pair
    p = {"query.bibliographic": query, "rows": 25}
    if name in ("late", "jumps", "stable", "stability", "power", "pde"):
        p["filter"] = "from-pub-date:2023-01-01,until-pub-date:2026-12-12"
    u = "https://api.crossref.org/works?" + urlencode(p)
    try:
        a = json.loads(get(u))["message"]["items"]
        b = [
            dict(
                doi=v["DOI"].lower(),
                title=v.get("title", [""])[0],
                year=v.get("published", {}).get("date-parts", [[None]])[0][0],
            )
            for v in a
        ]
        (OUT / (name + ".json")).write_text(
            json.dumps(
                dict(query=query, date="2026-12-12", url=u, records=b),
                ensure_ascii=False,
                indent=1,
            )
        )
        return name, len(b)
    except Exception as e:
        return name, str(e)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    with ThreadPoolExecutor(3) as p:
        for v in p.map(fetch, Q.items()):
            print(v, flush=True)
    recs = [
        v["doi"]
        for f in OUT.glob("*.json")
        for v in json.loads(f.read_text())["records"]
    ]
    print(len(recs), len(set(recs)))
