#!/usr/bin/env bash
# All recomputations are isolated. No network, package install, or SAT solver.
set -euo pipefail
usage() {
  echo 'Usage: bash verify.sh [--quick | --raw] [--lean] [--lrat DIR]' >&2
  echo 'Optional environment: PYTHON, CXX, ZIG, JOBS, LEAN, LEAN_PATH' >&2
}
mode=full
formal=0
lr=''
while (($#)); do
  case "$1" in
    --quick|--raw) [[ "$mode" == full ]] || { usage; exit 2; }; mode="$1" ;;
    --lean) formal=1 ;;
    --lrat)
      (($# >= 2)) || { usage; exit 2; }
      lr=$(cd -- "$2" && pwd -P)
      shift ;;
    -h|--help) usage; exit 0 ;;
    *) usage; exit 2 ;;
  esac
  shift
done
cd -- "$(dirname -- "$0")"
unset PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
"$py" -c 'import sys; print(sys.version); sys.exit(sys.version_info < (3, 10))'
"$py" region.py --verify
"$py" orbits.py results/five_raw.txt
"$py" simulate.py --bounds > "$work/bounds.csv"
cut -d, -f1-9 results/simulation.csv > "$work/recorded.csv"
cmp "$work/bounds.csv" "$work/recorded.csv"
if [[ "$mode" == --quick ]]; then
  "$py" checks.py
  echo 'Quick checks passed. Enumeration and proof replay were skipped.'
else
  if [[ -n "${CXX:-}" ]]; then
    compiler=("$CXX")
  elif [[ -n "${ZIG:-}" ]]; then
    compiler=("$ZIG" c++)
  elif command -v c++ >/dev/null; then
    compiler=(c++)
  elif command -v g++ >/dev/null; then
    compiler=(g++)
  elif command -v clang++ >/dev/null; then
    compiler=(clang++)
  elif command -v zig >/dev/null; then
    compiler=(zig c++)
  else
    echo 'Full replay needs a C++17 compiler. Set CXX or ZIG to the executable.' >&2
    exit 2
  fi
  echo "Compiling the three checkers with ${compiler[*]}"
  for src in rup lower cuts; do
    "${compiler[@]}" -std=c++17 -O3 -Wall -Wextra -Wpedantic "$src.cpp" -o "$work/$src"
  done
  "$py" checks.py --checker "$work/rup"
  echo 'Enumerating short paths and the terminal grids'
  "$work/lower" > "$work/lower.csv"
  cmp "$work/lower.csv" results/lower.csv
  "$work/cuts" --list > "$work/cuts.csv" 2> "$work/five.txt"
  cmp "$work/cuts.csv" results/cuts.csv
  cmp "$work/five.txt" results/five.txt
  if [[ "$mode" == --raw ]]; then
    echo 'Enumerating every normalized order without symmetry reduction'
    "$work/cuts" --raw-list > "$work/raw.csv" 2> "$work/raw.txt"
    cmp "$work/raw.csv" results/cuts_raw.csv
    cmp "$work/raw.txt" results/five_raw.txt
    "$py" orbits.py "$work/raw.txt"
  fi
  "$py" boxes.py
  "$py" families.py > "$work/cover.csv"
  cmp "$work/cover.csv" results/cover.csv
  echo 'Evaluating every clause in 35 satisfiable tests'
  "$py" positive.py > "$work/positive.csv"
  cmp "$work/positive.csv" results/positive.csv
  echo 'Rebuilding 141 formulas and replaying 626767 reverse unit propagation steps'
  "$py" proofs.py --checker "$work/rup" --jobs "${JOBS:-3}" > "$work/proofs.csv"
  cmp "$work/proofs.csv" results/proofs.csv
  echo 'Checking the physical controllers on exact rational trajectories'
  "$py" simulate.py > "$work/simulation.csv"
  cmp "$work/simulation.csv" results/simulation.csv
  echo 'Full offline checks passed.'
fi
if [[ -n "$lr" ]]; then
  echo 'Checking the optional positive-hint LRAT traces'
  "$py" lrat.py --folder "$lr" > "$work/lrat.txt"
  { echo 'case,derivations,unit_hints'; tr ' ' ',' < "$work/lrat.txt"; } > "$work/lrat.csv"
  cmp "$work/lrat.csv" results/lrat.csv
  echo 'LRAT traces passed.'
fi
if ((formal)); then
  echo 'Checking Lean lemmas'
  for src in Transfer Projection Alternation Envelope Capacity; do
    "${LEAN:-lean}" "$src.lean" | tee "$work/$src.log"
    if grep -E 'sorryAx|declaration uses .sorry.|error:' "$work/$src.log"; then exit 1; fi
  done
  echo 'Lean checks passed.'
fi
