#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
lean --version | grep -F "Lean (version 4.19.0,"
lake build Orders
record=$(mktemp)
trap 'rm -f "$record"' EXIT
lake env lean Orders.lean | tee "$record"
for theorem in count_bound separation_iff coverage_iff maximum InfiniteOrders.closure_iff InfiniteOrders.product_density InfiniteOrders.wellorder_density InfiniteOrders.infinite_separation FiniteOrders.count FiniteOrders.maximum FiniteOrders.separation_iff FiniteOrders.coverage_iff; do
    grep -Fqx "'Profiles.${theorem}' depends on axioms: [propext, Classical.choice, Quot.sound]" "$record"
done
