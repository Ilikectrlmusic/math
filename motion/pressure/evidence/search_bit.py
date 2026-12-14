"""Public bibliographic metadata. Cache query results with author supplied titles."""

import sys, json
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parents[1] / "evidence"))
from search import get

qs = [
    "one bit distributed estimation minimax limited communication parameter bounded errors thresholds worst case",
    "one bit information communication constraints quantized feedback worst case uncertain nonlinear control",
    "binary broadcast scalar information team minimax control distributed uncertainty robust optimization",
    "two stage robust optimization one bit policy binary decision K adaptability measurement uncertainty",
    "event triggered Euler Lagrange consensus communication one bit broadcast quantization unknown parameters robot network",
    "quantized Euler Lagrange systems cooperative control finite level quantizer one bit consensus graph",
    "star topology one bit communication minimax networked control consensus broadcast limits decentralized teams",
    "minimax bounded uncertainty adaptive control robust dual control transient peak worst case identification",
    "safety constrained system identification controlled excitation bounded error worst case robust actuator sampling",
    "distributed coordination minimum communication rounds tree depth graph vertex ranking feedback parallel decisions",
    "one bit control multi agent communication lower bound distance formation coordination actuator sampling",
    "parameter identification Euler Lagrange synchronization concurrent learning constrained robot manipulators interval uncertainty",
    "Ruimei Zhang Euler Lagrange multiagent uncertain directed consensus communication event-triggered DoS",
    "control capacity one bit feedback uncertain gain multiplicative noise stabilization worst case",
    "decentralized control partial history sharing robust minimax team decision nonstochastic information states",
    "discrete adjustable robust optimization finite adaptability partition continuous observation decision rule",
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
