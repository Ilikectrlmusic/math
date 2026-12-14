"""Local isolated RK4 trials with actual velocities, coupled joints and packet rounding."""

from fractions import Fraction as F
from itertools import product
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from bits import Board, constants, local, dyadic
from hub import setup

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "latency" / "src"))
from joints import dyn
from longer import integrate

EPS = 1.0e-5
T = 0.001
SEED = 730531
RESET = 24


def samples(q, N, seed):
    # Same physical worlds and phase-indexed errors across controllers.
    rng = np.random.default_rng(seed)
    n = 2 * (1 << N) + 2 + 64
    k = rng.uniform(float(q), 1, (n, N))
    xi = rng.uniform(-1, 1, (n, N))
    d = rng.uniform(-0.3025, -0.2975, k.shape)
    B = rng.uniform(0.8, 1.2, k.shape)
    beta = rng.uniform(-0.002, 0.002, k.shape)
    label = np.array(["random"] * n, dtype="U12")
    for j in [0, 1]:
        label[j] = "initial"
        k[j, :2] = [1.0, float(q)][:: 1 - 2 * j]
        xi[j, :2] = [-1.0, 1.0][:: 1 - 2 * j]
    j = 2
    for silent in [False, True]:
        _, u, _ = constants(q, N, silent)
        a = [q * u + 1] * (N // 2) + [u - 1] * (N - N // 2)
        for gains in product([q, F(1)], repeat=N):
            label[j] = "local_face" if silent else "ordered_face"
            k[j] = gains
            xi[j] = [v * u - y for y, v in zip(a, gains)]
            j += 1
    assert np.max(abs(xi)) <= 1
    P = np.stack(
        [1 / k + d * d / B, 1 / B, -d / B, xi / k - d * beta / B, beta / B], axis=-1
    )
    E = rng.uniform(-1, 1, (N + 13, n, N, 2))
    E[:, :j] = np.sign(E[:, :j])
    return label, P, E


def run(
    N,
    L,
    seed=SEED,
    source="ordered",
    ratio="shared",
    bits=26,
    noise=1.0e-18,
    gamma=2.0e-7,
    scale=0.999991,
    sub=4,
    kick=4.0e-6,
    lag=0.0,
):
    q = 1 / F(str(L))
    delayed = source in ("predict", "stale", "timed")
    star = source == "hub" or delayed
    if star:
        from run_hub import worlds

        label, P, E = worlds(q, N, seed)
    else:
        label, P, E = samples(q, N, seed)
    n = len(P)
    s0 = source == "local"
    if star:
        G, p = setup(q)
    else:
        G, p, C = constants(q, N, s0)
    pilot = float(p)
    duty = (
        1 / (2 + float((1 - q) * p))
        if star
        else 1 / (2 + float((1 - q) * constants(q, N, s0 and ratio == "own")[1]))
    )
    if delayed:
        assert L == 4 and 0 < lag < 0.16
        duty = (12 + 17 * lag) / (24 * (1 + lag) ** 2)
    h = EPS * duty * scale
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
            if star:
                span = abs(X[..., 2:] - X[:, :1, 2:]).max(1) / EPS
            peak = np.maximum(peak, span)
            width = np.maximum(width, np.ptp(X[..., :2], axis=1).max(1) / (2 * EPS * T))
            absolute = np.maximum(absolute, abs(X[..., 2:]).max((1, 2)) / T)
            position = np.maximum(position, abs(X[..., :2]).max((1, 2)) / T)
        now = end
        obs = X[..., 2:] + noise * E[len(trace)]
        trace.append((end, command.copy(), X.copy(), obs, peak.copy()))
        return obs

    # Estimate the first slopes locally; the public Board uses rounded versions.
    s = (advance(h / 2, U)[..., 0] / (h / 2)).clip(pilot / L - 1, pilot + 1)
    boards = None if s0 or star else [Board(q, row, bits, source) for row in s]
    initial = advance(h, U)[..., 0]
    at = initial.copy()
    duration = np.ones_like(s)
    ids = np.zeros((n, N), int)
    rr = np.arange(n)

    def applied(delta):
        rounded = float(dyadic(delta, bits))
        return (
            rounded if abs(rounded) >= kick else float(np.copysign(kick, float(delta)))
        )

    if s0:
        ids[:] = np.arange(N)
        U[..., 0] = pilot + np.array(
            [[applied(local(float(q), pilot, a)) for a in row] for row in s]
        )
    last = initial
    if star:
        ids[:] = np.arange(N)
        mid = (
            0.5 * (((s - 1) / pilot).clip(1 / L, 1) + ((s + 1) / pilot).clip(1 / L, 1))
            if pilot
            else (1 + 1 / L) / 2 + np.zeros_like(s)
        )

        def quant(d):
            v = np.rint(d * (1 << bits)) / (1 << bits)
            return np.where(abs(v) >= kick, v, np.copysign(kick, d))

        if delayed:
            wait = lag + gamma
            W = 40 * (1 + wait) / (12 + 17 * wait) if source == "predict" else 3.2
            U[:, 0, 0] = quant(-W * s[:, 0])
            first = advance(h * (1 + gamma), U)[..., 0]
            post = (first[:, 0] - initial[:, 0]) / (gamma * h)
            prediction = s[:, 0] + (1 if source == "stale" else 1 + wait) * post
            packet = np.rint(np.clip(prediction, -8, 8) * (1 << bits)) / (1 << bits)
            # No control change until delivery. The waiting sample serves only
            # as the local starting velocity of each leaf's long secant.
            on_arrival = advance(h * (1 + wait), U)[..., 0]
            U[:, 1:, 0] = quant(
                (packet[:, None] - (2 if source == "stale" else 2 + wait) * s[:, 1:])
                / mid[:, 1:]
            )
            at[:, 1:] = on_arrival[:, 1:]
            duration[:, 0] = 1 + wait
        else:
            U[:, 0, 0] = pilot + quant(((1 + 1 / L) * pilot - 2 * s[:, 0]) / mid[:, 0])
            first = advance(h * (1 + gamma), U)[..., 0]
            prediction = s[:, 0] + (first[:, 0] - initial[:, 0]) / (gamma * h)
            packet = np.rint(np.clip(prediction, -8, 8) * (1 << bits)) / (1 << bits)
            U[:, 1:, 0] = pilot + quant((packet[:, None] - 2 * s[:, 1:]) / mid[:, 1:])
            at[:, 1:] = first[:, 1:]
            duration[:, 0] = 1 + gamma
    for j in range(0 if star else N):
        if not s0:
            actions = [b.move() for b in boards]
            ids[:, j] = [r[0] for r in actions]
            idx = (rr, ids[:, j])
            at[idx] = last[idx]
            duration[idx] = 1 + (N - 1 - j) * gamma
            U[..., 0][idx] = pilot + np.array([applied(r[1]) for r in actions])
        if j + 1 < N:
            cur = advance(h * (1 + (j + 1) * gamma), U)[..., 0]
            if not s0:
                response = (cur[idx] - last[idx]) / (gamma * h)
                for b, a in zip(boards, response):
                    b.reveal(a, nominal=source == "nominal")
            last = cur
    end = 2 + (1 if star else N - 1) * gamma + lag
    if s0:
        duration.fill(1 + (N - 1) * gamma)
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
    if star:
        frame["all_pairs"] = pair
        tape["packet"] = packet
    return frame, tape
