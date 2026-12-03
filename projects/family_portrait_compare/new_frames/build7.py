"""VERSION 7 pair (owner 2026-12-03: "one piece, let the tree support build, but frame should be strong to survive
removal").  This is build4.py --one, run with stronger numbers and three small changes; build4.py itself is not
touched (v4-v6 stay reproducible).  The front OUTLINE (Mw, the face-on mask) is the v4/v5 one, unchanged: all extra
material is behind the rim, on the inner sides of the arms and hinge blocks, or (only where the nose leaves no room
behind) in front of the rim.

  rims          at least DEPTH 3.8 mm deep (v4: 3.2) where the face allows
  weak sections where the face is so close behind the rim that width x depth stays under SEC_TARGET mm2 (the lower
                inner lens corners by the nose: v4 2.72-2.89 mm2), the front comes FORWARD by the shortfall, capped at
                SWELL_MAX mm and spread smoothly.  Seen from the front the outline is the same; from the side the rim
                stands that much prouder there.
  arms          T_W 2.5 mm thick (2.2), at least 3.0 mm tall (2.4)
  hinge block   +1.3 mm taller and +1.4 mm wider than the arm (1.0 / 1.0), kept for FLARE 3.0 mm and then tapered
                into the arm over TAPER 3.0 mm (v4: 2.5 mm, then gone within 1 mm)
  fillet        the arm/hinge block and the front are joined with a smooth union of radius about FILLET mm: a
                rounded inside corner where v4 had a sharp one (the corner is behind the end piece, hidden)
Writes new7one_<name>.npz, vox7_<name>.npz (rim_sections.py reads it), dbg7*_<name>.npz.
usage: python build7.py dad|mom [--sec 4.0] [--swell-max 1.0]
"""
import sys
from pathlib import Path

H = Path(__file__).resolve().parent
if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
    print(__doc__)
    sys.exit(0)


def _opt(k, d):
    return float(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


SEC_TARGET = _opt("--sec", 4.0)
SWELL_MAX = _opt("--swell-max", 1.0)
DEPTH7 = _opt("--depth", 3.8)
FILLET = _opt("--fillet", 1.2)
TAPER = 3.0

src = (H / "build4.py").read_text(encoding="utf-8")


def sub(old, new, count=1):
    global src
    assert src.count(old) >= 1, f"build4.py changed: cannot find {old!r}"
    src = src.replace(old, new) if count == 0 else src.replace(old, new, count)


sub("WIDEN, DEPTH, PAD_REACH, PAD_SINK, CLEAR, CLOSE = 0.0, 3.2,", f"WIDEN, DEPTH, PAD_REACH, PAD_SINK, CLEAR, CLOSE = 0.0, {DEPTH7},")
sub("STUB, J_H_ADD, J_W_ADD, FLARE, GAPJ = 2.0, 1.0, 1.0, 2.5, 0.10", "STUB, J_H_ADD, J_W_ADD, FLARE, GAPJ = 2.0, 1.3, 1.4, 3.0, 0.10")
sub("T_W, T_H_ADD, T_OVERLAP = 2.2, 0.3, 0.8", "T_W, T_H_ADD, T_OVERLAP = 2.5, 0.3, 0.8")
sub('ONE = "--one" in sys.argv', "ONE = True")
sub("h_arm = max(h_old + 2 * T_H_ADD, 2.4)", "h_arm = max(h_old + 2 * T_H_ADD, 3.0)")
sub("jw = np.clip((t_j + FLARE + 1.0 - tt) / 1.0, 0.0, 1.0).astype(np.float32)",
    f"jw = np.clip((t_j + FLARE + {TAPER} - tt) / {TAPER}, 0.0, 1.0).astype(np.float32); jw = jw * jw * (3 - 2 * jw)")
# smooth union (fillet) between the front and the arm / hinge block
sub("S[np.ix_(xi, yi, ti)] = np.maximum(blk3, fa)",
    f"_h = np.maximum({FILLET} - np.abs(blk3 - fa), 0.0) / {FILLET}\n"
    f"    S[np.ix_(xi, yi, ti)] = np.maximum(blk3, fa) + _h * _h * {FILLET} * 0.25")
# weak sections: the front comes forward where the face leaves too little depth behind the rim
HOOK = "skin_s = np.where(Mw, np.maximum(skin_s, plane + 0.6), skin_s)\n"
sub(HOOK, HOOK + f'''
_sk7 = _skel(Mw)
_w7 = 2 * ndimage.distance_transform_edt(Mw) * PX
_idx7 = ndimage.distance_transform_edt(~_sk7, return_distances=False, return_indices=True)
_wloc = _w7[tuple(_idx7)]                                   # rim width at the nearest centre-line point
_xs7 = fx[Mw.any(0)]
_inner7 = np.abs(GX - 0.5 * (_xs7.min() + _xs7.max())) < 0.5 * (_xs7.max() - _xs7.min()) - 2.0
swell7 = np.zeros_like(plane)
for _ in range(6):
    _dep = np.minimum(back, skin_s - CLEAR - 0.5 * VX) - (plane + swell7)
    _dsk = np.where(_sk7, _dep, 0.0)[tuple(_idx7)]        # depth on the centre line, carried across the rim
    _short = np.where(Mw & _inner7, np.maximum(0.0, {SEC_TARGET} / np.maximum(_wloc, 0.8) - _dsk), 0.0)
    if _short.max() < 0.03:
        break
    swell7 -= ndimage.gaussian_filter(ndimage.maximum_filter(_short, size=int(1.2 / PX)), 1.0 / PX)
    swell7 = np.maximum(swell7, -{SWELL_MAX})
plane = plane + swell7
log(f"  v7: front brought forward up to {{-swell7[Mw].min():.2f}} mm where width x depth was under {SEC_TARGET} mm2 "
    f"({{(swell7[Mw] < -0.1).sum() * PX * PX:.1f}} mm2 of the face-on outline by more than 0.1 mm)")
np.save(H / f"swell7_{{name}}.npy", swell7.astype(np.float32))
''')
for a_, b_ in (("dbg4_", "dbg7_"), ("dbg4b_", "dbg7b_"), ("vox4_", "vox7_"), ("new4one_", "new7one_"),
               ("new4_one_", "new7_one_"), ("new4_sep_", "new7_sep_"), ('f"new4_{name}.npz"', 'f"new7_{name}.npz"')):
    sub(a_, b_, 0)
sub('log(f"  wrote new3_{name}.npz', 'log(f"  wrote new7one_{name}.npz')
exec(compile(src, str(H / "build4.py") + " (as build7)", "exec"), {"__name__": "__main__", "__file__": str(H / "build4.py")})
