"""Per-triangle filament slots from Bambu/Orca `paint_color` codes.

Shared by pause_plan.py, verify_gcode.py and print_gate.py.

Format (OrcaSlicer src/libslic3r/TriangleSelector.cpp, checked 2026-11-30): the
code is a hex string read in REVERSE, one nibble at a time.  Each node's low two
bits are the split count (0 = leaf); a leaf's high two bits are its state, and
state 3 means "read the next nibble and add 3".  State 0 = not painted (the
object's own extruder, slot 1); state k = extruder k.  So "4" is slot 1, "8"
slot 2, "0C" slot 3, "1C" slot 4 ... and brush-subdivided triangles carry whole
trees ("88880C81A8...").  For a subdivided triangle we return the slot holding
the most area, plus that share, so callers can tell a clean face from a mixed one.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np

MAX_STATES = 32


@lru_cache(maxsize=None)
def decode(code: str) -> tuple[float, ...]:
    """Area weight per state (index 0 = unpainted) for one code."""
    w = [0.0] * MAX_STATES
    if not code:
        w[0] = 1.0
        return tuple(w)
    nib = [int(ch, 16) for ch in reversed(code)]
    pos = 0

    def node(weight: float):
        nonlocal pos
        c = nib[pos]
        pos += 1
        split = c & 3
        if split == 0:
            st = c >> 2
            if st == 3:
                st = nib[pos] + 3
                pos += 1
            w[min(st, MAX_STATES - 1)] += weight
        else:
            n = split + 1
            for _ in range(n):
                node(weight / n)

    node(1.0)
    return tuple(w)


def face_slots(codes, default_slot: int = 1):
    """(slot per face, 1-based; share of the face's area that slot holds)."""
    codes = list(codes) if codes is not None else []
    slot = np.empty(len(codes), dtype=np.int32)
    share = np.empty(len(codes), dtype=np.float32)
    simple = {}
    for i, c in enumerate(codes):
        c = c or ""
        r = simple.get(c)
        if r is None:
            w = np.asarray(decode(c))
            w[default_slot] += w[0]          # unpainted = object's extruder
            w[0] = 0.0
            k = int(w.argmax())
            r = simple[c] = (k, float(w[k]))
        slot[i], share[i] = r
    return slot, share
