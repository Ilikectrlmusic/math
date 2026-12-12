"""Small exact game with memory two and a discontinuity at budget three."""

import csv


def experiment(B, n):
    # Integer finite-horizon DP. At a state the adversary first requests repeat/change.
    # The controller may answer with either legal flag, paying one on mismatch.
    states = [(i, j, q) for i in range(2) for j in range(2) for q in range(B + 1)]
    V = {s: 0 for s in states}
    W = V.copy()
    for t in range(n):
        val = {}
        lag = {}
        for s in states:
            i, j, q = s
            out = {b: (j, b, max(0, q - 2 + (5 - i) * b)) for b in range(2)}
            legal = {b: z for b, z in out.items() if z[2] <= B}
            val[s] = max(
                min(int(x != b) + V[z] for b, z in legal.items()) for x in range(2)
            )
            lag[s] = min(1 - b + W[z] for b, z in legal.items())
        V, W = val, lag
        yield B, t + 1, V[1, 0, 0], W[1, 0, 0]


if __name__ == "__main__":
    with open("results/game.csv", "w") as stream:
        w = csv.writer(stream)
        w.writerow(["B", "n", "worst_edits", "lag_edits"])
        for B in [1, 2, 3, 4]:
            a = list(experiment(B, 1024))
            w.writerows(a)
            print(a[-1])
            assert (
                a[-1][2:]
                == {1: (1024, 1024), 2: (1023, 512), 3: (512, 512), 4: (512, 512)}[B]
            )
