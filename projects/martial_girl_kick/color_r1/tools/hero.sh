# studio pictures, one call = 4 sides.  hero.sh RR [hair hex] [out name]     (run from color_r1)
RR=${1:-r1}; HAIR=${2:-#4C2C21}; OUT=${3:-girl}; PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/martial_girl_kick; W=$J/color_r1/work; mkdir -p $J/renders/$RR
$PY - $W $RR $HAIR <<'P'
import numpy as np,json,sys
W,RR,H=sys.argv[1:]; z=np.load(f'{W}/final_{RR}.npz'); np.save(W+'/lab.npy',z['l'].astype(np.int64)); json.dump({'palette':['#C1A084',H,'#F4F4F2','#141416','#F2C200']},open(W+'/pal.json','w'))
P
B=$(ls -d "/c/Program Files/Blender Foundation/"*/blender.exe | tail -1)
HERO_BOUNCE=${HERO_BOUNCE:-0} "$B" -b -P $R/projects/saint_serpent_throne/color_v3/work/gluesim/studio4.py -- $W/final_$RR.npz $W/lab.npy $W/pal.json $J/renders/$RR/$OUT 0 2>&1 | grep -iE "error|Saved"
