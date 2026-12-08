"""r1e before/after crop sheets (>= 50 px/mm, grey sculpt | before | after).
usage: ba.py face WHO before.npz after.npz out.png [half] [views...]          face-frame views 'y,e'
       ba.py world WHO before.npz after.npz out.png X Y Z half [views...]      world views 'y,e'"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r1e, rv  # noqa
mode, who, pa, pb, out = sys.argv[1:6]
za = r1e.load(pa, who); zb = r1e.load(pb, who)
lka = rv.Look(za["V"], za["f"], za["l"]); lkb = rv.Look(zb["V"], zb["f"], zb["l"])
if mode == "face":
    half = float(sys.argv[6]) if len(sys.argv) > 6 else 5.0
    vs = [tuple(int(x) for x in v.split(",")) for v in sys.argv[7:]] or r1d_views
    ab = (float(os.environ.get("ABA", 0.0)), float(os.environ.get("ABB", 0.5)))
    r1e.ba_face(lka, lkb, who, vs, half=half, W=int(os.environ.get("W", 500)), ab=ab).save(out)
else:
    p = tuple(float(x) for x in sys.argv[6:9]); half = float(sys.argv[9])
    vs = [tuple(int(x) for x in v.split(",")) for v in sys.argv[10:]]
    r1e.ba_world(lka, lkb, p, half, vs, W=int(os.environ.get("W", 500))).save(out)
print("saved", out)
