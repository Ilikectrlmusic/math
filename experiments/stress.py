"""Delayed excitation, a suffix-gate witness search, service width and timing uncertainty."""

from experiments.network import *
import time


def forcing(y, z):
    states = np.full((len(y), 2), 1 / sqrt(2))
    vals = np.ones((len(y), y.shape[1] + 1))
    A = np.stack([z.A, z.A.T])
    for i in range(y.shape[1]):
        states = (A[y[:, i]] @ states[..., None])[..., 0] + 1 / sqrt(2)
        vals[:, i + 1] = np.linalg.norm(states, axis=1)
    return vals


def delay(cfg, pairs):
    g = cfg["g"]
    s = cfg["default_s"]
    mean = designs()[s]
    starts = np.array([0, 32, 64, 128, 256, 512, 1024, 2048])
    T = int(starts.max() + 512)
    t = np.arange(T)
    x = np.array([(t >= w) & (t < w + 512) & (t % 2 == 0) for w in starts], np.int8)
    words = trace(x, pairs, g, np.full(len(starts), 329), s, mean, ablate=False)
    out = []
    hist = dict(x=x, wait=starts)
    for name, y in words.items():
        f = forcing(y, pairs[2])
        hist[name + "_y"] = y
        hist[name + "_f"] = f
        for j, w in enumerate(starts):
            a = y[j, w : w + 512]
            mask = a != x[j, w : w + 512]
            out.append(
                dict(
                    policy=name,
                    wait=w,
                    log_peak=np.log10(f[j, : w + 513].max()),
                    early=np.argmax(mask) if mask.any() else len(a),
                    edits=mask.mean(),
                )
            )
    d = pd.DataFrame(out)
    d.to_csv("results/delay.csv", index=False)
    np.savez_compressed("data/delay.npz", **hist)
    print(d.pivot(index="wait", columns="policy", values="log_peak").round(4).to_string())


def gate(cfg, pairs):
    # Compress the search into one C++ call. A failed gate is not itself a violation of stability.
    for s in [8, 16, 32, 64]:
        mean = designs()[s]
        r = locks(mean, 0)
        n = s + r
        g = cfg["g"]
        x = np.array(
            [
                (np.arange(n) >= (l)) & (np.arange(n) % 2 == j)
                for l in range(1, s)
                for j in [0, 1]
            ],
            np.int8,
        )
        flags = []
        for first in range(1, s):
            for tail in [0, 1, 2]:
                f = np.zeros(n, np.int8)
                f[first:s] = 1
                f[n - tail - 1 :: -11][:first] = 1
                flags.append(f)
        x = np.vstack([x, np.bitwise_xor.accumulate(np.array(flags), axis=1)])
        y = schedule_many(x, pairs, g, s, mean, 3)
        worst = (0.0,)
        for k, z in enumerate(pairs):
            A = np.stack([z.A, z.A.T]) / g
            B = np.broadcast_to(np.eye(2), (len(x), 2, 2))
            for i in range(n - 1, -1, -1):
                B = B @ A[y[:, i]]
                if i < s:
                    v = norm2(B) / (z.C * (g / z.m) ** 2)
                    if v.max() > worst[0]:
                        worst = (float(v.max()), int(v.argmax()), i, k)
        print("suffix search", s, worst, flush=True)
        if worst[0] > 1:
            j = worst[1]
            w = validate(x[j : j + 1], y[j : j + 1], pairs, g, s, mean)
            alt = schedule_many(x[j : j + 1], pairs, g, s, mean)
            v = validate(x[j : j + 1], alt, pairs, g, s, mean)
            assert max(v) < 1 + 1.0e-10 and max(w[:2]) < 1 + 1.0e-10 and w[2] > 1
            Path("results/witness.json").write_text(
                json.dumps(
                    dict(
                        s=s,
                        r=r,
                        request="".join(map(str, x[j])),
                        dropped="".join(map(str, y[j])),
                        guarded="".join(map(str, alt[0])),
                        maxima_without=list(w),
                        maxima_with=list(v),
                        suffix_start=worst[2],
                        mode=worst[3],
                    ),
                    indent=2,
                )
            )
            return


def services(cfg, pairs):
    g = cfg["g"]
    ages = designs()
    load = np.load("data/validation.npz")
    x = load["requests"][:24].reshape(-1, cfg["nframes"])
    rows = []
    archive = {}
    for s in cfg["services"]:
        a = schedule_many(x, pairs, g, s, ages[s])
        b = np.array([calendar(w, s, ages[s]) for w in x])
        for name, word in [("greedy", a), ("last", b)]:
            f = forcing(word, pairs[2])
            archive[name + str(s)] = np.packbits(word, axis=1)
            for j in range(len(x)):
                rows.append(
                    dict(
                        s=s,
                        policy=name,
                        seed=load["seeds"][j // 6],
                        profile=cfg["profiles"][j % 6],
                        edits=(x[j] != word[j]).mean(),
                        log_peak=log10_(f[j].max()),
                    )
                )
    d = pd.DataFrame(rows)
    d.to_csv("data/services.csv", index=False)
    np.savez_compressed("data/services.npz", **archive)
    d.groupby(["s", "policy", "profile"])[["edits", "log_peak"]].mean().to_csv(
        "results/services.csv"
    )


def log10_(x):
    return float(np.log10(x))


def jitter(cfg):
    # Common per-hold multiplicative perturbations for every tested output.
    rng = np.random.default_rng(721209)
    N = 32
    T = cfg["nframes"]
    load = np.load("data/validation.npz")
    p = np.array(cfg["spectrum"])[:5]
    H = np.stack([plant(v)[1] for v in p])
    pol = ["greedy", "last", "prefix", "rolling", "dwell"]
    idx = np.arange(N) * 6
    words = np.array([np.unpackbits(load[a + "_phase"], axis=1)[idx] for a in pol], int)
    noise = rng.uniform(-1, 1, size=(N, T, 4))
    np.savez_compressed("data/jitter.npz", noise=noise, idx=idx)
    rows = []
    g = cfg["g"]
    gaps = np.array([[2.0, 8.0, 8.0, 2.0], [8.0, 2.0, 2.0, 8.0]])
    for level in cfg["levels"]:
        W = np.broadcast_to(np.eye(2), (len(pol), N, len(p), 2, 2))
        peak = np.ones(W.shape[:3])
        resp = np.full(W.shape[:-1], 1 / sqrt(2))
        forced = np.ones_like(peak)
        for t in range(T):
            M = H
            for j in range(4):
                h = gaps[words[:, :, t], j, None] * (1 + level * noise[None, :, t, j, None])
                d = -np.expm1(-h)
                X = np.empty(W.shape)
                X[..., 0, 0] = 1 - p * (h - d)
                X[..., 0, 1] = d
                X[..., 1, 0] = -p * d
                X[..., 1, 1] = 1 - d
                M = X @ M
            A = np.linalg.inv(H) @ M
            W = A @ W / g
            peak = np.maximum(peak, norm2(W))
            resp = (A @ resp[..., None])[..., 0] + 1 / sqrt(2)
            forced = np.maximum(forced, np.linalg.norm(resp, axis=-1))
        for a, k in enumerate(pol):
            for i in range(N):
                for j, v in enumerate(p):
                    rows.append(
                        dict(
                            seed=load["seeds"][i],
                            policy=k,
                            p=v,
                            level=level,
                            peak=peak[a, i, j],
                            forced=forced[a, i, j],
                            root=g * norm2(W[a, i, j]) ** (1 / T),
                        )
                    )
    d = pd.DataFrame(rows)
    d.to_csv("data/jitter.csv", index=False)
    d.groupby(["policy", "level"])[["peak", "root", "forced"]].max().to_csv("results/jitter.csv")


if __name__ == "__main__":
    cfg = json.loads(Path("configs/experiment.json").read_text())
    pairs = [plant(v)[0] for v in cfg["spectrum"][:5]]
    delay(cfg, pairs)
    gate(cfg, pairs)
    services(cfg, pairs)
    jitter(cfg)
