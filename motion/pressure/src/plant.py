"""One broadcast, two targets. Uses the D2 two-joint testing harness after startup."""

from fractions import Fraction as F
from pathlib import Path
from itertools import product
import sys, json
import numpy as np
import pandas as pd
from certify import exact, decode

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "latency" / "src"))
from joints import dyn
from longer import integrate

EPS = 1.0e-5
T = 0.001

RESET = 1


def design(w):
    c = json.loads(Path("results/candidates.json").read_text())[str(w)]
    r = exact(str(w), c)
    r.update(decode(c))
    q, D, S = r["q"], r["D"], r["S"]
    Z = S / 2 - 1
    t = (w - 1) / F(w * w + w - 1)
    r.update(Z=Z, X=2 + 4 * q * Z / (1 - q) - S / (2 * D), E=(1 - t) / (1 + t))
    return r


def worlds(r, N, seed):
    rng = np.random.default_rng(seed)
    q = r["q"]
    c, v, D, Z, E, a, b, d = (r[k] for k in ("c", "v", "D", "Z", "E", "a", "b", "d"))
    cases = []

    def face(name, *settings):
        ranges = []
        for z, radius, plus in settings:
            p = (1 - radius) / (1 + radius)
            u = 2 * z / (1 - q)
            slope = 1 + p * u if plus else -1 + (q / p) * u
            endpoints = (p, F(1)) if plus else (q, q / p)
            ranges.append([(k, k * u - slope) for k in endpoints])
        for choice in product(*ranges):
            K, X = zip(*choice)
            assert min(K) >= q and max(K) <= 1 and max(map(abs, X)) <= 1
            cases.append((name, K, X))

    face("A", (c, d, True), (v, d, False))
    face("J", (c, a, False), (v, D, True), (v, b, False))
    face("static_pos", (Z, D, True), (Z, E, False))
    face("static_neg", (Z, E, False), (Z, D, True))
    for j in (0, 1):
        cases.append(("I", [1, q][:: 1 - 2 * j], [-1, 1][:: 1 - 2 * j]))
    n = len(cases) + 48
    gain = rng.uniform(float(q), 1, (n, N))
    xi = rng.uniform(-1, 1, (n, N))
    label = np.full(n, "random", dtype="U12")
    for j, (case, K, X) in enumerate(cases):
        label[j] = case
        gain[j, : len(K)] = K
        xi[j, : len(X)] = X
    assert np.max(abs(xi)) <= 1
    d = rng.uniform(-0.3025, -0.2975, gain.shape)
    B = rng.uniform(0.8, 1.2, gain.shape)
    beta = rng.uniform(-0.002, 0.002, gain.shape)
    P = np.stack(
        [1 / gain + d * d / B, 1 / B, -d / B, xi / gain - d * beta / B, beta / B],
        axis=-1,
    )
    E = rng.uniform(-1, 1, (24, n, N, 2))
    E[:, : len(cases)] = np.sign(E[:, : len(cases)])
    return label, P, E


def run(
    w,
    N,
    seed,
    source,
    sub=4,
    noise=1e-18,
    scale=0.999995,
    kick=1e-6,
    bits=36,
    guard=False,
    exploratory=False,
):
    r = design(w)
    L = int(r["L"])
    edges = np.array([[0, j] for j in range(1, N)]).T
    label, P, E = worlds(r, N, seed)
    n = len(P)
    q = 1 / L
    s0 = source in ("silent", "matched")
    assert s0 or source in ("bit", "common", "low", "high")
    c, v = [float(r[k]) for k in ("c", "v")]
    if s0 or source == "common":
        c = v = float(r["Z"])
    pilot = 2 * np.r_[c, np.repeat(v, N - 1)] / (1 - q)
    quant = lambda x: np.rint(x * (2.0**bits)) / (2.0**bits)
    G = float(r["S"] if source == "silent" else r["G_upper"])
    h = EPS / G * scale
    if guard:
        assert source == "bit" and 0 < scale <= 1
        h = (EPS - 2 * noise * (G + 4)) / (G + 2.0 ** (-bits)) * scale
        assert h > 0
        e = 2 * noise / h
        assert 64 * L * e <= kick <= 0.01 and bits >= 8 and r["padding"] >= F(1, 8)
    amp = 1 + e if guard else 1
    pilot = pilot * amp
    X = np.zeros((n, N, 4))
    Z = np.zeros((n, N, 2))
    U = Z.copy()
    U[..., 0] = pilot
    pair = np.zeros(n)
    peak = np.zeros((n, 2))
    width = np.zeros(n)
    absolute = np.zeros(n)
    position = np.zeros(n)
    now = 0.0
    trace = []
    work = np.zeros(n)
    maximum = np.zeros(n)

    def advance(end, command):
        nonlocal pair, now, X, peak, width, absolute, position, work, maximum
        dt = (end - now) / sub
        assert dt > 0
        maximum = np.maximum(maximum, abs(command).max((1, 2)))
        work += np.sum(command**2, (1, 2)) * (end - now)
        for _ in range(sub):
            d1 = dyn(X, P, command, 1.0)
            d2 = dyn(X + dt * d1 / 2, P, command, 1.0)
            d3 = dyn(X + dt * d2 / 2, P, command, 1.0)
            d4 = dyn(X + dt * d3, P, command, 1.0)
            X = X + (d1 + 2 * d2 + 2 * d3 + d4) * (dt / 6)
            span = np.ptp(X[..., 2:], axis=1) / EPS
            pair = np.maximum(pair, span.max(1))
            span = abs(X[:, edges[0], 2:] - X[:, edges[1], 2:]).max(1) / EPS
            peak = np.maximum(peak, span)
            width = np.maximum(width, np.ptp(X[..., :2], axis=1).max(1) / (2 * EPS * T))
            absolute = np.maximum(absolute, abs(X[..., 2:]).max((1, 2)) / T)
            position = np.maximum(position, abs(X[..., :2]).max((1, 2)) / T)
        now = end
        obs = X[..., 2:] + noise * E[len(trace)]
        trace.append((end, command.copy(), X.copy(), obs, peak.copy()))
        return obs

    s = (advance(h / 2, U)[..., 0] / (h / 2)).clip(pilot / L - 1, pilot + 1)
    initial = advance(h, U)[..., 0]
    at = initial.copy()
    duration = np.ones_like(s)

    rr = np.arange(n)
    observed_s = s.copy()
    # Clip to the physical feasible set first. The virtual slope lies inside the inflated load interval.
    s = s / amp
    signal = (2 * s[:, 0] > float(r["threshold"])).astype(int)
    if source == "low":
        signal[:] = 0
    if source == "high":
        signal[:] = 1
    target = np.where(signal, float(r["yp"]), float(r["ym"]))
    if s0:
        target[:] = float(r["X"])
        signal[:] = -1
    ell = np.maximum(q, (s - 1) / (pilot / amp))
    upper = np.minimum(1, (s + 1) / (pilot / amp))
    assert np.max(ell - upper) < 1e-12
    change = quant(2 * (target[:, None] - 2 * s) / (ell + upper))
    if guard:
        change = quant(2 * amp * (target[:, None] - 2 * s) / (ell + upper))
    minimum = kick if exploratory else np.ceil(kick * 2.0**bits) / 2.0**bits
    U[..., 0] = pilot + np.copysign(np.maximum(abs(change), minimum), change)
    s = observed_s
    target = target * amp
    end = 2
    Y = advance(h * end, U)
    startup = peak.copy()
    delta = U[..., 0] - pilot
    assert np.all(abs(delta) > 0)
    kh = (((Y[..., 0] - at) / (h * duration) - s) / delta).clip(1 / L, 1)
    U[..., 0] = pilot - (s + Y[..., 0] / (RESET * h)) / kh
    Y = advance((end + RESET) * h, U)
    reset = peak.copy()
    center = Z.copy()
    center[..., 0] = pilot - s / kh
    tri = np.array([[1.0, 0.0], [0.0, 1.0], [-1.0, -1.0]])
    for g, (dt, mag) in enumerate(
        [(h, 0.03), (10 * h, 0.20), ((T - (end + RESET + 33) * h) / 3, 0.3)]
    ):
        assert dt >= h - 1.0e-14
        origin = Y
        vel = []
        forces = []
        for vec in tri:
            if g == 0:
                force = center + mag * vec
            else:
                ref_acc = mag * vec - origin / (3 * dt)
                force = fit[..., 2] + (fit[..., :2] @ ref_acc[..., None])[..., 0]
            v = advance(now + dt, force)
            vel.append((v - Y) / dt)
            forces.append(force)
            Y = v
        mat = np.stack(vel, axis=2)
        mat = np.concatenate([mat, np.ones_like(mat[..., :1])], axis=-1)
        fit = np.linalg.solve(mat, np.stack(forces, axis=2)).swapaxes(-1, -2)
    times, forces, states, obs, peaks = map(np.array, zip(*trace))
    last = np.zeros_like(s)
    for j in range(1, len(times)):
        changed = np.any(forces[j] != forces[j - 1], axis=2)
        assert np.all(times[j - 1] - last[changed] >= h - 1.0e-14)
        last[changed] = times[j - 1]
    assert np.all(times[-1] - last >= h - 1.0e-14) and abs(times[-1] - T) < 1.0e-14
    corr, plain = integrate(
        times, obs, forces, 1.0, at=range(len(times) - 3, len(times))
    )
    error = np.max(abs(corr - P), (1, 2))
    risk = error * T / noise
    ok = (
        (peak.max(1) <= 1)
        & (absolute <= 1)
        & (width <= 1)
        & (position <= 1)
        & (maximum <= 200 * L)
    )
    frame = pd.DataFrame(
        dict(
            sample=rr,
            kind=label,
            h=h,
            center_input=pilot[0],
            leaf_input=pilot[1],
            bit=signal,
            target=target,
            peak=peak.max(1),
            init1=startup[:, 0],
            init2=startup[:, 1],
            reset=reset.max(1),
            position=position,
            absolute=absolute,
            width=width,
            torque=maximum,
            work=work,
            error=error,
            risk=risk,
            motion_ok=ok,
        )
    )
    tape = dict(
        P=P,
        times=times,
        commands=forces,
        states=states,
        observed=obs,
        peaks=peaks,
        pilot=pilot,
        slopes=s,
        bit=signal,
        targets=target,
        estimate=corr,
        errors=noise * E[: len(times)],
    )
    frame["all_pairs"] = pair

    tape["edges"] = edges
    return frame, tape
