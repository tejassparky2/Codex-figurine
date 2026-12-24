#!/usr/bin/env bash
# four.sh : the kitten plates for white + black + orange + green on the A1 (owner 2026-12-24).  0.20 mm: 9 h 44 instead of 11 h 58 at 0.16 for 24 mixed clips.
# t3 = fit test, one of each size, one colour; t1 = one medium clip (too tight = L, too loose = S); mix = 8 S + 8 M + 8 L; S / M / L = 24 of one size.   four.sh NAME [NAME ...]
cd /c/Users/tejas/Documents/figurines; export PYTHONIOENCODING=utf-8; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; D=projects/spool_clip; W=$D/w; mkdir -p $W
SET="layer_height=0.2 wall_generator=arachne wall_loops=5 brim_type=no_brim enable_support=0 initial_layer_speed=25 initial_layer_infill_speed=45 initial_layer_acceleration=300"
plate(){ case $1 in
  t3)  $P $D/kit_mix.py $W/t3.npz SW*1 MW*1 LW*1; $P -c "import numpy as np; z=np.load('$W/t3.npz'); np.savez('$W/t3.npz',v=z['v'],f=z['f'],l=z['l']*0)"; $P scripts/export_paint.py $W/t3.npz $W/t3-U1.3mf --palette "#00B51B" --tilt-x 0 --no-gate --name kitten-test
       $P scripts/a1_base_project.py $W/t3-U1.3mf $D/SpoolClip-1-FitTest-S-M-L-A1.3mf $W/s_t3 "#00B51B" $SET;;
  t1)  $P $D/kit_mix.py $W/t1.npz SW*1; $P -c "import numpy as np; z=np.load('$W/t1.npz'); np.savez('$W/t1.npz',v=z['v'],f=z['f'],l=z['l']*0)"; $P scripts/export_paint.py $W/t1.npz $W/t1-U1.3mf --palette "#00B51B" --tilt-x 0 --no-gate --name clip-lock-test
       $P scripts/a1_base_project.py $W/t1-U1.3mf $D/SpoolClip-3-NewLock-Test-Small-A1.3mf $W/s_t1 "#00B51B" $SET;;
  mix) $P $D/kit_mix.py $W/mix.npz SW*3 SG*2 SO*3 MW*2 MG*3 MO*3 LW*3 LG*3 LO*2;;
  *)   $P $D/kit_mix.py $W/$1.npz $1W*2 $1G*2 $1O*2 $1W*2 $1G*2 $1O*2 $1W*2 $1G*2 $1O*2 $1W*2 $1G*2 $1O*2;; esac
  [ $1 = t3 ] || [ $1 = t1 ] || { $P scripts/export_paint.py $W/$1.npz $W/$1-U1.3mf --palette "#FFFFFF,#0E0E10,#F07A1E,#00B51B" --tilt-x 0 --no-gate --name kittens-$1
  $P scripts/a1_base_project.py $W/$1-U1.3mf $D/SpoolClip-2-Kittens-24-$([ $1 = mix ] && echo S-M-L || echo all-$1)-A1.3mf $W/s_$1 "#FFFFFF" "#0E0E10" "#F07A1E" "#00B51B" $SET wipe_tower_x=15 wipe_tower_y=195; }; }
for n in "$@"; do plate $n > $W/$n.log 2>&1 & done; wait; for n in "$@"; do echo "== $n"; tail -3 $W/$n.log | cut -c1-300; done
