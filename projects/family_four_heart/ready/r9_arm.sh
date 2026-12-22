#!/usr/bin/env bash
# r9_arm.sh ARM.npz OUT.3mf : the boy's push-on arm, whole chain: shape -> standing plate x2 -> no support inside the hollow end -> printer name -> checks
set -e -o pipefail; cd /c/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/family_four_heart; W=$J/ready/w7_arm; OUT=$2
$P -c "import numpy as np; z=np.load('$1'); o={k:z[k] for k in z.files}; n=len(o['f']); [o.setdefault(k,np.zeros(n,bool)) for k in ('cap','protect')]; np.savez('$W/boyarm.npz',**o)"; bash $J/ready/r7_arm.sh -30 30 stand
(cd $J/arms_fix && $P arm_block.py ../ready/w7_arm/Family4-BoyArm-x2-U1-stand.3mf ../ready/w7_arm/blk.3mf)
$P - $W/blk.3mf $OUT <<'PY'
import sys,re,zipfile
zi=zipfile.ZipFile(sys.argv[1])
with zipfile.ZipFile(sys.argv[2],'w',zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        d=zi.read(it.filename); zo.writestr(it,re.sub(rb'(<metadata key="name" value=")[^"]*"',rb'\1f4-boyarm"',d) if it.filename=='Metadata/model_settings.config' else d)
PY
$P scripts/verify_3mf.py $OUT | tail -2; rm -rf $W/slice_final; $P scripts/check_ready.py $OUT --out $W/slice_final | tail -8
$P scripts/qa/plate_map.py $W/slice_final/plate_1.gcode $W/plate.png; $P scripts/qa/line_check.py $W/slice_final/plate_1.gcode --3mf $OUT | tail -2 || true
(cd $J/arms_fix && $P arm_touch.py ../ready/w7_arm/plate_stand.npz ../ready/w7_arm/slice_final/plate_1.gcode); echo R9_ARM_DONE
