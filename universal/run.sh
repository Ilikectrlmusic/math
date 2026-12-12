#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p data results figures logs/replay
if [[ -n "${PYTHONOPTIMIZE:-}" && "$PYTHONOPTIMIZE" != 0 ]];then echo "Python assertions must be enabled"; exit 2;fi
run_stage() {
  local module="$1"
  local start=$SECONDS
  echo "Running $module"
  python -u -m "$module" 2>&1 | tee "logs/replay/$module.txt"
  echo "$module $((SECONDS-start))" >> logs/replay/time.txt
}
case "${1:-experiments}" in
  test)
    run_stage tests.check
    run_stage tests.extra
    ;;
  paper)
    python evidence/catalog.py
    run_stage src.figures
    bash paper/build.sh 2>&1 | tee logs/replay/typeset.txt
    ;;
  experiments|all)
    : > logs/replay/time.txt
    { python --version; c++ --version | head -1; python - <<'PY'
import sys,platform,importlib.metadata as md
print(platform.machine(),platform.system(),platform.release())
print(sys.implementation.name,'debug checks',__debug__)
for name in ['numpy','pandas','scipy','matplotlib','sympy','mpmath']:
    print(name,md.version(name))
PY
    } | tee logs/replay/environment.txt
    for module in phase_graph oracle vector bracket positive extended finite_game unordered statistics figures;do
       run_stage "src.$module"
    done
    bash run.sh test
    if [[ "${1:-experiments}" == all ]];then
       python evidence/catalog.py
       bash paper/build.sh 2>&1 | tee logs/replay/typeset.txt
    fi
    ;;
  *) echo 'Usage: bash run.sh [experiments | all | test | paper]'; exit 2 ;;
esac
