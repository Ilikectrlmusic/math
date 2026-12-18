#!/usr/bin/env bash
# Replay in isolation so that no generator can overwrite the reference records.
set -euo pipefail
cd -- "$(dirname -- "$0")"
case "$*" in
  ''|--quick|--full|--numeric|--regenerate) mode=${1:---quick} ;;
  *) echo 'Usage: bash verify.sh [--quick | --full | --numeric | --regenerate]' >&2; exit 2 ;;
esac
py="${PYTHON:-python3}"
unset PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
"$py" -c 'import sys; print(sys.version); sys.exit(sys.version_info < (3, 10))'
original="$PWD/results"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$work/networks" "$work/dwell/src" "$work/motion"
cp -R src results "$work/networks/"
cp ../motion/config.json "$work/motion/"
cp ../dwell/src/{__init__,exact,simplex}.py "$work/dwell/src/"
cd "$work/networks"
match() {
  local name=$1
  echo "Checking $name"
  cmp "results/$name" "$original/$name"
}
generate() {
  local dest=$1
  shift
  "$py" -m "$@" > "results/$dest"
  match "$dest"
  tail -1 "results/$dest"
}
if [[ $mode == --quick || $mode == --full ]]; then
  "$py" -m src.check_chain
  match chain.csv
  generate lift.csv src.lift
  "$py" -m src.check_obstruction
  "$py" -m src.check_pentagon
  "$py" -m src.check_grid
  if [[ $mode == --quick ]]; then
    "$py" -m src.enumerate_order 5
    "$py" -m src.check_tree 4
    "$py" -m src.check_real 4
  else
    generate order.csv src.enumerate_order 8
    generate tree.csv src.check_tree 7
    generate real.csv src.check_real 6
  fi
  for file in five ring diamond; do match "$file.json"; done
elif [[ $mode == --numeric ]]; then
  generate refinement.csv src.check_arms
  "$py" -m src.arms > results/arms.csv
  match arms.csv
  generate refinement.csv src.check_arms
  "$py" - "$original/arms.npz" <<'PY'
import sys
import numpy as np
with np.load(sys.argv[1], allow_pickle=False) as a, np.load('results/arms.npz', allow_pickle=False) as b:
    assert set(a.files) == set(b.files)
    for name in a.files:
        np.testing.assert_array_equal(a[name], b[name])
    print(f"Checked {len(a.files)} arrays")
PY
else
  "$py" -m src.chain
  "$py" -m src.check_chain
  match chain.csv
  match chain.jsonl
  generate rates.csv src.rates
fi
echo "Network checks passed ($mode)."
