#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
mkdir -p logs results figures
sha256sum -c logs/dependencies.sha256
for task in tests/box tests/alphabet tests/late tests/late_bound tests/coupled src/joints tests/mp_joints tests/symmetry tests/schedule src/single src/arrival tests/erasure src/trial src/delay tests/check_all src/figures; do
  echo "Running ${task}..."
  name=${task##*/}
  if [[ "$name" == check_all ]]; then name=check; fi
  python -u "$task.py" > "logs/$name.txt" 2>&1 || { cat "logs/$name.txt"; exit 1; }
done
sed -i 's/[[:blank:]]*$// ' logs/arrival.txt logs/joints.txt
cat logs/check.txt
cat logs/late_bound.txt
