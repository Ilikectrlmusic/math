#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export PYTHONHASHSEED=0 MPLBACKEND=Agg
mkdir -p data results figures logs paper/tables
do_run() {
    local tag=$1
    shift
    echo "Running $tag"
    "$@" 2>&1 | tee "logs/$tag.txt"
}
do_run certify python -u -m experiments.certify
do_run curvature python -u -m experiments.curvature
do_run laws python -u -m experiments.laws
do_run memory python -u -m experiments.memory
do_run network python -u -m experiments.network
do_run benchmark python -u -m experiments.benchmark
do_run stress python -u -m experiments.stress
do_run lag python -u -m experiments.lag
do_run tests python -m unittest -v
if [[ "$*" == *--archive* ]]; then
    for rev in v1 v2; do
        mkdir -p "archive/$rev/logs"
        python -u -m experiments.network "--$rev" 2>&1 | tee "archive/$rev/logs/network.txt"
    done
fi
if [[ "$*" != *--numeric* ]]; then
    do_run plots python -u -m experiments.plots
fi
if [[ "$*" == *--pdf* ]]; then bash paper/build.sh; fi
