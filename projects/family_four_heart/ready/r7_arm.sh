#!/usr/bin/env bash
# r7_arm.sh EL AZ TAG : the boy's push-on arm, standing with the direction (EL, AZ) up, two copies (one spare), all Apricot on mom's Apricot head (slot 2)
set -e -o pipefail; cd /c/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/family_four_heart; W=$J/ready/w7_arm; T=$3; mkdir -p $W
OUT=$W/Family4-BoyArm-x2-U1-$T.3mf
$P - $1 $2 $W/plate_$T.npz <<'PY'
import sys,numpy as np
z=np.load('projects/family_four_heart/ready/w7_arm/boyarm.npz'); V=z['v'].astype(float); F=z['f'].astype(int); e,a=np.radians([float(sys.argv[1]),float(sys.argv[2])])
d=np.array([np.cos(e)*np.cos(a),np.cos(e)*np.sin(a),np.sin(e)]); x=np.cross([0,1,0],d) if abs(d[1])<.9 else np.cross([1,0,0],d); x/=np.linalg.norm(x); M=np.stack([x,np.cross(d,x),d]); Q=V@M.T; Q-=[*((Q.min(0)+Q.max(0))/2)[:2],Q[:,2].min()]
n=len(V); w=np.ptp(Q[:,0])+14; V2=np.vstack([Q-[w/2,0,0],Q+[w/2,0,0]]); F2=np.vstack([F,F+n]); m=len(F2); np.savez(sys.argv[3],v=V2.astype('f4'),f=F2,l=np.zeros(m,int),cap=np.zeros(m,bool),protect=np.zeros(m,bool)); print('one arm',np.ptp(Q,0).round(1),'det',round(np.linalg.det(M),3)); np.save(sys.argv[3][:-4]+'_M.npy',M)
PY
rm -f $W/weld_$T.npz $W/e_$T-U1.3mf      # weld_safe refuses an existing file: the old shape stayed in the print file (2026-12-22)
$P scripts/weld_safe.py $W/plate_$T.npz $W/weld_$T.npz | tail -1 | cut -c1-200
$P scripts/export_paint.py $W/weld_$T.npz $W/e_$T-U1.3mf --palette "#FFFFFF,#E6BAA8,#BB1D11,#0E0E10" --to-slot 1 --no-gate | tail -2
$P projects/family_70th_birthday/color/tools_ac/tilt_project.py $W/e_$T-U1.3mf projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf $W/t1_$T.3mf --tilt-x 0 --support-base 2 | tail -3
$P projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py $W/t1_$T.3mf $W/t2_$T.3mf | tail -1 | cut -c1-120
$P - $W/t2_$T.3mf $OUT <<'PY'
import sys,json,zipfile,re
S={'brim_type':'outer_only','brim_width':'5','brim_object_gap':'0','enable_prime_tower':'0','sparse_infill_density':'100%'}
zi=zipfile.ZipFile(sys.argv[1])
with zipfile.ZipFile(sys.argv[2],'w',zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        d=zi.read(it.filename)
        if it.filename=='Metadata/project_settings.config':
            c=json.loads(d); c.update(S); k=c['different_settings_to_system']; k[0]=';'.join(sorted(set(k[0].split(';'))|set(S))-{''} if 0 else sorted((set(k[0].split(';'))|set(S))-{''})); d=json.dumps(c,indent=4).encode()
        if it.filename=='Metadata/model_settings.config': d=d.replace(b'<metadata key="extruder" value="1"/>',b'<metadata key="extruder" value="2"/>')
        zo.writestr(it,d)
print('set',S)
PY
$P scripts/verify_3mf.py $OUT | tail -1; rm -rf $W/slice_$T; $P scripts/check_ready.py $OUT --out $W/slice_$T | tail -8 || true
grep -cE "^T[0-9]" $W/slice_$T/plate_1.gcode || true; grep -oE "^T[0-9]" $W/slice_$T/plate_1.gcode | sort | uniq -c
# then (final file): cd arms_fix; arm_touch.py -> arm_relief.py (0.15 mm more play where supports touched) -> run this again -> arm_block.py IN OUT (no support
# inside the hollow end) -> model_settings object name = f4-boyarm (the website matches the printer's file name by it) -> check_ready -> publish_file.py set family-4/boy-arm
