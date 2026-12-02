"""Shared: printable mesh, labels and per-person face masks (same regions as label.py)."""
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
NAMES = ["skin", "black", "white", "lightblue", "silver", "brown", "red", "gold", "tan", "pink"]


def load(labels="labels.npy"):
    z = np.load(H / "printable.npz")
    V, F, B = z["v"], z["f"].astype(np.int64), z["body"]
    lab = np.load(H / labels).astype(int) if (H / labels).exists() else None
    c = V[F].mean(1)
    x, y, zz = c.T
    if (H / "person.npy").exists():                       # graph-cut people (segment_people.py)
        person = np.load(H / "person.npy")
        P = {n: person == k for k, n in enumerate(["grandpa", "grandma", "dad", "girl", "mom", "boy"])}
        return V, F, B, lab, c, P
    mid, mb = B == 1, B == 2
    dad_head = mid & ((zz > 126) | ((zz > 112) & (x > -10)))
    grandma = mid & (x < -6) & ~dad_head
    girl = mid & (x > -13) & (x < 23) & (zz < 86) & ((y < 3) | ((zz > 56) & (y < 8))) & ~grandma
    dad = mid & ~grandma & ~girl
    boy = mb & (x < 58) & (zz < 97)
    mom = mb & ~boy
    P = {"grandpa": B == 0, "grandma": grandma, "dad": dad, "girl": girl, "mom": mom, "boy": boy}
    return V, F, B, lab, c, P
