"""Paired runs. All inputs, commanded and observed states are saved per job."""

from plant import run, np, pd, Path
import json, sys
from time import perf_counter
from scipy.stats import t


def jobs():
    for k, extra, L in ((3, 0, 4), (3, 3, 4), (4, 0, 4), (4, 3, 4), (5, 0, 5)):
        for seed in (23061, 23063, 23069):
            for source in ["tree", "silent", "matched", "greedy"] + (
                ["one_root"] if k % 2 else []
            ):
                yield dict(
                    k=k, extra=extra, L=L, seed=seed, source=source, series="paired"
                )
    k, extra, L = 3, 3, 4
    for changes in [
        dict(sub=2),
        dict(sub=16),
        dict(bits=12),
        dict(bits=8),
        dict(noise=1.0e-15),
        dict(noise=1.0e-13),
        dict(gamma=1.0e-4),
        dict(scale=1.0002),
        dict(noise=1e-15, gamma=1e-5, scale=0.9995),
        dict(noise=1e-13, gamma=2e-4, scale=0.99, kick=0.001),
    ]:
        yield dict(
            k=k, extra=extra, L=L, seed=23061, source="tree", series="stress", **changes
        )

    # Keep phase-one IDs stable. Repeat all primary data on the refined policy.
    for k, extra, L in ((3, 0, 4), (3, 3, 4), (4, 0, 4), (4, 3, 4), (5, 0, 5)):
        for seed in (23061, 23063, 23069):
            yield dict(
                k=k, extra=extra, L=L, seed=seed, source="adaptive", series="paired"
            )
    for changes in [
        dict(sub=16),
        dict(bits=12),
        dict(bits=8),
        dict(noise=1e-15),
        dict(noise=1e-13),
        dict(noise=1e-15, gamma=1e-5, scale=0.9995),
        dict(noise=1e-13, gamma=2e-4, scale=0.99, kick=0.001),
    ]:
        yield dict(
            k=3, extra=3, L=4, seed=23061, source="adaptive", series="stress", **changes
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
            *[meta[k] for k in ("source", "k", "extra", "seed")],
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
    group = ["k", "extra", "L", "source"]
    paired = df[df.series == "paired"]

    def agg(groups):
        return groups.agg(
            n=("peak", "size"),
            failures=("motion_ok", lambda col: (~col).sum()),
            peak=("peak", "max"),
            axis2=("init2", "max"),
            all_pairs=("all_pairs", "max"),
            max_ratio=("risk", "max"),
            torque=("torque", "max"),
            work=("work", "mean"),
            max_error=("error", "max"),
        ).reset_index()

    summary = agg(paired.groupby(group))
    summary.to_csv("results/paired.csv", index=False)
    agg(df[df.series == "stress"].groupby("job")).merge(
        pd.DataFrame(manifest), on="job"
    ).to_csv("results/stress.csv", index=False)
    agg(paired.groupby(group + ["kind"])).to_csv("results/strata.csv", index=False)
    random = paired[paired.kind == "random"]
    rows = []
    for key, grp in random.groupby(group[:3]):
        for col in ["peak", "work"]:
            pivot = grp.pivot(index=["seed", "sample"], columns="source", values=col)
            for name in pivot.columns:
                if name == "adaptive":
                    continue
                delta = pivot.adaptive - pivot[name]
                mean = delta.mean()
                sd = delta.std()
                h = t.ppf(0.975, len(delta) - 1) * sd / len(delta) ** 0.5
                rows.append((*key, name, col, len(delta), mean, sd, mean - h, mean + h))
    pd.DataFrame(
        rows,
        columns=group[:3]
        + ["reference", "metric", "pairs", "adaptive_minus_ref", "sd", "lo95", "hi95"],
    ).to_csv("results/contrasts.csv", index=False)
    print("trajectory count", len(df))
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
