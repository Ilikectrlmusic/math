from seven import *
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import block_diag as bd, hstack, vstack, csr_matrix


def norm(a):
    a = np.array(a, float)
    return a / np.max(abs(a), axis=1)[:, None]


def solve(sign, modes):
    blocks = []
    sizes = []
    n = len(modes)
    for m in modes:
        blocks.append([norm(a).T for a in cases(sign, m) if a])
        sizes.append(len(blocks[-1]))
    A = bd([a for b in blocks for a in b], format="csc")
    T = bd([np.tile(np.eye(8), (count, 1)) for count in sizes])
    B = vstack(
        [
            hstack([A, -T]),
            hstack([csr_matrix((8, A.shape[1])), np.tile(np.eye(8), (1, n))]),
        ]
    )
    obj = np.ones(B.shape[1])
    obj[-8 * n :] = 0
    tar = np.zeros(B.shape[0])
    if min(sign) > 0:
        tar[-7:] = -1
    else:
        tar[-8] = -1
    r = linprog(
        obj,
        A_eq=B,
        b_eq=tar,
        bounds=[(0, None)] * A.shape[1] + [(None, None)] * (8 * n),
        method="highs",
    )
    if not r.success:
        return
    return r.x[-8 * n :].reshape(-1, 8), blocks, r.x[: -8 * n]


import gzip, json
from pathlib import Path


def choose(s):
    m = [(a, 0, 0) for a in (0, 1)]
    if min(s) == 1:
        return [m]
    if s[1:6] == (-1, 1, 1, 1, -1):
        return [[(a, b, 0) for a in (0, 1) for b in (0, 1)]]
    return [[(a, b, c) for a in (0, 1)] for b, c in [(0, 0), (1, 0), (0, 1), (1, 1)]]


def main():
    proof = {}
    for sign in signatures():
        for modes in choose(sign):
            res = solve(sign, modes)
            if res:
                break
        else:
            raise ValueError(sign)
        target, blocks, weights = res
        sol = []
        j = 0
        for m, b in zip(modes, blocks):
            rows = []
            for x in b:
                n = x.shape[1]
                row = [
                    (k, round(a * 10**12))
                    for k, a in enumerate(weights[j : j + n])
                    if round(a * 10**12) > 0
                ]
                j += n
                rows.append(row)
            sol.append(dict(mode=m, dual=rows))
        proof[key(sign)] = sol
        assert j == len(weights)
        print(key(sign), modes, j, flush=True)
    Path("results/seven.json.gz").write_bytes(
        gzip.compress(json.dumps(proof, separators=(",", ":")).encode(), mtime=0)
    )


if __name__ == "__main__":
    main()
