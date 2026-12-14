#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p logs figures results/traces
sha256sum -c logs/dependencies.sha256
run_stage() {
    local module="$1"
    local target="logs/${2:-$(basename "$module")}.txt"
    echo "Running $module"
    python -u "$module.py" >"$target" 2>&1 || { cat "$target"; return 1; }
    sed -i 's/[[:blank:]]*$//' "$target"
}
run_stage tests/corners
run_stage tests/unequal
run_stage tests/star
run_stage tests/certify
run_stage tests/board
run_stage src/limits
run_stage src/resolution
run_stage src/run_all plant
run_stage src/run_hub hub
run_stage src/run_delay delay
run_stage src/analyse
run_stage tests/audit
run_stage src/figures
echo "Done"
