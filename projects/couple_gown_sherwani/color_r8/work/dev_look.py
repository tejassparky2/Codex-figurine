import sys
sys.path.insert(0, '.'); sys.path.insert(0, 'work')
import numpy as np
from wb import ovl
z = np.load(sys.argv[1]); s = {k: z[k] for k in z.files}
p = [float(x) for x in sys.argv[3].split(',')]
yaws = [float(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else [20, 0]
elev = float(sys.argv[5]) if len(sys.argv) > 5 else 0
ovl(sys.argv[2], s, p[:3], p[3], yaws=yaws, W=500, elev=elev)
