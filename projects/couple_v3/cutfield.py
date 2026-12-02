"""Cut surface following each figure's own neck.

Read off grid.png rather than inferred: every automatic neck finder locked onto
a chin or a turban tip. The bride sits at x -27..-2 with her neck at z ~110,
just above her blouse; the groom at x -1..+30 with his at z ~119, just above his
stand collar.

Their FACES overlap in x (hers x -10..-2, his x -5..+8) so no x-based field can
separate those -- but their NECKS do not, and the neck is all this has to cut.
The transition sits at x ~0, in the gap below their touching faces.
"""
import numpy as np
Z_BRIDE, Z_GROOM = 110.0, 119.0
X_LOW, X_HIGH = -3.0, 3.0
def zcut(x):
    t = np.clip((x - X_LOW)/(X_HIGH - X_LOW), 0, 1)
    t = t*t*(3 - 2*t)
    return Z_BRIDE + (Z_GROOM - Z_BRIDE)*t
def r(v):
    return v[:,2] - zcut(v[:,0])
