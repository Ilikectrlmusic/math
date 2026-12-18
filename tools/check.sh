#!/usr/bin/env bash
# Offline verification using Bash, GNU core utilities, diffutils and Python's standard library.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
unset PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
root=$PWD
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
usage() {
  echo 'Usage: bash tools/check.sh [all|relay|networks|dwell|orders|inertial|universal|motion [base|network|latency|roundtrip|causal|topology|pressure|chain]]' >&2
  exit 2
}
(( $# <= 2 )) || usage
[[ $# -lt 2 || $1 == motion ]] || usage
python3 --version
manifest() {
  (cd "$1" && sha256sum --quiet -c "$2")
  echo "$1: $2 OK"
}
check_motion() {
  local stage=$1
  case "$stage" in
    base)
      manifest motion MANIFEST.sha256
      mkdir -p "$work/base/results"
      cp motion/config.json "$work/base/"
      (cd "$work/base" && python3 "$root/motion/tests/first_hold.py" > report.txt)
      cmp motion/results/first_hold.json "$work/base/results/first_hold.json"
      python3 motion/paper/holdout.py > "$work/holdout.tex"
      cmp motion/paper/holdout.tex "$work/holdout.tex"
      echo 'First-hold rational intervals and paper table matched.' ;;
    network|latency|roundtrip|causal|topology|pressure|chain)
      manifest "motion/$stage" MANIFEST.sha256
      for list in before dependencies frozen; do
        if [[ -f motion/$stage/logs/$list.sha256 ]]; then
          manifest "motion/$stage" "logs/$list.sha256"
        fi
      done
      if [[ $stage == pressure ]]; then
        mkdir -p "$work/pressure/results"
        cp motion/pressure/results/{candidates.json,seven.json.gz} "$work/pressure/results/"
        (cd "$work/pressure" &&
          python3 "$root/motion/pressure/src/certify.py" > star.txt &&
          python3 "$root/motion/pressure/tests/seven.py" > seven.txt)
        for f in bounds.csv seven.csv; do cmp "$work/pressure/results/$f" "motion/pressure/results/$f"; done
        echo 'Star bounds and seven-vertex integer certificate matched.'
      elif [[ $stage == chain ]]; then
        (cd motion/chain &&
          python3 tests/verify_finite.py > "$work/f8.json" &&
          cmp logs/finite_check.txt "$work/f8.json" &&
          python3 tests/grid_check.py > "$work/grid.txt" &&
          cmp logs/grid_check.txt "$work/grid.txt" &&
          python3 tests/summary.py > "$work/counts.csv" &&
          cmp results/counts.csv "$work/counts.csv")
        echo 'Chain: both 32768-label checks and all paired counts matched.'
      fi ;;
    *) usage ;;
  esac
}
check() {
  local project=$1 stage
  case "$project" in
    all)
      sha256sum --quiet -c SHA256SUMS
      python3 tools/publications.py check
      python3 tools/links.py
      python3 tools/datasets.py list > "$work/datasets.txt"
      for project in orders universal inertial motion dwell networks relay; do check "$project"; done ;;
    orders) manifest orders CHECKSUMS.sha256; python3 orders/check.py
      python3 orders/src/profile_grid.py > "$work/profiles.svg"
      cmp orders/results/profiles.svg "$work/profiles.svg" ;;
    universal|inertial)
      manifest "$project" CHECKSUMS.sha256
      manifest "$project/deliverables" SHA256SUMS ;;
    motion)
      if [[ -n ${2:-} ]]; then check_motion "$2"
      else
        for stage in base network latency roundtrip causal topology pressure chain; do check_motion "$stage"; done
      fi ;;
    dwell) bash dwell/restore_check.sh ;;
    networks|relay)
      manifest "$project" CHECKSUMS.sha256
      if [[ $project == relay ]]; then
        python3 relay/exhibit.py > "$work/budgets.svg"
        cmp relay/budgets.svg "$work/budgets.svg"
      fi
      bash "$project/verify.sh" --quick ;;
    *) usage ;;
  esac
}
check "${1:-all}" "${2:-}"
echo 'Offline checks passed.'
