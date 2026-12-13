#!/usr/bin/env bash
# From inside motion/. Offline. Running here regenerates the result files in place.
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH="$PWD/src"
mkdir -p logs results figures
step() {
    local label="$1"
    shift
    python -u "$@" 2>&1 | tee "logs/$label.txt"
}
if [[ "$#" -eq 0 || "$1" == "full" ]]; then
    step prices src/prices.py
    for name in trials refine correct probes unknown balanced; do step "$name" "src/$name.py"; done
    step independent tests/second_solver.py
    for label in paired clipped deadband holdout stress; do step "$label" src/run_common.py "$label"; done
    step budget src/budget.py
elif [[ "$1" == "new" ]]; then
    step prices src/prices.py
    for label in holdout stress; do step "$label" src/run_common.py "$label"; done
    step budget src/budget.py
elif [[ "$1" != "check" ]]; then
    echo 'Use full, new, or check.'
    exit 1
fi
step checks tests/limits.py
step first_hold tests/first_hold.py
step summary src/summary.py
