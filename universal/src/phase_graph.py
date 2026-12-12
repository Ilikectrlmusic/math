"""Finite-state costs on histories. Graph nodes are minimal suffixes sufficient for the toll."""

from itertools import product

from math import ceil
import heapq
import numpy as np


def repeat(w, n, left=False):
    s = w * (n // len(w) + 1)
    return s[-n:] if left and n else s[:n]


def layout(words, m, cost):
    phases = []
    edges = {}
    path = []
    for w in words:
        y = repeat(w, m, left=True) + w
        phases.append(set(y[i : i + m] for i in range(len(w))))
        for i in range(len(w)):
            edges[y[i : i + m + 1]] = 0
    union = set.union(*phases)
    if sum(map(len, phases)) != len(union):
        return
    for a, b in zip(words, words[1:] + words[:1]):
        y = repeat(a, m, left=True) + repeat(b, m)
        walk = [y[i : i + m] for i in range(m + 1)]
        if walk[0] not in union or walk[-1] not in union:
            return
        if len(set(walk)) != m + 1 or set(walk[1:-1]) & union:
            return
        union.update(walk)
        path.append(walk)
        for i in range(m):
            edges[y[i : i + m + 1]] = cost if i == 0 else 0
    return edges, phases, path


def compressed(observed, default):
    # Aho-Corasick prefix machine. Edge labels longer than the present suffix cost 'default'.
    prefixes = {s[:i] for s in observed for i in range(len(s))}
    prefix = sorted(prefixes, key=lambda k: (len(k), k))
    ids = {s: j for j, s in enumerate(prefix)}
    dest = np.zeros((len(prefix), 2), dtype=int)
    pen = np.zeros_like(dest)
    for i, w in enumerate(prefix):
        for j in (0, 1):
            s = w + str(j)
            pen[i, j] = observed.get(s, default)
            while s not in ids:
                s = s[1:]
            dest[i, j] = ids[s]
    # Quotient by identical toll and successor signatures.
    cl = np.zeros(len(prefix), dtype=int)
    while True:
        sig = list(zip(map(tuple, pen), map(tuple, cl[dest])))
        label = {v: i for i, v in enumerate(dict.fromkeys(sig))}
        nxt = np.array([label[v] for v in sig])
        if np.array_equal(nxt, cl):
            break
        cl = nxt
    keep = np.unique(cl, return_index=True)[1]
    return {s: int(cl[i]) for s, i in ids.items()}, cl[dest[keep]], pen[keep]


def costs(words):
    for m in range(2, 100):
        item = layout(words, m, 1)
        if item:
            break
    else:
        raise ValueError("no admissible order")
    observed, phases, path = item
    default = len(words) - 1
    ids, dest, pen = compressed(observed, default)
    H = 6 * ceil((m + 1) * default / 6)
    return dict(
        m=m,
        words=words,
        H=H,
        default=default,
        ids=ids,
        dest=dest,
        pen=pen,
        orig=observed,
        representative=[ids[min(x)] for x in phases],
        path=path,
        f=pen + np.array([-H // 2, H // 2]),
    )


def distances(G):
    ds = []
    for j in G["representative"]:
        d = np.full(len(G["dest"]), 10**9)
        d[j] = 0
        heap = [(0, j)]
        while heap:
            val, q = heapq.heappop(heap)
            if val != d[q]:
                continue
            for nxt, p in zip(G["dest"][q], G["pen"][q]):
                if d[nxt] > val + p:
                    d[nxt] = val + p
                    heapq.heappush(heap, (int(d[nxt]), int(nxt)))
        ds.append(d[G["representative"]])
    return np.asarray(ds)


def examples(k):
    lower = []
    step = 3
    while len(lower) < k:
        low = set()
        for z in product("01", repeat=step - 2):
            w = "0" + "".join(z) + "0"
            if w.count("1") != step // 3:
                continue
            key = min(w[i:] + w[:i] for i in range(step))
            if key not in low and not any(
                repeat(x, step + len(x)) == repeat(w, step + len(x)) for x in lower
            ):
                if all(
                    w != w[:i] * (step // i) for i in range(1, step) if step % i == 0
                ):
                    low.add(key)
                    lower.append(w)
        step += 3
    return [s for w in lower[:k] for s in (w, w.translate(str.maketrans("01", "10")))]


if __name__ == "__main__":
    for k in (1, 2, 3, 4, 5, 8):
        G = costs(examples(k))
        print(k, G["words"], G["m"], G["H"], len(G["dest"]), G["representative"])
        D = distances(G)
        assert np.all(
            D == ((np.arange(2 * k)[None, :] - np.arange(2 * k)[:, None]) % (2 * k))
        )
        if k == 2:
            print(D)
