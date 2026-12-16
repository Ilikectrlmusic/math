"""Reconstruct the continuum example. No floating-point comparisons in the certificate."""

from src.enclose import *
import csv, json
from pathlib import Path


def run():
    for folder in ("data", "results"):
        Path(folder).mkdir(exist_ok=True)
    # Witnesses are candidates only. Enclosure and coverage establish the claims.
    cq = F(".38716174")
    cr = F(".40483727")
    best = enclose(polys(cq, cq))["q"].v.hi
    largest = enclose(polys(cr, cr))["R"].v.lo
    cells = []

    def visit(l, r, p, j):
        nonlocal best, largest
        left, right, c = split(p)
        m = (l + r) / 2
        ok = False
        if j >= 5:
            try:
                a, qhi, rlo = tightened(l, r, p, c)
                best = min(best, qhi)
                largest = max(largest, rlo)
                near = a["q"].lo <= best or a["R"].hi >= largest
                ok = (
                    a["D"].lo > S
                    and a["R"].lo > a["m"].hi
                    and a["lam"].hi * 4 * a["C"].hi < S * S
                    and (not near or r - l < F("1e-9"))
                )
                # Refine the neighborhood of the service bottleneck for finite-block designs.
                if (a["q"].lo - best) * 100000 < S and r - l > F("0.00002"):
                    ok = False
            except AssertionError:
                pass
        if ok:
            cells.append((l, r, a))
            return
        assert j < 37
        visit(l, m, left, j + 1)
        visit(m, r, right, j + 1)

    visit(LO, HI, polys(LO, HI), 0)
    low = lowcells()
    with open("data/low.csv", "w") as f:
        w = csv.writer(f)
        w.writerow(["l", "r", "depth", "norm_hi"])
        w.writerows(low)

    def bd(z):
        return [z.lo, z.hi]

    with open("data/high.csv", "w") as fo:
        w = csv.writer(fo)
        w.writerow(["l", "r"] + [k + q for k in cells[0][2] for q in ("_lo", "_hi")])
        for l, r, a in cells:
            w.writerow([str(l), str(r)] + [v for t in a.values() for v in bd(t)])
    active = [c for c in cells if c[2]["q"].lo <= best]
    burst = [c for c in cells if c[2]["R"].hi >= largest]

    def hull(z):
        return Box(min(x.lo for x in z), max(x.hi for x in z))

    def key(z, i):
        return hull([c[2][i] for c in z])

    def region(z):
        return [str(z[0][0]), str(z[-1][1])]

    q = Box(key(active, "q").lo, best)
    R = Box(largest, key(burst, "R").hi)
    assert active[-1][1] < burst[0][0] and burst[-1][1] < F(".414")
    assert q.hi * 9 < S
    c = q * div(lg(key(active, "D")), key(active, "h"))
    gain_det = polynomial(X, F("2.3"), F("2.3"))[1][0]
    assert gain_det.lo > S
    constants = dict(
        theta=q,
        Rmax=R,
        logD=lg(key(active, "D")),
        c=c,
        kappaK=c * (lg(R) - lg(box(G))),
        kappaGain=c * lg(R),
        large_det=gain_det,
        C=key(cells, "C"),
        m=key(cells, "m"),
        margin=key(cells, "margin"),
        lam=key(cells, "lam"),
        tau=key(cells, "tau"),
    )
    summary = dict(
        scale=S,
        high=len(cells),
        low=len(low),
        low_bound=max(z[3] for z in low),
        active=region(active),
        burst=region(burst),
        **{k: bd(v) for k, v in constants.items()},
    )
    cfg = json.loads(Path("configs/experiment.json").read_text())
    calendar = []
    for s in cfg["s_grid"]:

        def design(a):
            # positive extras work for either parity
            t = a["q"]
            lam = a["lam"]
            tau = a["tau"]
            d = a["D"]
            cost = d + (d - 1) * power(tau, s)
            return (s * (div(box(1), t) - 1) + div(lg(cost), a["rho"])).hi

        A = max(design(c[2]) for c in cells)
        den = 1 << 26
        r = F((A * den + S - 1) // S, den)
        assert 2 * (r // 2) >= 8 * s
        C = key(cells, "C")
        logK = 3 * lg(C) + lg(box(2)) + 4 * key(cells, "rho") + s * (lg(R) - lg(box(G)))
        calendar.append(
            dict(s=s, r=str(r), mean=float(r), free=s / (s + float(r)), logK_upper=logK.hi / S)
        )
    with open("results/band_design.csv", "w") as f:
        w = csv.DictWriter(f, fieldnames=calendar[0].keys())
        w.writeheader()
        w.writerows(calendar)
    Path("results/certified.json").write_text(json.dumps(summary, indent=2))
    print(len(cells), len(low), max(y[3] for y in low) / S)
    for k, v in constants.items():
        print(k, *[x / S for x in bd(v)])
    for u in (active, burst):
        print([float(F(z)) for z in region(u)])


if __name__ == "__main__":
    run()
