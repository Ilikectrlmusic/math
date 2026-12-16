"""A causal Walsh schedule. Bit 0 is the earliest coin. No independent epoch seeds."""

from math import floor
import numpy as np


def widths(j, b):
    """Epoch j contains the one-based frames [2**j,2**(j+1))."""
    m = min(j // 2, b)
    return 1 << m, 1 << (j - m)


def walsh(seed, u):
    return (int(seed) & int(u)).bit_count() % 2


def calendar(n, q, seed, budget):
    """Return outputs on forced frames and -1 on frames accepting requests."""
    action = np.full(n, -1, dtype=np.int8)
    j = 0
    while 2**j <= n:
        K, W = widths(j, budget(j))
        force = W - floor(q * W)
        for u in range(K):
            start = 2**j - 1 + W * u
            if start >= n:
                break
            action[start : start + force] = walsh(seed, u)
        j += 1
    return action


def serve(request, q, seed, budget):
    action = calendar(len(request), q, seed, budget)
    return np.where(action < 0, request, action)


def transform(x):
    """Unnormalised fast Walsh transform, rows indexed by low-order coins."""
    x = np.array(x, copy=True)
    assert len(x) > 0 and len(x) & (len(x) - 1) == 0
    h = 1
    while h < len(x):
        r = x.reshape(-1, 2 * h)
        a, b = r[:, :h].copy(), r[:, h:].copy()
        r[:, :h] = a + b
        r[:, h:] = a - b
        h *= 2
    return x


def pack(lengths):
    """Consecutive dyadic cylinders of nondecreasing bit-length. LSB is the first toss."""
    num = 0
    old = 0
    for b in lengths:
        assert b >= old
        num <<= b - old
        idx = int(format(num, "0%db" % b)[::-1], 2) if b else 0
        num = (num + 1) % (1 << b)
        yield idx, num == 0
        old = b


def force_lag(actions, past):
    """Simulate r_t = 1-s_{t-1}. Only used to build a single fixed witness offline."""
    arr = np.asarray(actions)
    ids = np.arange(len(arr), dtype=np.int32)
    last = np.maximum.accumulate(np.where(arr >= 0, ids, -1))
    start = np.where(last < 0, past, arr[last])
    output = np.bitwise_xor(start, (ids - last) % 2).astype(np.int8)
    req = 1 - np.r_[np.int8(past), output[:-1]]
    return req, output
