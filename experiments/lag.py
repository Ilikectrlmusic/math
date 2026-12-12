"""Construct fixed request witnesses by simulating each causal policy with one-step lag.
Replay as ordinary external requests to check the information pattern."""

from experiments.network import *


def run():
    cfg = json.loads(Path("configs/experiment.json").read_text())
    z = [plant(v)[0] for v in cfg["spectrum"][:5]]
    T = 2**15
    s = 8
    g = 0.98
    mu = designs()[s]
    K0 = max(1.5 * h.C**2 * (2 * h.C) * (g / h.m) ** 2 * max((g / h.m) ** 2, 1.5) for h in z)
    L = K0 * max(h.R / g for h in z) ** s / max(h.C for h in z)
    x = np.full((1, T), 2, np.int8)
    # Symbol 2 triggers a change request independent of the current bit.
    last = np.full(T, 0, np.int8)
    for t, _, r in plan(T, s, mu):
        for i in range(t, min(t + s, T)):
            last[i] = 1 - last[i - 1]
        if t + s <= T:
            last[t + s : t + s + r] = last[t + s - 1]
    words = dict(
        greedy=schedule_many(x, z, g, s, mu)[0],
        rolling=rolling(x, z, g)[0],
        matched=rolling(x, z, g, limit=L)[0],
        last=last,
        dwell=(np.arange(T) // 10 + 1) % 2,
    )
    queries = {k: 1 - np.r_[0, v[:-1]] for k, v in words.items()}
    rows = []
    archive = {}
    for k, r in queries.items():
        if k == "greedy":
            w = schedule_many(r[None, :], z, g, s, mu)[0]
        elif k in ["matched", "rolling"]:
            w = rolling(r[None, :], z, g, limit=L if k == "matched" else 1.5)[0]
        elif k == "last":
            w = calendar(r, s, mu)
        else:
            w = dwell(r[None, :], 10)[0]
        assert np.array_equal(w, words[k])
        flags = np.diff(w.astype(int), prepend=0) != 0
        peak = np.log10(forcing_burst(w, z[2]))
        for n in [768, 4096, T]:
            rows.append(
                dict(
                    source=k,
                    n=n,
                    edit=np.mean(r[:n] != w[:n]),
                    change=flags[:n].mean(),
                    max_run=max(
                        map(len, "".join("1" if i else "0" for i in flags[:n]).split("0"))
                    ),
                    log_peak=peak[: n + 1].max(),
                )
            )
        archive[k + "_x"] = np.packbits(r)
        archive[k + "_y"] = np.packbits(w)
    np.savez_compressed("data/lag.npz", **archive)
    df = pd.DataFrame(rows)
    print(df.to_string(index=False))
    df.to_csv("results/lag.csv", index=False)


def forcing_burst(w, z):
    from experiments.stress import forcing

    return forcing(w[None, :], z)[0]


if __name__ == "__main__":
    run()
