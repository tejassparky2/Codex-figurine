#!/bin/bash
# edge_lock variants x figurines x fault classes -> $W/lock_grid.tsv   usage: lock_grid.sh W C
W=$1; C=$2; PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
OUT=$W/lock_grid.tsv; mkdir -p $W/lockgrid
[ -f $OUT ] || echo -e "variant\tfigurine\tclass\twrong_before\twrong_after\trepaired_share\tfixed80\tn\tcollateral_away\tcollateral_near\tchanged_mm2" > $OUT
declare -A V
V[A_geom]="--no-tex"
V[B_geom_snap25]="--no-tex --snap 0.25"
V[C_smooth_only]="--no-tex --no-snap"
V[D_tex_t20_s1]="--tau 20 --stay 1"
V[E_tex_t20_s5]="--tau 20 --stay 5"
V[F_tex_t20_s10]="--tau 20 --stay 10"
V[G_tex_t8_s4]="--tau 8 --stay 4"
V[H_tex_t20_s5_band1]="--tau 20 --stay 5 --tex-band 1.0"
V[I_tex_s5_nosmooth]="--tau 20 --stay 5 --no-smooth"
for n in saree_bride saree_groom football cgs_bride; do
  Z=$(grep -h "^$n zone" $W/face_inject_$n.log | head -1 | awk '{print $3}')
  D=$W/inj/$n
  for v in A_geom B_geom_snap25 C_smooth_only D_tex_t20_s1 E_tex_t20_s5 F_tex_t20_s10 G_tex_t8_s4 H_tex_t20_s5_band1 I_tex_s5_nosmooth; do
    for cls in good leak halo jitter strand deleted; do
      J=$W/lockgrid/${v}__${n}__$cls.json
      if [ ! -f $J ]; then
        if [ $cls = good ]; then $PY scripts/auto/edge_lock.py $C/$n.npz x --dry --zone=$Z --truth $C/$n.npz ${V[$v]} --json $J > /dev/null 2>&1
        else $PY scripts/auto/edge_lock.py $D/${n}__$cls.npz x --dry --zone=$Z --truth $C/$n.npz --faults $D/truth.json --cls $cls ${V[$v]} --json $J > /dev/null 2>&1; fi
      fi
      [ -f $J ] && $PY -c "
import json,sys
r=json.load(open(sys.argv[1]))['repair']
print('\t'.join(str(x) for x in ['$v','$n','$cls',round(r['wrong_before_mm2'],2),round(r['wrong_after_mm2'],2),round(r.get('repaired_share',0),3),r.get('faults_fixed_ge_80',''),r.get('n_faults',''),round(r['collateral_mm2'],2),round(r.get('collateral_near_mm2',0),2),round(r['changed_mm2'],2)]))" $J >> $OUT || echo -e "$v\t$n\t$cls\tFAILED" >> $OUT
    done
  done
done
echo DONE
