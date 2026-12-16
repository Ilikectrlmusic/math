#!/usr/bin/env bash
# Check the distributed files without modifying them.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
unset PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
python3 --version
for project in inertial universal; do
  (cd "$project/deliverables" && sha256sum --quiet -c SHA256SUMS)
  echo "$project: manuscript hashes OK"
done
(cd orders && sha256sum --quiet -c CHECKSUMS.sha256)
python3 orders/check.py
for project in motion motion/{network,latency,roundtrip,causal,topology,pressure,chain}; do
  (cd "$project" && sha256sum --quiet -c MANIFEST.sha256)
done
echo 'motion: reference files OK'
bash dwell/restore_check.sh
echo 'Offline checks passed.'
