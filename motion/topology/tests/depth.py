"""Check td on the small graph atlas using two different definitions."""

from functools import lru_cache
import networkx as nx
from fractions import Fraction as F
import pandas as pd
from itertools import combinations
import math


def compute(t):
    @lru_cache(None)
    def td(nodes):
        if not nodes:
            return 0
        components = list(nx.connected_components(t.subgraph(nodes)))
        if len(components) > 1:
            return max(td(frozenset(c)) for c in components)
        return 1 + min(td(nodes - {v}) for v in nodes)

    @lru_cache(None)
    def batches(nodes):
        if not nodes:
            return 0
        cs = list(nx.connected_components(t.subgraph(nodes)))
        # In each component pick 0 or 1, at least 1 overall.
        import itertools

        return 1 + min(
            batches(nodes - set(choice))
            for choice in itertools.product(*[list(c) + [None] for c in cs])
            if any(v is not None for v in choice)
        )

    v = frozenset(t.nodes)
    result = td(v)
    assert batches(v) == result
    return result


def main():
    rows = []
    for idx, t in enumerate(nx.graph_atlas_g()):
        n = len(t)
        if n < 2 or not nx.is_connected(t) or not nx.is_bipartite(t):
            continue
        d = compute(t)
        length = max(
            len(v)
            for i, j in combinations(t.nodes, 2)
            for v in nx.all_simple_paths(t, i, j)
        )
        assert d <= length < 2**d
        rows.append((idx, n, len(t.edges), d, length, str(sorted(t.edges))))
    pd.DataFrame(rows, columns=["atlas", "n", "edges", "depth", "longest", "E"]).to_csv(
        "results/bipartite.csv", index=False
    )
    print("connected bipartite n=2..7", len(rows))
    assert compute(nx.complete_bipartite_graph(3, 3)) == 4
    assert compute(nx.path_graph(8)) == 4
    q = F(1, 4)
    D = (1 - q) / (1 + q)
    assert 1 + math.ceil((2 * D - 1) / F(1, 10)) == 3


if __name__ == "__main__":
    main()
