#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
mkdir -p logs results figures
sha256sum --check logs/before.sha256
python ../tests/first_hold.py >logs/first_hold.txt
python -u src/dev.py >logs/dev.txt
python -u src/batch.py >logs/batch.txt
python tests/certify.py >logs/certificate.txt
python tests/cumulative.py >logs/cumulative.txt
python tests/twins.py >logs/twins.txt
python tests/minimax.py >logs/minimax.txt
python -u src/certified.py >logs/verified.txt
python tests/extreme.py >logs/extreme.txt
python -u tests/orientation.py >logs/orientation.txt
python tests/rotated.py >logs/rotated.txt
python tests/primal.py >logs/primal.txt
python src/design.py >logs/design.txt
python src/design_plot.py
python tests/check.py >logs/check.txt
python tests/ablate.py >logs/ablation.txt
python src/report.py >logs/stats.txt
tail -1 logs/batch.txt
cat logs/minimax.txt
cat logs/check.txt
