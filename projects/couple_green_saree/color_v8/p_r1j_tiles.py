"""PORT comparison helper (r1 stack): renders the ACCEPTED r1j model (color_r1j/ready/final/<who>.npz, the READY source
of 2026-12-13) in its own face frame, lit filament colours, at the given yaws -> work/port/r1j_<who>_<tag>_y<yaw>.png
usage: p_r1j_tiles.py who a b half W yaw,yaw,... [tag]"""
import sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent / "color_r1h"))
import h_common as hc  # noqa: E402
import ffcam  # noqa: E402
from h_common import rv  # noqa: E402
who, a, b, half, W = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5])
yaws = [float(y) for y in sys.argv[6].split(",")]; tag = sys.argv[7] if len(sys.argv) > 7 else "face"
z = hc.load(who, H.parent / "color_r1j" / "ready" / "final" / f"{who}.npz")
lk = hc.look(z)
o, eu, ev, en, _ = hc.frame(who)
for y in yaws:
    c = ffcam.cam(o, eu, ev, en, (a, b), half, W, yaw=-y, elev=0, fov_deg=4.0)      # r1 ffcam yaw sign = -(v8 yaw)
    im = ffcam.shot(lk, c, mode="lit")
    rv.label(im, f"r1j accepted lit y{y:+.0f}").save(H / "work" / "port" / f"r1j_{who}_{tag}_y{y:+.0f}.png")
print("ok")
