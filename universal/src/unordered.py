"""Independent Bellman test of the exact nonmonotone family, with a constructive upper policy."""

from fractions import Fraction as F
import csv
import numpy as np


def value(L, B):
    if B < 2 * L:
        return F(1)
    s = B - 2 * L + 1
    return max(F(L, L + 1), F(2 * L + s, 2 * L + 2 * s))


def verify_episode(L, B):
    if B < 2 * L:
        return
    s = min(4, B - 2 * L + 1)
    for i in range(s + 1):
        # i ones accepted, then an accepted zero except in the cutoff case.
        free = i + int(i < s)
        flags = [1] * i + [0]
        bit = q = 0
        for b in flags:
            q = max(0, q + (L if b != bit else 2 * b - 1))
            bit = b
            assert q <= B
        forced = q + int(i == s)
        assert F(forced, forced + free) <= value(L, B)


def solve(L, M, T):
    # All capacities together. Infinity marks inability to remain inside the graph.
    B = np.arange(M + 1)[:, None]
    Q = B.T
    bad = 10 * T
    V = np.where(Q <= B, 0, bad)
    v0 = V
    v1 = V
    left = np.clip(Q - 1, 0, M).ravel()
    jump = np.clip(Q + L, 0, M).ravel()
    up = np.clip(Q + 1, 0, M).ravel()

    def turn(a, b):
        # Both possible requests tested explicitly.
        return np.minimum(bad, np.maximum(np.minimum(a, 1 + b), np.minimum(b, 1 + a)))

    for i in range(1, T + 1):
        stay0 = v0[:, left]
        flip1 = np.where(Q + L > B, bad, v1[:, jump])
        flip0 = np.where(Q + L > B, bad, v0[:, jump])
        stay1 = np.where(Q + 1 > B, bad, v1[:, up])
        v0, v1 = np.where(Q > B, bad, turn(stay0, flip1)), np.where(
            Q > B, bad, turn(flip0, stay1)
        )
        if i in [16, 64, 256, 1024, 4096, T]:
            for m, count in enumerate(v0[:, 0]):
                verify_episode(L, m)
                ratio = value(L, m)
                err = F(int(count)) - ratio * i
                assert abs(err) <= 2 * m + 8
                yield dict(
                    L=L,
                    B=m,
                    n=i,
                    edits=int(count),
                    value=str(ratio),
                    count_error=float(err),
                )


def main():
    rows = []
    for L in [2, 3, 4, 6, 8, 12]:
        a = list(solve(L, 2 * L + 8, 4096))
        rows += a
        print(L, len(a), max(abs(r["count_error"]) for r in a if r["n"] == 4096))
    with open("results/nonorder.csv", "w") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
