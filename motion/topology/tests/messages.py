"""Compare local messages to graph elimination; find alternatives to central orders."""

from pathlib import Path
from fractions import Fraction as F
from itertools import permutations, product
import sys, random
import pandas as pd
import networkx as nx

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from messages import solve, orient
from policy import pack
from eliminate import feasible
from bounds import path


def cross():
    rows = []
    rng = random.Random(315712)
    for n in range(4, 10):
        for idx, T in enumerate(nx.nonisomorphic_trees(n)):
            par, order = orient(pack(T))
            both = 0
            for rep in range(30):
                boxes = [
                    (F(rng.randrange(-10, 31), 20), F(rng.randrange(1, 6), 5))
                    for i in T
                ]
                G = F(rng.randrange(1, 17), 20)
                verdict = feasible(T.edges, boxes, order, G, F(1))
                possible = solve(par, order, boxes, G) is not None
                assert verdict == possible, (n, rep, G)
                both += verdict
            rows.append([n, idx, 30, both])
    print(
        "independent interval/elimination checks",
        len(rows) * 30,
        sum(r[-1] for r in rows),
    )
    pd.DataFrame(rows, columns=["n", "index", "checks", "possible"]).to_csv(
        "results/messages.csv", index=False
    )


def split():
    # A single explicit counterexample is enough. Do not infer an optimal
    # adaptive order from these finite comparisons.
    q = F(1, 4)
    for n in range(3, 7):
        E = path(n)
        T = nx.path_graph(n)
        for v in product([0, 1, F(1, 2)], repeat=n):
            boxes = [(b, q) for b in v]
            for k in range(1, 12):
                G = F(k, 20)
                for root in T:
                    par = {root: None, **dict(nx.bfs_predecessors(T, root))}
                    if solve(par, list(par), boxes, G) is not None:
                        break
                else:
                    for order in permutations(range(n)):
                        if feasible(E, boxes, order, G, F(1)):
                            print("no single root order", n, v, G, order)
                            return
        print("n", n, "no witness in this grid", flush=True)


if __name__ == "__main__":
    cross()
    split()
