#!/usr/bin/env bash
# [PART=Name-U1.3mf] [SOLES="why a foot may stay uneven"] [SHIP="none: why no ankles"] [FACES=R.json from qa/face_lines.py | "none: why"] print_chain.sh WORKDIR OUT.3mf TILT "Z:HEAD Z:HEAD" [extra set_support flags]  : painted part 3MF (WORKDIR/part.3mf, from export_paint.py or fig.py export) -> READY file:
# our template + tilt + pauses -> easy supports -> (WORKDIR/paint.py, optional: support blockers / infill boxes, IN OUT) -> tower in the BACK LEFT corner (TX/TY/TB = place and brim, TW = spool number that prints its whole outside wall) -> verify -> one slice -> plate map, line check, supports on the model.
set -e -o pipefail; cd "$(dirname "$0")/.."; P=${E3D_PY:-C:/Users/tejas/.venvs/e3d/Scripts/python.exe}; W=$1; OUT=$2; T=$3; PA=$4; shift 4; mkdir -p "$(dirname "$OUT")"
$P projects/family_70th_birthday/color/tools_ac/tilt_project.py ${PART:-$W/part.3mf} projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf $W/t1.3mf --tilt-x $T ${PA:+--pause $PA} | tail -3
$P projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py $W/t1.3mf $W/t2.3mf "$@" | tail -1
if [ -f $W/paint.py ]; then $P $W/paint.py $W/t2.3mf $W/t3.3mf; else cp $W/t2.3mf $W/t3.3mf; fi
$P scripts/set_tower_back.py $W/t3.3mf $OUT --x ${TX:-28} --y ${TY:-188} --brim ${TB:-10} ${TW:+--wall $TW}
$P scripts/verify_3mf.py $OUT | tail -2
rm -rf $W/slice; $P scripts/check_ready.py $OUT ${PA:+--expect $PA} ${SOLES:+--soles "$SOLES"} ${FACES:+--faces "$FACES"} ${SHIP:+--ship "$SHIP"} ${RULES:+--rules $RULES} ${KIND:+--kind $KIND} ${FAILED:+--failed-print "$FAILED"} ${LATE:+--late "$LATE"} --out $W/slice | tail -60
cp $OUT $W/slice/sliced.3mf; $P scripts/qa/plate_map.py $W/slice/plate_1.gcode $W/plate.png | tail -2; $P scripts/qa/line_check.py $W/slice/plate_1.gcode --3mf $OUT | tail -4
$P scripts/qa/support_touch.py $W/n.npz $W/slice/plate_1.gcode $T --png $W/touch.png | cut -c1-400
echo CHAIN_DONE $OUT
