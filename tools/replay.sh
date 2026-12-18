#!/usr/bin/env bash
# Keep the original tree read-only. Numerical results go to a new, reported directory.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
unset PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 LC_ALL=C.UTF-8
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 MPLBACKEND=Agg
root=$PWD
usage() {
  cat >&2 <<'USAGE'
Usage: bash tools/replay.sh orders|dwell
       bash tools/replay.sh inertial|universal [full]
       bash tools/replay.sh motion [verify|chain]
       bash tools/replay.sh motion base|network|latency|roundtrip|causal|topology|pressure [--data DIR]
       bash tools/replay.sh relay [verify.sh options]
       bash tools/replay.sh networks [--quick|--full|--numeric|--regenerate]
USAGE
  exit 2
}
project=${1:-}
case "$project" in
  relay|networks)
    shift
    if [[ $project == networks && $# -eq 0 ]]; then set -- --full; fi
    exec bash "$project/verify.sh" "$@" ;;
  orders|dwell) [[ $# == 1 ]] || usage ;;
  inertial|universal) [[ $# == 1 || ( $# == 2 && $2 == full ) ]] || usage ;;
  motion)
    study=${2:-verify}
    args=()
    case "$study" in
      verify)
        (( $# <= 2 )) || usage
        bash tools/check.sh motion pressure
        exec bash tools/check.sh motion chain ;;
      chain) (( $# <= 2 )) || usage ;;
      base|network|latency|roundtrip|causal|topology|pressure)
        if [[ $# == 4 && $3 == --data ]]; then
          args=(--data "$(cd -- "$4" && pwd -P)")
          python3 tools/datasets.py verify "$study" "${args[1]}"
        elif [[ $# != 2 ]]; then usage; fi ;;
      *) usage ;;
    esac ;;
  *) usage ;;
esac
mkdir -p replay
base=$(mktemp -d "$root/replay/$project-XXXXXXXX")
echo "Working copy: $base"
tar -C "$project" --exclude=.venv --exclude=.lake --exclude=replay --exclude=__pycache__ -cf - . | tar -C "$base" -xf -
cd "$base"
case "$project" in
  inertial)
    if [[ ${2:-} == full ]]; then bash reproduce.sh --numeric
    else python3 -m unittest -v; fi ;;
  universal)
    if [[ ${2:-} == full ]]; then bash run.sh experiments
    else bash run.sh test; fi ;;
  orders)
    python3 -m src.check_optimal 27 > reproduced.csv
    diff -u "$root/orders/results/optimal.csv" reproduced.csv ;;
  motion)
    if [[ $study == chain ]]; then
      cd chain
      bash "$root/tools/check.sh" motion chain
      python3 tests/rational.py
      PYTHONPATH=src python3 tests/orders.py
      python3 src/identities.py > logs/identities.txt
      python3 src/middle.py > logs/middle.txt
      mv data input-data
      python3 src/replay.py
      python3 src/grid.py
      for name in parameters replays grid; do
        gzip -cd "data/$name.csv.gz" > "$base/$name.new"
        gzip -cd "$root/motion/chain/data/$name.csv.gz" | cmp "$base/$name.new" -
        rm -- "$base/$name.new"
      done
      python3 tests/summary.py > results/counts.csv
      cmp results/counts.csv "$root/motion/chain/results/counts.csv"
    else
      if [[ $study != base ]]; then cd "$study"; fi
      mv results reference-results
      mv figures reference-figures
      bash rerun.sh
      python3 "$root/tools/compare_motion.py" "$study" "$PWD/results" "${args[@]}"
    fi ;;
  dwell)
    bash restore_check.sh --replay
    python3 compare_replay.py replay/run-* ;;
esac
echo "Replay finished: $base"
