"""Constrained edges on the nonlinear 2-DOF plant. Startup code for D2.
EL dynamics, integral estimator and reset/triangle harness from motion/causal.
"""

from fractions import Fraction as F
from pathlib import Path
from itertools import product
import sys
import numpy as np
import pandas as pd
from policy import pack, setup, box, launch, nx, tree_loss
from messages import minimize, action

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "latency" / "src"))
from joints import dyn
from longer import integrate

EPS = 1.0e-5
T = 0.001

RESET = 1


def graph(k, extra):
    t = nx.path_graph(k + 1)
    for j in range(extra):
        t.add_edge(1 if j % 2 == 0 else k - 1, k + 1 + j)
    assert nx.diameter(t) == k and k >= 3
    return t


def worlds(q, k, extra, seed):
    N = k + 1 + extra
    rng = np.random.default_rng(seed)
    # Endpoint choices on the hard diameter in D2. Include each pilot's hard face.
    cases = []
    for silent in (False, True):
        _, u, _ = setup(q, k, N, silent)
        a = [q * u + 1 if j <= (k // 2) else u - 1 for j in range(k + 1)]
        for gains in product((q, F(1)), repeat=k + 1):
            cases.append(
                (
                    "static_face" if silent else "tree_face",
                    gains,
                    [v * u - y for y, v in zip(a, gains)],
                )
            )
    for j in (0, 1):
        cases.append(("first", [1, q][:: 1 - 2 * j], [-1, 1][:: 1 - 2 * j]))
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
    k,
    extra,
    L,
    seed,
    source,
    sub=4,
    gamma=2.0e-7,
    noise=1.0e-18,
    scale=0.999991,
    kick=4.0e-6,
    bits=26,
):
    graph0 = graph(k, extra)
    N = len(graph0)
    plan = pack(graph0)
    layers = plan[3]
    edges = np.array(list(graph0.edges)).T
    q = F(1, L)
    label, P, E = worlds(q, k, extra, seed)
    n = len(P)
    s0 = source in ("silent", "matched")
    duty = setup(q, k, N, source == "silent")[0]
    _, p, z = setup(q, k, N, s0)
    pilot = float(p)
    quant = lambda x: np.rint(x * (2.0**bits)) / (2.0**bits)
    h = EPS * float(duty) * scale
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
    ids = np.zeros((n, N), int)
    rr = np.arange(n)
    published = quant(s).clip(pilot / L - 1, pilot + 1) if source == "adaptive" else s
    cells = [[box(float(q), pilot, float(z), a) for a in row] for row in published]
    if source == "adaptive":
        plans = [minimize(plan, b, 1 - tree_loss(float(q), k)) for b in cells]
    seen = [dict() for _ in rr]
    # A common clock, including dummy observation slots on silent runs.
    # Project responses, then round locally for transmission.
    # Only the rounded values are passed on (theory uses ideal broadcasts).
    for stage, layer in enumerate(layers):
        if s0:
            layer = list(range(N)) if stage == 0 else []
        factor = {}
        for i in layer:
            ids[:, i] = stage
            if source == "adaptive":
                delta = np.array(
                    [action(m, i, b[i], y) for m, b, y in zip(plans, cells, seen)]
                )
            else:
                delta = np.array(
                    [
                        launch(
                            plan, stage, i, float(q), b, y, "silent" if s0 else source
                        )
                        for b, y in zip(cells, seen)
                    ]
                )
            b, pv, r, W = np.asarray([row[i] for row in cells]).T
            force = quant(delta * W / r)
            U[:, i, 0] = pilot + np.where(
                abs(force) < kick, np.copysign(kick, force), force
            )
            factor[i] = (b, pv, r, W, delta)
            at[:, i] = initial[:, i]
            duration[:, i] = 1 + (len(layers) - 1 - stage) * gamma
        if stage < len(layers) - 1:
            initial2 = advance((1 + (stage + 0.5) * gamma) * h, U)[..., 0]
            for i in layer:
                b, pv, r, W, delta = factor[i]
                y = (
                    b
                    + ((initial2[:, i] - initial[:, i]) / (gamma * h / 2) - s[:, i]) / W
                )
                forecast = quant(
                    np.clip(
                        y,
                        b + np.minimum(pv * delta, delta),
                        b + np.maximum(pv * delta, delta),
                    )
                )
                if not s0:
                    for j in rr:
                        seen[j][i] = forecast[j]
            initial = advance((1 + (stage + 1) * gamma) * h, U)[..., 0]
    end = 2 + (len(layers) - 1) * gamma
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
                target = mag * vec - origin / (3 * dt)
                force = fit[..., 2] + (fit[..., :2] @ target[..., None])[..., 0]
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
            pilot=pilot,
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
        order=ids,
        estimate=corr,
        errors=noise * E[: len(times)],
    )
    frame["all_pairs"] = pair
    tape["packet"] = np.array([[row.get(i, np.nan) for i in range(N)] for row in seen])
    tape["edges"] = edges
    if source == "adaptive":
        tape["published"] = published
        tape["width"] = np.array([m[2] for m in plans])
    return frame, tape
