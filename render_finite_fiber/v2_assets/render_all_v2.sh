#!/usr/bin/env bash
set -euo pipefail
cd /run/media/julian/ML4/riemann/render_finite_fiber
PY=/run/media/julian/ML4/riemann/venv/bin/python
for n in 1 2 3 4 5 6; do
  echo "=== ACT $n START $(date +%H:%M:%S) ==="
  $PY render_finite_fiber_proto.py --act $n --4k --full --nvenc --qp 24 \
    --json-fez pt_qpu_nonmarkovian_089_raw_fez.json \
    --json-kingston pt_qpu_nonmarkovian_089_raw_kingston.json \
    --ass hud_act${n}.ass \
    --out v2_acts/finite_fiber_v2_act${n}_4k60_10bit.mp4 > logs/v2_render_act${n}.log 2>&1
  echo "=== ACT $n DONE $(date +%H:%M:%S) ==="
done
echo "ALL_DONE"
