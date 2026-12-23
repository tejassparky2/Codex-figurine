# a5_last.sh : last small spots after the straight stripes: grey tab under the loop, grey patch and black patch on the back of the scarf tail, yellow spur beside the mug
cd /c/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; W=projects/scarf_lady_labrador/split8/v24
A=$($P -c "
import numpy as np; z=np.load('$W/c1.jpg.npz'); print(' '.join('--at=%.2f,%.2f,%.2f,%s'%(*z[n][y,x],r) for n,x,y,r in (('scU',310,423,1.3),('scU',335,428,1.3),('scTop',364,298,1.0))))")
echo $A; $P scripts/auto/fix_spot.py $W/a4.npz $W/a5.npz $A --at=-28.9,-28.6,86.0,1.4 --at=-38.1,-34.1,42.4,1.5 2>/dev/null
