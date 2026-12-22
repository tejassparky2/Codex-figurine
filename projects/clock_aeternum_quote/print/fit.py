"""Does the clock go together?  every part slides straight in from the front; blocked places and real side play in mm; hanging faces per print pose.  python fit.py"""
import io, contextlib, numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    from parts import *
def path(name, a, rest, sign=1):
    bad = [round(d, 1) for d in (0.05, .5, 1, 2, 4, 6, 9, 14) if (a.translate((0, 0, sign * d)) ^ rest).volume() > .02]
    lim = 0      # how far it can shift sideways before it touches
    for s in (.05, .1, .14, .19, .25):
        if max((a.translate((s * np.cos(t), s * np.sin(t), .06 * sign)) ^ rest).volume() for t in np.radians(range(0, 360, 60))) > .05: break
        lim = s
    print(f"{name:26s} way in {'FREE' if not bad else 'BLOCKED at ' + str(bad)}   side play {lim:.2f} mm {'PASS' if not bad and lim >= .1 else 'LOOK'}", flush=True)
dial = plate + d_red + d_blk; path("bezel over dial", bezel, housing + dial); base = housing + dial + bezel
path("red ring", ring, base); [path(f"accent {i}", a, base) for i, a in enumerate(accents)]
path("black lip", lip, base + ring); path("clear disc 150 x 2", ext(circ(75), ZG, ZG + 2), base + ring + lip)
hh, mm, pp = hour.translate((0, 0, ZH)), minute.translate((0, 0, ZM)), post.translate((0, 0, ZD)); near = dial
path("post on the dial", pp, near); path("hour hand on the post", hh, near + pp); path("minute hand on the post", mm, near + pp + hh)
print("hour hand to raised logo", round(hh.min_gap(d_blk + d_red, 5), 2), "mm;  minute hand to clear disc", round(ZG - mm.bounding_box()[5], 2), "mm")
for n, x in dict(housing=housing.rotate((180, 0, 0)), bezel=bezel, dial=dial, ring=ring, lip=lip, post=post, accent=accents[1], hour=hour, minute=minute).items():      # print pose: faces hanging flatter than 45 deg, off the plate
    q = x.to_mesh(); v = np.array(q.vert_properties[:, :3], float); f = q.tri_verts; c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); A = np.linalg.norm(c, axis=1); nz = c[:, 2] / (A + 1e-12); z = v[f][:, :, 2].max(1) - v[:, 2].min(); h = (nz < -.72) & (z > .3); print(f"{n:8s} hanging faces {A[h].sum() / 2:7.1f} mm2", "at z", np.unique(z[h].round(1))[:8] if h.any() else "")
