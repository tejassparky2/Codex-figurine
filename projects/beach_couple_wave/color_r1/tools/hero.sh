# studio pictures, one call = 4 sides.  hero.sh RR [shorts hex] [out name]     (run from color_r1)
RR=${1:-r1}; SHORTS=${2:-#DEA485}; OUT=${3:-couple}; PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/beach_couple_wave; W=$J/color_r1/work; mkdir -p $J/renders/$RR
$PY - $W $RR $SHORTS <<'P'
import numpy as np,json,sys
W,RR,H=sys.argv[1:]; z=np.load(f'{W}/final_{RR}.npz'); np.save(W+'/lab.npy',z['l'].astype(np.int64)); json.dump({'palette':['#C1A084','#141416','#F4F4F2',H]},open(W+'/pal.json','w'))
P
B=$(ls -d "/c/Program Files/Blender Foundation/"*/blender.exe | tail -1)
HERO_BOUNCE=${HERO_BOUNCE:-0} "$B" -b -P $R/projects/saint_serpent_throne/color_v3/work/gluesim/studio4.py -- $W/final_$RR.npz $W/lab.npy $W/pal.json $J/renders/$RR/$OUT 0 2>&1 | grep -iE "error|Saved"
