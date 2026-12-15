"""Paired runs. All inputs, commanded and observed states are saved per job."""

from plant import run, np, pd, Path
import json, sys
from time import perf_counter
from scipy.stats import t


def jobs():
    for w in [3, 4, 5]:
        for N in [3, 8]:
            for seed in (2741, 2749, 2767):
                for source in ["bit", "silent", "matched", "common", "low", "high"]:
                    yield dict(w=w, N=N, seed=seed, source=source, series="paired")
    for w in [3, 4, 5]:
        base = dict(w=w, N=8, seed=2741, source="bit")
        for bits in (8, 10, 12, 14, 16, 18):
            yield dict(**base, bits=bits, series="grid")
            yield dict(**base, bits=bits, series="grid", guard=True, kick=0.01)
        for noise in (1e-15, 1e-13, 1e-12, 1e-11):
            yield dict(**base, noise=noise, bits=14, series="noise")
            yield dict(
                **base, noise=noise, bits=14, series="noise", guard=True, kick=0.01
            )
        for n in (1, 16):
            yield dict(**base, sub=n, series="step")
        yield dict(**base, scale=1.0001, series="over")
    # Keep the exploratory exception at zero for traceability.
    for w in (3, 4, 5):
        for i in (8, 10, 12, 14, 16, 18):
            yield dict(
                w=w,
                N=8,
                seed=2741,
                source="bit",
                bits=i,
                exploratory=True,
                series="pilot",
            )


def main():
    import inspect

    frames = []
    manifest = []
    path = Path("results/tapes")
    path.mkdir(parents=True, exist_ok=True)
    for j, opts in enumerate(jobs()):
        series = opts.pop("series")
        params = inspect.signature(run).bind(**opts)
        params.apply_defaults()
        a = perf_counter()
        frame, tape = run(**params.arguments)
        elapsed = perf_counter() - a
        label = "j%03d" % j
        np.savez_compressed(path / (label + ".npz"), **tape)
        meta = dict(job=label, series=series, **params.arguments)
        manifest.append(meta)
        frames.append(frame.assign(**meta))
        print(
            label,
            *[meta[k] for k in ("source", "w", "N", "seed")],
            len(frame),
            frame.peak.max(),
            np.sum(~frame.motion_ok),
            round(elapsed, 4),
            flush=True
        )
    Path("results/jobs.json").write_text(json.dumps(manifest, indent=2) + "\n")
    df = pd.concat(frames, ignore_index=True)
    df.to_csv(
        "results/raw.csv.gz", index=False, compression={"method": "gzip", "mtime": 0}
    )
    df["L"] = df.w**2 + 1
    df["H"] = df.h / 1e-5
    df["relative"] = df.H * 4 * df.w**2 / (df.w**2 + 2 * df.w - 1) - 1

    def report(df, groups, name):
        a = df.groupby(groups).agg(
            n=("peak", "size"),
            fail=("motion_ok", lambda col: (~col).sum()),
            H=("H", "first"),
            relative=("relative", "first"),
            worst=("peak", "max"),
            axis2=("init2", "max"),
            risk=("risk", "max"),
            torque=("torque", "max"),
            work=("work", "mean"),
            avg=("peak", "mean"),
            sd=("peak", "std"),
            peak_all=("all_pairs", "max"),
        )
        a.to_csv("results/" + name + ".csv")

    main = df[df.series == "paired"]
    report(main, ["L", "N", "source"], "summary")
    report(main, ["L", "N", "source", "kind"], "scenes")
    report(
        df,
        ["job", "series", "source", "L", "N", "seed", "noise", "bits", "sub", "guard"],
        "byjob",
    )
    print(len(df), len(manifest))


if __name__ == "__main__":
    main()
