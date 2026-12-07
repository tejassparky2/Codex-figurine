"""Can the two parts be put together?  For each candidate direction s, slide HER part along s away from him: a sample
of her vertices cast rays along s against HIS faces (and his along -s against hers).  A hit farther than `skip` mm
from the start (i.e. not the glue contact itself) means that part would run into the other one while separating, so
the joint cannot be assembled along -s.  Reports the share of blocked samples per direction and where they are.
usage: assembly_check.py person.npy [skip=0.3]"""
import sys
sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, job
import trimesh

V, F, _ = job.base(); P = np.load(sys.argv[1]); skip = float(sys.argv[2]) if len(sys.argv) > 2 else 0.3
rng = np.random.default_rng(0)


def part(p):
    Fp = F[P == p]; u = np.unique(Fp); r = -np.ones(len(V), int); r[u] = np.arange(len(u))
    return trimesh.Trimesh(V[u], r[Fp], process=False)


him, her = part(0), part(1)
seam_v = np.intersect1d(np.unique(F[P == 0]), np.unique(F[P == 1]))
def sample(m, n=60000):
    i = rng.choice(len(m.vertices), min(n, len(m.vertices)), replace=False)
    return m.vertices[i]
S_her, S_him = sample(her), sample(him)
dirs = {}
for az in range(0, 360, 30):
    for el in (-60, -30, 0, 30, 60):
        a, e = np.radians(az), np.radians(el)
        dirs[(az, el)] = np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)])
dirs[(0, 90)] = np.array([0, 0, 1.0]); dirs[(0, -90)] = np.array([0, 0, -1.0])
res = []
for k, s in dirs.items():
    blocked = []
    for src, tgt, sgn in ((S_her, him, 1), (S_him, her, -1)):
        d = np.tile(sgn * s, (len(src), 1))
        o = src + d * skip
        hit = tgt.ray.intersects_any(o, d)
        blocked.append(hit)
    b1, b2 = blocked
    res.append((float(b1.mean() + b2.mean()) / 2, k, int(b1.sum()), int(b2.sum()),
                S_her[b1].mean(0).round(1).tolist() if b1.any() else None))
res.sort()
print("her moves along s (az 0 = toward -y = to the front, az 90 = +x, el + = up); blocked share, her/his blocked samples")
for share, k, n1, n2, where in res[:12]:
    print(f"  az {k[0]:4d} el {k[1]:4d}: blocked {100 * share:5.2f} %  ({n1} / {n2})  her blocked at ~{where}")
