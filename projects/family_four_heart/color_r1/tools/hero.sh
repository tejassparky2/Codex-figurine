# studio pictures: hero front + 3 sides + faces sheet
PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/family_four_heart; W=$J/color_r1/work; mkdir -p $J/renders/r1
$PY -c "
import numpy as np,json; from common import *
z=np.load(W+'final_r1.npz'); np.save(W+'lab.npy',z['l'].astype(np.int64)); json.dump({'palette':['#E6BAA8','#141416','#F4F4F2','#4C2C21','#F9A800','#BB1D11','#01387B','#C1A084','#7FB2E5','#8C979D','#F1B3C0']},open(W+'pal.json','w'))"
B=$(ls -d "/c/Program Files/Blender Foundation/"*/blender.exe | tail -1)
"$B" -b -P $R/projects/saint_serpent_throne/color_v3/work/gluesim/studio4.py -- $W/final_r1.npz $W/lab.npy $W/pal.json $J/renders/r1/family 0 2>&1 | grep -iE "error|Saved"      # one call = 4 sides
