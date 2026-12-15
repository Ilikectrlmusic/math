#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
mkdir -p results logs figures
sha256sum -c logs/dependencies.sha256
for name in tests/certificate tests/corners tests/teams tests/windows tests/three tests/cube tests/identity src/analysis src/run_all src/noise src/guard tests/replay src/figures; do
    echo "Running $name"
    log=$(basename "$name")
    if [[ "$log" == run_all ]]; then log=runs; fi
    python -u "$name.py" >"logs/$log.txt" 2>&1 || { cat "logs/$log.txt"; exit 1; }
    sed -i 's/[[:blank:]]*$//' "logs/$log.txt"
done
echo "Finished"
