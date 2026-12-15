"""Independent LP necessary test of (7) for asymmetric ratios and unequal baselines."""

from corners import lp, trees, pd
from causal import teamscale


def run():
    forest = trees(tuple(range(4)))
    rows = []
    for p, q, spread in [
        (1 / 9, 1 / (1 + 8 / (8**0.5 - 1)), 0),
        (0.26, 0.48, 0),
        (0.125, 0.5, 0.15),
        (0.33, 0.1, 0.07),
    ]:
        box = [(1.0 + spread, p), (1.0, p), (-spread, q), (0.0, q)]
        C = 1 / (1 / (1 - p) + q / (1 - q))
        lower = 1 / (1 / C + teamscale(p, q, 2, 2))
        vals = [lp(box, tree) for tree in forest]
        print(
            p,
            q,
            spread,
            "all trees",
            len(vals),
            "minimum",
            min(vals),
            "bound",
            lower,
            "gap",
            min(vals) - lower,
            flush=True,
        )
        assert min(vals) > lower - 1.0e-8
        rows.extend(
            [[p, q, spread, str(tree), v, lower] for tree, v in zip(forest, vals)]
        )
    pd.DataFrame(rows, columns=["p", "q", "spread", "tree", "lp", "bound"]).to_csv(
        "results/unequal.csv", index=False
    )


if __name__ == "__main__":
    run()
