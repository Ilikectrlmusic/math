from src.restart import *
from tempfile import TemporaryDirectory
from pathlib import Path
import ctypes as ct, subprocess


def schedule_many(x, pairs, g, s, mean, reduction=0, limit=1.5):
    """Call the linear-time-per-frame C++ implementation. Time per frame scales with block length."""
    n, T = x.shape
    arr = np.ascontiguousarray([[z.a, z.b, z.c] for z in pairs], dtype=np.float64)
    holds = np.ascontiguousarray([r for _, _, r in plan(T, s, mean)], dtype=np.int32)
    x = np.ascontiguousarray(x, dtype=np.int8)
    out = np.empty_like(x)
    with TemporaryDirectory() as d:
        dest = Path(d) / "guard.so"
        subprocess.run(
            [
                "c++",
                "-O3",
                "-std=c++17",
                "-fPIC",
                "-shared",
                "-ffp-contract=off",
                f"-DLOCAL={float(limit)}",
                str(Path(__file__).with_name("guard.cpp")),
                "-o",
                str(dest),
            ],
            check=True,
        )
        f = ct.CDLL(str(dest)).execute
        f.argtypes = [ct.c_int] * 4 + [
            ct.c_void_p,
            ct.c_double,
            ct.c_int,
            ct.c_void_p,
            ct.c_double,
            ct.c_int,
            ct.c_void_p,
            ct.c_void_p,
        ]
        assert (
            f(
                n,
                T,
                s,
                len(holds),
                holds.ctypes.data,
                float(mean),
                len(arr),
                arr.ctypes.data,
                g,
                reduction,
                x.ctypes.data,
                out.ctypes.data,
            )
            == 0
        )
    return out


def normstar(X, z):
    H = np.array([[1, 1 / (2 * z.C)], [z.t, -z.t / (2 * z.C)]])
    return np.linalg.norm(np.linalg.inv(H) @ X @ H, ord=1, axis=(-2, -1))


def validate(x, y, pairs, g, s, mean, vote=False, limit=1.5, legacy=False):
    """Replay the actual words, testing all required suffixes and subwindows after the decisions."""
    n, T = x.shape
    flags = np.diff(y, axis=1, prepend=0) != 0
    maxi = np.zeros(3)
    for z in pairs:
        matrices = np.stack((z.A, z.A[:, ::-1])) / g
        for t, _, r in plan(T, s, mean):
            if t + s + r > T:
                break
            stop = t + s - int(vote)
            assert np.array_equal(x[:, t:stop], y[:, t:stop])
            f = flags[:, t : t + s + r].astype(int)
            D = np.broadcast_to(np.eye(2), (n, s + r, 2, 2)).copy()
            for i in range(s + r):
                D[:, : i + 1] = matrices[f[:, i], None] @ D[:, : i + 1]
                if i >= s:
                    Z = D[:, s : i + 1]
                    maxi[0] = max(
                        maxi[0],
                        norm2(Z).max() / (limit * z.C),
                        norm2(z.P @ Z).max() / (limit * z.C),
                    )
            maxi[1] = max(
                maxi[1],
                np.max(
                    normstar(D[:, 0], z)
                    if legacy
                    else np.trace(z.P @ D[:, 0], axis1=-2, axis2=-1)
                )
                / (z.m / g) ** (r - float(mean)),
            )
            maxi[2] = max(maxi[2], np.max(norm2(D[:, :s])) / (z.C * (g / z.m) ** 2))
    return maxi


def norm2(X):
    a, b, c, d = X[..., 0, 0], X[..., 0, 1], X[..., 1, 0], X[..., 1, 1]
    return 0.5 * (np.hypot(a + d, b - c) + np.hypot(a - d, b + c))


def prefix(x, pairs, g):
    """Strong baseline with fixed-start guarantee only."""
    n, T = x.shape
    X = np.broadcast_to(np.eye(2), (n, len(pairs), 2, 2)).copy()
    modes = np.stack([[z.A, z.A.T] for z in pairs]) / g
    P = np.stack([[z.P, z.P.T] for z in pairs])
    C = np.array([z.C for z in pairs])
    y = np.empty_like(x)
    last = np.zeros(n, np.int8)
    for i in range(T):
        r = x[:, i]
        U = modes[:, r].transpose(1, 0, 2, 3) @ X
        W = P[:, r].transpose(1, 0, 2, 3) @ U
        ok = (np.maximum(norm2(U), norm2(W)) <= C * (1 + 1.0e-13)).all(axis=1)
        last = np.where(ok, r, last)
        y[:, i] = last
        X = modes[:, last].transpose(1, 0, 2, 3) @ X
    return y


def rolling(x, pairs, g, limit=1.5):
    n, T = x.shape
    x = np.ascontiguousarray(x, dtype=np.int8)
    arr = np.ascontiguousarray([[z.a, z.b, z.c] for z in pairs], dtype=np.float64)
    y = np.empty_like(x)
    with TemporaryDirectory() as d:
        dest = Path(d) / "guard.so"
        subprocess.run(
            [
                "c++",
                "-O3",
                "-std=c++17",
                "-fPIC",
                "-shared",
                "-ffp-contract=off",
                f"-DLOCAL={float(limit)}",
                str(Path(__file__).with_name("guard.cpp")),
                "-o",
                str(dest),
            ],
            check=True,
        )
        f = ct.CDLL(str(dest)).rolling
        f.argtypes = [ct.c_int] * 3 + [ct.c_void_p, ct.c_double, ct.c_void_p, ct.c_void_p]
        f.restype = None
        f(n, T, len(pairs), arr.ctypes.data, g, x.ctypes.data, y.ctypes.data)
    return y
