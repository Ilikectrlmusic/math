"""Prefix and endpoint guarantees with a certified locked continuation, for known modes."""

from math import floor
import numpy as np
from src.private import walsh


def opnorm(A):
    x, y = A[..., 0, 0], A[..., 0, 1]
    z, w = A[..., 1, 0], A[..., 1, 1]
    return 0.5 * (np.hypot(x + w, y - z) + np.hypot(x - w, y + z))


def credit_guard(r, setup, q, key, base=32, relax=False):
    """Exchange realised edit savings for reserved contraction, with prefixwise dominance."""
    A, P, C = setup
    a = A[0, :, 0, 0]
    M = a + np.sqrt(A[0, :, 0, 1] * A[0, :, 1, 0])
    R = np.maximum(1.0, opnorm(A[0]))
    assert (M < 1).all() and (C * M**base < 1).all()
    assert (np.log(M) + q * np.log(R / M) <= 0).all()
    n = len(r)
    s = np.empty(n, np.int8)
    i = 0
    j = 0
    while i < n:
        K = 1 << (j // 2)
        W = (base << j) // K
        k = min(floor(q * W), floor(np.min((-np.log(C) - W * np.log(M)) / np.log(R / M))))
        assert 0 <= k < W
        for u in range(K):
            if i >= n:
                break
            ref = walsh(key >> 1, u) ^ (int(key) & 1)
            Z = np.broadcast_to(np.eye(2), (len(C), 2, 2))
            credit = 0
            for t in range(1, min(W, n - i) + 1):
                if t > W - k and credit == 0:
                    s[i + t - 1 : i + W] = r[i + t - 1 : i + W]
                    break
                bit = r[i + t - 1]
                saving = credit + int(t <= W - k and bit != ref)
                future = W - t
                free = max(0, min(k, future) - saving)
                X = A[bit] @ Z
                v = np.maximum(opnorm(X), opnorm(P[ref] @ X))
                accept = np.all(v <= (C * R if relax else C)) and np.all(
                    np.log(v) + (future - free) * np.log(M) + free * np.log(R) <= 0
                )
                if accept:
                    s[i + t - 1] = bit
                    Z = X
                    credit = saving
                else:
                    s[i + t - 1] = ref
                    Z = A[ref] @ Z
                    credit = saving - int(bit != ref)
                assert credit >= 0
            i += W
        j += 1
    return s
