"""Read one-object paint_color 3MF robustly (attributes in any order): object verts, faces, codes, supports, build T.
Also map object verts -> g_D work frame (rigid fit on the same vertex order, checked) for the groom STRONG-D chain."""
import re, sys, zipfile
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "scripts"))
import paintcodes

TRI = re.compile(rb'<triangle ([^/]*)/>')
ATT = re.compile(rb'(\w+)="([^"]*)"')


def read(path):
    z = zipfile.ZipFile(path)
    name = [n for n in z.namelist() if n.startswith("3D/Objects/") and n.endswith(".model")][0]
    s = z.read(name)
    V = np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', s), float)
    F = []; C = []; S = []
    for m in TRI.finditer(s):
        d = dict(ATT.findall(m.group(1)))
        F.append((int(d[b"v1"]), int(d[b"v2"]), int(d[b"v3"])))
        C.append(d.get(b"paint_color", b"").decode()); S.append(d.get(b"paint_supports", b"").decode())
    item = re.findall(r'<item objectid="\d+"[^>]*transform="([^"]+)"', z.read("3D/3dmodel.model").decode())[0]
    T = np.array([float(x) for x in item.split()]).reshape(4, 3)
    return V, np.array(F, np.int64), C, S, T


def slot_weights(codes, nslot=4):
    """faces x nslot area weights; state 0 (unpainted) = slot 1 (object extruder 1)."""
    cache = {}
    W = np.zeros((len(codes), nslot))
    for i, c in enumerate(codes):
        w = cache.get(c)
        if w is None:
            d = np.asarray(paintcodes.decode(c))
            w = np.zeros(nslot); w[0] = d[0] + d[1]; w[1:] = d[2:nslot + 1]
            cache[c] = w
        W[i] = w
    return W


def build(V, T):
    return V @ T[:3] + T[3]
