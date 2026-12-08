"""r1g renders (copy of r1f_renders.py): bride only (groom unchanged from r1e). before = r1f, after = r1g;
the eyes sheet adds the owner reference (approved/eye_ref, local only) placed by the iris centres.
  renders/r1g_face_vs_art.png   art crop (350,60 - 470,140) | r1f flat | r1g flat | r1g lit, same framing (the art is
                                placed on her face frame by the two eye centres)
  renders/r1g_face_views.png    r1f flat / r1g flat / r1g lit / grey at yaw 0 +-35 +-60 +-90 and 35 above / below
  renders/r1g_turn_bride.png    LIT 4-side turnaround next to the approved art
usage: r1g_renders.py bride_r1f.npz bride_r1g.npz design.json"""
import sys, os, json
import numpy as np
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "color_r1e")); sys.path.insert(0, os.path.join(H, "..", "color_r1d"))
import r1e, r1d, rv, ffcam  # noqa
OUT = os.path.join(H, "renders")
REF = os.path.join(r1d.JOBD, "approved", "eye_ref", "ref_bride_eyes.png"); REF_EYES = np.array(((255.0, 294.0), (840.0, 266.0))); os.makedirs(OUT, exist_ok=True)
ART = os.path.join(r1d.JOBD, "approved", "couple_green_saree_v2.png")
pb, pa, dj = sys.argv[1:4]
d = json.load(open(dj))
ART_EYES = np.array(((378.25, 120.5), (412.75, 119.0)))
MOD_EYES = np.array([d["eyes"]["l"]["iris_centre_ab"], d["eyes"]["r"]["iris_centre_ab"]])
k = np.linalg.norm(MOD_EYES[1] - MOD_EYES[0]) / np.linalg.norm(ART_EYES[1] - ART_EYES[0])   # mm per art px


def art2ab(x, y):
    return (MOD_EYES[0, 0] + (x - ART_EYES[0, 0]) * k, MOD_EYES[0, 1] - (y - ART_EYES[0, 1]) * k)


def look(p):
    z = r1e.load(p, "bride"); return rv.Look(z["V"], z["f"], z["l"])


o, eu, ev, en, _ = r1e.frame("bride")
lkb, lka = look(pb), look(pa)
# face vs art: art box 350,60 - 470,140 (120 x 80 px) -> square crop 350,40 - 470,160 to keep the camera square
box = (350, 40, 470, 160); cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
ab = art2ab(cx, cy); half = (box[2] - box[0]) / 2 * k
W = 720
art = Image.open(ART).convert("RGB").crop(box).resize((W, W), Image.LANCZOS)
c = ffcam.cam(o, eu, ev, en, ab, half, W, fov_deg=4.0)
tiles = [rv.label(art, "art"), rv.label(ffcam.shot(lkb, c, mode="flat"), "r1f (before)"),
         rv.label(ffcam.shot(lka, c, mode="flat"), "r1g flat"), rv.label(ffcam.shot(lka, c, mode="lit"), "r1g lit")]
r1e.row(tiles).save(os.path.join(OUT, "r1g_face_vs_art.png"))
# eyes + brows only, larger
box2 = (360, 95, 434, 128); cx, cy = (box2[0] + box2[2]) / 2, (box2[1] + box2[3]) / 2
ab2 = art2ab(cx, cy); half2 = (box2[2] - box2[0]) / 2 * k
art2 = Image.open(ART).convert("RGB").crop((box2[0], int(cy - 37), box2[2], int(cy + 37))).resize((W, W), Image.LANCZOS)
c2 = ffcam.cam(o, eu, ev, en, ab2, half2, W, fov_deg=4.0)
from scipy import ndimage as ndi
ref = np.asarray(Image.open(REF).convert("RGB")).astype(float)
za = complex(*(MOD_EYES[1] - MOD_EYES[0])); zx = complex(REF_EYES[1, 0] - REF_EYES[0, 0], -(REF_EYES[1, 1] - REF_EYES[0, 1])); kz = zx / za
s_ = 2 * half2 / W; jj, ii = np.meshgrid(np.arange(W), np.arange(W))
A = ab2[0] - half2 + (jj + 0.5) * s_; B = ab2[1] + half2 - (ii + 0.5) * s_
px = kz * ((A - MOD_EYES[0, 0]) + 1j * (B - MOD_EYES[0, 1])); X = REF_EYES[0, 0] + px.real; Y = REF_EYES[0, 1] - px.imag
reft = Image.fromarray(np.stack([ndi.map_coordinates(ref[..., c], [Y.ravel(), X.ravel()], order=1, cval=255).reshape(W, W) for c in range(3)], -1).astype(np.uint8))
tiles = [rv.label(art2, "art"), rv.label(reft, "owner reference"), rv.label(ffcam.shot(lkb, c2, mode="flat"), "r1f (before)"),
         rv.label(ffcam.shot(lka, c2, mode="flat"), "r1g flat"), rv.label(ffcam.shot(lka, c2, mode="lit"), "r1g lit")]
r1e.row(tiles).save(os.path.join(OUT, "r1g_eyes_vs_ref_art.png"))
# face views
views = [(0, 0), (35, 0), (-35, 0), (60, 0), (-60, 0), (90, 0), (-90, 0), (0, 35), (0, -35)]
rows = []
for tag, lk, mode in (("r1f ", lkb, "flat"), ("r1g ", lka, "flat"), ("r1g ", lka, "lit"), ("r1g ", lka, "grey")):
    rows.append(r1e.row(r1d.face_shots(lk, "bride", views, half=6.5, W=320, ab=(0.0, 0.6), modes=(mode,), tag=tag)))
r1e.col(rows).save(os.path.join(OUT, "r1g_face_views.png"))
del lkb
fy = r1d.FACE_YAW["bride"]
t = rv.turnaround(lka, yaws=(fy, fy + 90, fy + 180, fy + 270), mode="lit", title="bride r1g lit ")
im = Image.open(ART).convert("RGB").crop((280, 40, 560, 1008))
r1e.row([rv.label(im.resize((int(im.width * t.height / im.height), t.height), Image.LANCZOS), "art"), t]).save(
    os.path.join(OUT, "r1g_turn_bride.png"))
print("renders done")
