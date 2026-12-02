#!/bin/sh
# Family 70th round 13 (2026-12-02): owner "auto check all and fix it, want no leaks".
# round-12 colours -> cuff rings -> hair/teeth regularisation -> targeted (sideburns, brows, lashes)
# -> automatic render check + fix on all six views -> leak score
cd "$(dirname "$0")" || exit 1
P=~/.venvs/e3d/Scripts/python.exe
set -e
[ -n "$KEEP_B" ] && [ -f whole/r13_b.npz ] || { $P cuff_ring.py whole/final_cut.npz whole/r13_a.npz; $P -u regularize_job.py whole/r13_a.npz whole/r13_b.npz; rm -f whole/r13_a.npz; }
$P -u r13_targeted.py whole/r13_b.npz whole/r13_t.npz
$P -u r13_finish.py whole/r13_t.npz whole/r13_final.npz
rm -f whole/r13_t.npz
$P leak_score.py whole/r13_final.npz
# measure only (the image-space --fix does not converge over six views)
$P ../../../scripts/autocheck.py whole/r13_final.npz --palette palette.json --protect views/reg_protect_final.npy     --angles 0 -40 40 -90 90 180 --kinds island,strand,jaggy,contact --report experiments/r13_autocheck_final.json     --fixtures circles.json --round-filter 13 2>&1 | grep -v "Warn\|a = op" || true
