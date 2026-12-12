"""Queries for restart guarantees and cost of uniform stability. Save bibliographic facts only."""

import subprocess, json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode
from time import sleep

queries = {
    "transients": "transient growth bounds joint spectral radius switched linear systems peak norm",
    "transientcontrol": "minimize peak transient amplification switching linear systems nonnormal matrix products",
    "constrained": "constrained joint spectral radius stability regular switching signals multinorm",
    "perf": "worst case peak to peak gain switched systems path dependent switching disturbances Lyapunov",
    "weak": "weakly hard real time systems induced gain performance constraints switching sequences",
    "limit": "near optimal switching sequence joint spectral radius lower spectral radius dwell time automata",
    "positive": "lower spectral radius nonnegative matrices minimum products antinorm extremal sequences",
    "matrix": "ergodic optimisation matrix products Sturmian optimal switching frequency devil staircase",
    "cost": "cost optimal enforcement safety shields interference reactive synthesis minimum edits Hamming",
    "repair": "per character cost repairing word languages finite state transducers",
    "rest": "uniform boundedness linear matrix cocycles constrained switching transient stability growth rates",
    "benefit": "stabilizability radius feedback nonuniform exponential estimates switched system pointwise",
    "freq": "stability switched systems mode dependent switching frequency constraints average dwell time lower bound",
    "input": "switched linear systems input to state stability uniform bounded input bounded state matrix products",
    "co": "weakly hard control scheduling co-design resource allocation deadlines transient stability",
    "latest": "performance guarantees control scheduling weakly hard real time control systems transmission constraints",
    "recent": "joint spectral radius constrained switching systems state dependent dwell time growth exponential stabilization",
    "peak": "transient bounds switching systems stability overshoot nonnormal switching performance",
    "attack": "multi-agent control communication transmission scheduling stability bound networked control systems",
    "growth": "linear switched systems optimal growth maximum transient magnitude overshoot",
    "gap": "price stability switching frequency constrained switching average dwelling peak gain",
    "safety": "shield synthesis optimal quantitative reactive safety systems minimal deviation",
    "gain": "induced lp gains constrained switching systems multinorm stability performance",
    "discrete": "tight worst-case performance transient switched linear dynamical systems constrained switching sequences",
    "cost2": "cost of stability online control regret competitive ratio switching costs competitive control",
}


def request(url):
    r = subprocess.run(["curl", "--fail", "--max-time", "28", "-LsS", url], capture_output=True)
    if r.returncode or len(r.stdout) < 50:
        raise ValueError(str(r.returncode))
    return r.stdout


def run(item):
    k, q = item
    params = {"query.bibliographic": q, "rows": 18}
    if k in ["latest", "recent", "attack", "co", "peak", "cost2"]:
        params["filter"] = "from-pub-date:2023-01-01,until-pub-date:2026-12-12"
    url = "https://api.crossref.org/works?" + urlencode(params)
    for _ in range(2):
        try:
            rec = json.loads(request(url))["message"]["items"]
            values = [
                dict(
                    doi=r["DOI"],
                    title=r.get("title", [""])[0],
                    year=r.get("published", {}).get("date-parts", [[None]])[0][0],
                )
                for r in rec
            ]
            out = {"url": url, "date": "2026-12-12", "records": values}
            Path("evidence/queries", k + ".json").write_text(
                json.dumps(out, ensure_ascii=False, indent=1)
            )
            return k, len(values)
        except Exception as e:
            err = str(e)
            sleep(1)
    return k, err


if __name__ == "__main__":
    Path("evidence/queries").mkdir(exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        for r in pool.map(run, queries.items()):
            print(r, flush=True)
