"""r2 review sheets for the owner's 3 circled spots + the pins (renders only; LIT filament colours, plain background).
  ../renders/r2_lap_3x.jpg               lap hands, >= 3x the hero scale, 4 views (+ grey clay)
  ../renders/r2_hoods_3x.jpg             each of the 7 hood crescent rows, >= 3x the hero scale (+ grey clay)
  ../renders/r2_fixes_before_after.jpg   lap / eyes / outer-left hood: r1 | r2, same camera
  ../renders/r2_pins.jpg                 glue faces + pin holes magenta per part, cut-away through the pot pin with
                                         both parts assembled and a 1.75 mm filament pin drawn in, serpent joint map
usage: r2_look.py BEFORE_SAINT BEFORE_SERPENT AFTER_SAINT AFTER_SERPENT AFTER_POT PINS_JSON [SERPENT_PINS_JSON]"""
import sys, json
import numpy as np, manifold3d as m3
from PIL import Image, ImageDraw
sys.path.insert(0, "tools"); import rv, pal
sys.path[:0] = ["../../../scripts"]; import meshops
from scipy.spatial import cKDTree
rv.GREY = 7
OUT = "../renders/"
bs, bp, as_, ap_, apot, pj = sys.argv[1:7]; spj = sys.argv[7] if len(sys.argv) > 7 else None
L = lambda z, k="l": z[k].astype(np.int16)
ZB, ZBp, ZA, ZAp, ZPot = (np.load(f) for f in (bs, bp, as_, ap_, apot))
kb, kbp = rv.Look(ZB["v"], ZB["f"], L(ZB), pal.PREVIEW_HEX), rv.Look(ZBp["v"], ZBp["f"], L(ZBp), pal.PREVIEW_HEX)
ka, kap = rv.Look(ZA["v"], ZA["f"], L(ZA), pal.PREVIEW_HEX), rv.Look(ZAp["v"], ZAp["f"], L(ZAp), pal.PREVIEW_HEX)
# hero: 1300 px over ~156 mm = 8.3 px/mm. 3x -> >= 25 px/mm
LAP = [1.0, -14.0, 54.0]
t = []
for y, el in ((0, 0), (0, 35), (35, 25), (-35, 25)):
    t.append(rv.label(ka.shot(LAP, 9.0, y, el, 560, mode="lit")[0], f"r2 lap yaw{y:+d} elev{el} (31 px/mm = 3.7x hero)"))
for y, el in ((0, 0), (0, 35), (35, 25), (-35, 25)):
    t.append(rv.label(ka.shot(LAP, 9.0, y, el, 560, mode="grey")[0], "grey clay"))
rv.grid(t, 4).save(OUT + "r2_lap_3x.jpg", quality=93)
H = [(-40, 108.0), (-30, 119.0), (-19, 129.5), (0, 136.0), (19, 129.5), (30, 119.0), (40, 108.0)]
t = [rv.label(kap.shot([x, 15, zc], 7.0, 0, 0, 440, mode="lit")[0], f"r2 hood x{x:+d} (31 px/mm)") for x, zc in H]
t += [rv.label(kap.shot([x, 15, zc], 7.0, 0, 0, 440, mode="grey")[0], "grey clay") for x, zc in H]
rv.grid(t, 7).save(OUT + "r2_hoods_3x.jpg", quality=93)
# before | after
rows = []
for name, kB, kA, p, half, yaw, el in (("lap hand", kb, ka, LAP, 9.0, 0, 20), ("eyes + namam tip", kb, ka, [0.25, -6, 118.8], 5.5, 0, 0),
                                       ("eyes yaw +35", kb, ka, [0.25, -6, 118.8], 5.5, 35, 0),
                                       ("outer-left hood crescent", kbp, kap, [-40.5, 15, 107.5], 6.0, 0, 0)):
    rows += [rv.label(kB.shot(p, half, yaw, el, 520, mode="lit")[0], f"r1 BEFORE: {name}"), rv.label(kA.shot(p, half, yaw, el, 520, mode="lit")[0], f"r2 AFTER: {name}")]
rv.grid(rows, 2).save(OUT + "r2_fixes_before_after.jpg", quality=93)

# pins
R = json.load(open(pj)); pin = R["pins"][0]; p0 = np.array(pin["at"]); d = np.array(R["axis_B_off_A"])
tiles = []
for tag, Z, ctr, half, yaws in (("saint", ZA, p0, 9.0, (150, 110)), ("pot", ZPot, p0, 9.0, (-30, -70))):
    Lm = L(Z).copy(); Lm[Z["cap"].astype(bool)] = 9
    if "hole" in Z.files: Lm[Z["hole"].astype(bool)] = 9
    k = rv.Look(Z["v"], Z["f"], Lm, list(pal.PREVIEW_HEX))
    for y in yaws:
        tiles.append(rv.label(k.shot(ctr, half, y, 25, 520, mode="lit")[0], f"{tag}: glue face + pin hole magenta (yaw {y})"))
# cut-away: plane through the pin axis, assembled saint + pot, filament pin 1.75 drawn in
def mk(z):
    return m3.Manifold(m3.Mesh(vert_properties=np.array(z["v"], np.float32, order="C", copy=True), tri_verts=np.array(z["f"], np.uint32, order="C", copy=True)))
u = np.cross(d, [0, 0, 1.0]); u /= np.linalg.norm(u); w = np.cross(u, d)        # section plane spanned by d and w (normal u)
Rm = np.c_[w, d, u].T                                                             # world -> (x'=w, y'=d, z'=u)
T = np.c_[Rm, -Rm @ p0]
S = {}
for tag, Z in (("saint", ZA), ("pot", ZPot)):
    S[tag] = mk(Z).transform(T.tolist()).slice(0.0).to_polygons()
PX, HW = 40.0, 11.0                                                               # px/mm, half width mm
img = Image.new("RGB", (int(2 * HW * PX), int(2 * HW * PX)), (246, 246, 244)); dr = ImageDraw.Draw(img)
toimg = lambda P: [((x + HW) * PX, (HW - y) * PX) for x, y in P]
cols = {"saint": pal.PREVIEW_HEX[0], "pot": pal.PREVIEW_HEX[5]}
for tag in ("saint", "pot"):
    for P in S[tag]:
        P = np.asarray(P); a2 = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
        if a2 > 0: dr.polygon(toimg(P), fill=cols[tag], outline=(30, 30, 30))
    for P in S[tag]:
        P = np.asarray(P); a2 = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
        if a2 <= 0: dr.polygon(toimg(P), fill=(246, 246, 244), outline=(30, 30, 30))
rp = 1.75 / 2; L_ = R["depth_each_mm"]
dr.rectangle([(-rp + HW) * PX, (HW - L_) * PX, (rp + HW) * PX, (HW + L_) * PX], outline=(0, 120, 255), width=3)
dr.line([(HW * PX, 0), (HW * PX, 2 * HW * PX)], fill=(255, 0, 255), width=1)
rv.label(img, f"cut-away through the pot pin (assembled): saint rust, pot gold, blue = 1.75 mm filament pin 2 x {L_:.0f} mm, magenta = axis; 1 mm = {PX:.0f} px")
tiles.append(img.resize((520, 520)))
if spj:
    Q = json.load(open(spj))
    ds = np.array(Q["axis_B_off_A"])
    V, F, Ls, C = ZA["v"], ZA["f"].astype(np.int64), L(ZA).copy(), ZA["cap"].astype(bool)
    n_ = meshops.face_normals_areas(V, F)[0]; c_ = V[F].mean(1)
    cs = ZAp["v"][ZAp["f"][ZAp["cap"].astype(bool)]].mean(1)
    j = C & (cKDTree(cs).query(c_, distance_upper_bound=0.3)[0] < 0.3)
    cosv = n_ @ ds; Ls[j & (cosv >= 0.1)] = 9; Ls[j & (cosv < 0.1)] = 10
    k = rv.Look(V, F, Ls, list(pal.PREVIEW_HEX[:10]) + ["#00C8FF"])
    for y in (180, 225):
        tiles.append(rv.label(k.shot([5, 15, 60], 42, y, 15, 520, mode="lit")[0], f"saint|serpent joint: magenta faces the best slide axis, CYAN against it (undercut) yaw {y}"))
rv.grid(tiles, 3).save(OUT + "r2_pins.jpg", quality=93)
print("wrote r2_lap_3x, r2_hoods_3x, r2_fixes_before_after, r2_pins")
