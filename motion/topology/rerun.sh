#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p logs figures results/{tapes,validation}
sha256sum -c logs/dependencies.sha256
sha256sum -c logs/frozen.sha256
run_check() {
    local module="$1"
    local file="logs/$(basename "$module").txt"
    echo "Running $module"
    python -u "$module.py" >"$file" 2>&1 || { cat "$file"; return 1; }
    sed -i 's/[[:blank:]]*$//' "$file"
}
run_check tests/symbols
run_check tests/depth
run_check tests/continuous
run_check tests/paths
run_check tests/messages
run_check tests/separation
run_check tests/pilots
run_check src/bench
run_check src/validate
run_check tests/audit
run_check src/figures
echo "Complete"
