#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
if [[ -n "${PYTHONOPTIMIZE:-}" ]]; then echo 'Run with Python assertions enabled'; exit 2; fi
mkdir -p results/tapes logs figures
sha256sum -c logs/dependencies.sha256
if [[ "${1:-}" == "verify" ]]; then
   python src/certify.py
   python tests/seven.py
   exit
fi
run_check() {
    local module="$1"
    local file="logs/$(basename "$module").txt"
    echo "$(date -u --iso-8601=seconds) $module"
    python -u "$module.py" >"$file" 2>&1 || { cat "$file"; return 1; }
    sed -i 's/[[:blank:]]*$//' "$file"
}
run_check tests/symbols
run_check tests/rounds
run_check src/optimum
run_check src/certify
run_check src/find_seven
run_check tests/seven
run_check tests/grid
run_check src/bench
run_check tests/audit
run_check src/figures
python - <<'PY'
from pathlib import Path
from zipfile import ZipFile
archives=sorted(Path("results/tapes").glob("j*.npz"))
assert len(archives)==195
for path in archives:
    with ZipFile(path) as z:assert z.testzip() is None
print('Archive integrity OK')
PY
echo "$(date -u --iso-8601=seconds) Complete"
