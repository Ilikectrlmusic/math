#!/usr/bin/env bash
# Run an existing numerical test in a fresh copy. Keep the output for inspection.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
unset PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 MPLBACKEND=Agg
case "${1:-}" in
  inertial|universal|orders|motion|dwell) project=$1 ;;
  *) echo 'Usage: bash tools/replay.sh {inertial|universal|orders|motion|dwell}' >&2; exit 2 ;;
esac
mkdir -p replay
base=$(mktemp -d "$PWD/replay/$project-XXXXXXXX")
echo "Working copy: $base"
tar -C "$project" --exclude=.venv --exclude=.lake --exclude=replay --exclude=__pycache__ -cf - . | tar -C "$base" -xf -
cd "$base"
case "$project" in
  inertial) python3 -m unittest -v ;;
  universal) bash run.sh test ;;
  orders) python3 -m src.check_optimal 27 > reproduced.csv; diff -u results/optimal.csv reproduced.csv ;;
  motion) bash pressure/rerun.sh verify; (cd chain && python3 tests/verify_finite.py) ;;
  dwell) bash restore_check.sh --replay ;;
esac
