from functools import lru_cache
from itertools import product


@lru_cache(None)
def test(w, r, sgn):
    if len(w) < 2**r:
        return True
    if r == 0:
        return len(w) == 0
    dp = [-1]
    for j in range(len(w)):
        for i in reversed(dp):
            if i >= 0 and sgn * (w[i] + w[j] + 2 * sum(w[i + 1 : j])) <= 0:
                continue
            if test(w[i + 1 : j], r - 1, sgn):
                dp.append(j)
                if test(w[j + 1 :], r - 1, sgn):
                    return True
                break
    return False


def brute(A, B):
    for r in (1, 2, 3):
        for n in range(3 * 2 ** (r - 1), 2 ** (r + 1)):
            vals = [
                w
                for w in product([-A, B], repeat=n)
                if not test(w, r, 1) and not test(w, r, -1)
            ]
            if vals:
                print(
                    A,
                    B,
                    r,
                    n,
                    len(vals),
                    ["".join("H" if x < 0 else "L" for x in w) for w in vals[:4]],
                    flush=True,
                )
                break


for a, b in [(11, 10), (4, 3), (3, 2), (17, 10), (19, 10)]:
    brute(a, b)
    test.cache_clear()
