#!/usr/bin/env bash
# Offline verification of the reference data. Never replace tracked results.
set -euo pipefail
cd -- "$(dirname -- "$0")"
case "$#" in
  0) ;;
  1) [[ "$1" == "--replay" ]] || { echo 'Use bash restore_check.sh [--replay]' >&2; exit 2; };;
  *) exit 2;;
esac
unset PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export LC_ALL=C.UTF-8
sha256sum --quiet -c CHECKSUMS.sha256
echo 'All files listed in dwell/CHECKSUMS.sha256 are intact.'
PY=python3
"$PY" --version
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
"$PY" -m src.check --data data --out "$work/checked"
"$PY" - <<'PY'
import gzip, json
from pathlib import Path
for name, n in [('certificates',140),('timing',210),('soc',850),('star',306),('alphabet',112)]:
    with Path('data',name+'.jsonl').open() as f:
        assert sum(1 for row in f if json.loads(row))==n,name
for name, n in [('study_runs',35840),('stress_runs',73728),('study_nodes',322560)]:
    with gzip.open('data/'+name+'.csv.gz','rt',encoding='utf-8') as f:
        next(f)
        assert sum(1 for line in f)==n,name
for name in ['study','stress']:
    assert json.loads(Path('data',name+'_exceptions.json').read_text())==[]
print('Raw record counts and archived exception lists OK.')
PY
"$PY" - <<'PY' > "$work/example.txt"
from research_notes.rank_scratch.postest import test
test((2,4,3,4,4),True)
PY
cmp "$work/example.txt" logs/transfer_example.txt
echo 'Five-node counterexample matched the reference trace.'
"$PY" paper/exhibits.py > "$work/exhibits.tex"
cmp "$work/exhibits.tex" paper/exhibits.tex
echo 'Paper exhibits agree with the archived tables.'
if [[ "$#" == 0 ]]; then exit 0; fi
# The optional numerical replay always runs in a new copy, keeping the snapshot intact.
mkdir -p replay
dest=$(mktemp -d "$PWD/replay/run-XXXXXXXX")
echo "Replay output in $dest"
cp -R src baselines configs experiments "$dest/"
cd "$dest"
mkdir data logs results
for mod in src.design src.check src.timing src.symbolic experiments.finite experiments.star experiments.soc experiments.study experiments.stats experiments.stress; do
  echo "Running $mod"
  "$PY" -u -m "$mod" >"logs/$mod.txt" 2>&1 || { tail -25 "logs/$mod.txt"; exit 1; }
done
for name in certificates.jsonl timing.jsonl pentagon.json star.jsonl alphabet.jsonl; do
  cmp "data/$name" "../../data/$name"
done
echo 'Replay completed. Exact files agree.'
echo "Strict comparison command from dwell/: python3 compare_replay.py '$dest'"
