#!/usr/bin/env bash
# F1 queue: one Orca slice at a time (each step waits for the previous).
cd "$(dirname "$0")/../../.."
F=projects/couple_gown_sherwani/f1
echo "start $(date +%T)"
bash $F/regate.sh $F/xfer_d800/parts130 projects/couple_gown_sherwani/models/parts_f1_d800c d800c > $F/regate_d800c.log 2>&1; echo "d800c $(date +%T)"
for a in b1 b0 b2; do bash $F/run_xfer.sh $a > $F/xfer_$a.log 2>&1; echo "xfer $a $(date +%T)"; done
for a in b0 b1; do LOCKS=0 bash $F/run_fast.sh $a fast > $F/fast_$a.log 2>&1; echo "fast $a $(date +%T)"; done
LOCKS=0 bash $F/run_fast.sh p2400 fast --no-gate > $F/fast_p2400.log 2>&1; echo "fast p2400 $(date +%T)"
echo "done $(date +%T)"
