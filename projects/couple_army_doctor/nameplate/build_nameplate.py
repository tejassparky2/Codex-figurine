"""Desk name plate for the army-doctor couple's doctor (owner 2026-11-28: "a doctor name plate, name is Dr. Khyati Dixit,
related to doctor and should look good on desk"; a gift from the owner).
Same construction as the couple's base: a desk wedge with a chamfered pocket on its sloped front, and a plaque that prints
FLAT (crisp raised lettering) and is glued into the pocket.
  plaque: stethoscope (white) on the left, "Dr. Khyati Dixit" (white, Poppins SemiBold, raised 0.85 mm), a red ECG
          heartbeat line under the name. No heart shape (owner rule: ornaments only when asked; the doctor theme was asked).
  colours: T1 Royal Blue (wedge + plaque), T2 Pure White (name + stethoscope), T3 Red (ECG line). No pauses.
manifold3d + matplotlib TextPath; e3d venv. Writes out/Dr-Khyati-Dixit-nameplate-U1.3mf and out/assembled.npz."""
import json, os, re, zipfile, numpy as np, trimesh, manifold3d as mf
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties

NAME = 'Dr. Khyati Dixit'
W, H, SETBACK, TOP_D, CORNER_R = 190.0, 44.0, 25.0, 14.0, 6.0      # wedge: width, height, slope run, flat top depth
REC_SIDE, REC_TB, REC_DEPTH, REC_CHAMFER, REC_R = 3.0, 1.2, 1.7, 0.8, 3.0
PLAQUE_CLEAR, PLAQUE_T, RAISE = 0.35, 1.6, 0.85
COLS = ['#1E4FA8', '#F1ECE1', '#BB1E10']
CODES = ['4', '8', '0C']
NAMES = ['Royal Blue', 'Pure White', 'Red']
BED = (135.0, 135.0)
D = SETBACK + TOP_D
SL = np.hypot(SETBACK, H)


def rrect(w, h, r):
    return mf.CrossSection.square([w - 2 * r, h - 2 * r], True).offset(r, mf.JoinType.Round, circular_segments=64)


def slab(cs, z0, z1):
    return cs.extrude(z1 - z0).translate([0, 0, z0])


def stroke(pts, w):
    """polyline of width w with round caps and joins, as a CrossSection"""
    pts = np.asarray(pts, float)
    parts = [mf.CrossSection.circle(w / 2, 32).translate(p) for p in pts]
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        L = np.linalg.norm(d)
        if L < 1e-9:
            continue
        nrm = np.array([-d[1], d[0]]) / L * w / 2
        parts.append(mf.CrossSection([np.array([a + nrm, b + nrm, b - nrm, a - nrm])], mf.FillRule.NonZero))
    out = parts[0]
    for p in parts[1:]:
        out = out + p
    return out


# ---- wedge: hull of the bottom footprint and the set-back top footprint
bot = slab(rrect(W, D, CORNER_R), 0, 0.01)
top = slab(rrect(W, TOP_D, CORNER_R).translate([0, SETBACK / 2]), H - 0.01, H)
body = mf.Manifold.batch_hull([bot, top])
u = np.array([0, SETBACK, H]) / SL
n = np.array([0, -H, SETBACK]) / SL
c0 = np.array([0, -D / 2 + SETBACK / 2, H / 2])


def face_mat(out=0.0):
    o = c0 + out * n
    return [[1, 0, 0, o[0]], [0, u[1], n[1], o[1]], [0, u[2], n[2], o[2]]]


flat_w = W - 2 * CORNER_R
rec_w, rec_h = flat_w - 2 * REC_SIDE, SL - 2 * REC_TB
in_w, in_h, in_r = rec_w - 2 * REC_CHAMFER, rec_h - 2 * REC_CHAMFER, REC_R - REC_CHAMFER
cut = mf.Manifold.batch_hull([slab(rrect(rec_w, rec_h, REC_R), 0, 0.1),
                              slab(rrect(in_w, in_h, in_r), -REC_CHAMFER - 0.02, -REC_CHAMFER)])
cut = cut + slab(rrect(in_w, in_h, in_r), -REC_DEPTH, -REC_CHAMFER + 0.01)
body = body - cut.transform(face_mat())

# ---- plaque (flat: z 0..PLAQUE_T, decoration on top)
pw, ph, pr = in_w - 2 * PLAQUE_CLEAR, in_h - 2 * PLAQUE_CLEAR, in_r - PLAQUE_CLEAR
plate = slab(rrect(pw, ph, pr), 0, PLAQUE_T)

# stethoscope icon in a 1-unit box: ear tips, two binaural tubes meeting at a Y, the tube loops down to the chest piece
th = np.linspace(0, 1, 40)
earL = [(-0.30, 1.00), (-0.34, 0.90)]
earR = [(0.30, 1.00), (0.34, 0.90)]
binL = [(-0.34, 0.90)] + [(-0.34 + 0.34 * t ** 1.3, 0.90 - 0.42 * t) for t in th[1:]]
binR = [(0.34, 0.90)] + [(0.34 - 0.34 * t ** 1.3, 0.90 - 0.42 * t) for t in th[1:]]
tube = [(0.0, 0.48 - 0.10 * t) for t in np.linspace(0, 1, 6)]
ang = np.linspace(np.pi, 2.15 * np.pi, 60)
loop = [(0.0, 0.38)] + [(0.18 + 0.18 * np.cos(a), 0.38 + 0.27 * np.sin(a)) for a in ang]
end = loop[-1]
drop = [end] + [(end[0] + 0.02 * t, end[1] - 0.16 * t) for t in np.linspace(0, 1, 8)[1:]]
SC, SW = 33.0, 1.8                      # icon height (mm), stroke width (mm)
steth = None
for pl in (earL, earR, binL, binR, tube, loop, drop):
    s_ = stroke(np.array(pl) * SC, SW)
    steth = s_ if steth is None else steth + s_
chest_c = np.array(drop[-1]) * SC + np.array([0, -3.4])
steth = (steth + mf.CrossSection.circle(4.2, 64).translate(chest_c) - mf.CrossSection.circle(2.6, 64).translate(chest_c)
         + mf.CrossSection.circle(1.4, 48).translate(chest_c))
for e in (earL[0], earR[0]):
    steth = steth + mf.CrossSection.circle(1.4, 32).translate(np.array(e) * SC)
sb = np.array(steth.bounds()).reshape(2, 2)

# name
fp = FontProperties(fname='Poppins-SemiBold.ttf')
tp = TextPath((0, 0), NAME, size=1.0, prop=fp)
te = tp.get_extents()
icon_w = sb[1, 0] - sb[0, 0]
GAP, MARG = 8.0, 9.0
avail_w = pw - 2 * MARG - icon_w - GAP
k = min(16.0 / te.height, avail_w / te.width)          # ink height up to 16 mm
name = mf.CrossSection([q for q in tp.to_polygons(closed_only=True)], mf.FillRule.EvenOdd).translate([-te.x0, -te.y0]).scale([k, k])
nw, nh = te.width * k, te.height * k

# ECG heartbeat line under the name, as wide as the name
ECG_H, ECG_W = 10.0, 1.4
xs = np.array([0, .30, .34, .37, .40, .43, .455, .48, .51, .54, .60, .64, .68, .72, 1.0])
ys = np.array([0, 0, .12, 0, 0, -.18, 1.0, -.38, 0, 0, .22, .24, .0, 0, 0])
ecg = stroke(np.c_[xs * nw, ys * ECG_H * 0.62], ECG_W)

# layout: icon left, name + ECG stacked to its right, whole group centred on the plaque
grp_w = icon_w + GAP + nw
x0 = -grp_w / 2
block_h = nh + 3.2 + ECG_H
y_name = block_h / 2 - nh
y_ecg = y_name - 3.2 - ECG_H * 0.62
steth = steth.translate([x0 - sb[0, 0], -(sb[0, 1] + sb[1, 1]) / 2])
name = name.translate([x0 + icon_w + GAP, y_name])
ecg = ecg.translate([x0 + icon_w + GAP, y_ecg + ECG_H * 0.62 * 0.38])
white = steth + name
BORDER_IN, BORDER_W = 3.2, 1.0                      # thin white frame just inside the plaque edge
frame = rrect(pw - 2 * BORDER_IN, ph - 2 * BORDER_IN, max(pr - BORDER_IN, 1.0)) - rrect(pw - 2 * BORDER_IN - 2 * BORDER_W, ph - 2 * BORDER_IN - 2 * BORDER_W, max(pr - BORDER_IN - BORDER_W, 0.6))
eb = np.array(ecg.bounds()).reshape(2, 2)
wb = np.array(white.bounds()).reshape(2, 2)
print(f'plaque {pw:.1f} x {ph:.1f} mm | name {nw:.1f} x {nh:.1f} mm | stethoscope {icon_w:.1f} x {sb[1, 1] - sb[0, 1]:.1f} mm | '
      f'ECG {eb[1, 0] - eb[0, 0]:.1f} x {eb[1, 1] - eb[0, 1]:.1f} mm')
allb = np.r_[wb, eb]
print('decoration x %.1f..%.1f (plaque +-%.1f), y %.1f..%.1f (plaque +-%.1f)' % (
    allb[:, 0].min(), allb[:, 0].max(), pw / 2, allb[:, 1].min(), allb[:, 1].max(), ph / 2))
lim_x, lim_y = pw / 2 - BORDER_IN - BORDER_W - 2.0, ph / 2 - BORDER_IN - BORDER_W - 1.5
assert allb[:, 0].min() > -lim_x and allb[:, 0].max() < lim_x and allb[:, 1].min() > -lim_y and allb[:, 1].max() < lim_y, 'decoration hits the frame'
white = white + frame
assert (white ^ ecg).area() < 1e-6, 'ECG touches the white parts'
white3 = slab(white, PLAQUE_T - 0.01, PLAQUE_T + RAISE)
ecg3 = slab(ecg, PLAQUE_T - 0.01, PLAQUE_T + RAISE)


def labelled(parts):
    ids, ms = {}, []
    for lab, m in parts:
        m = m.as_original()
        ids[m.original_id()] = lab
        ms.append(m)
    u_ = mf.Manifold.batch_boolean(ms, mf.OpType.Add) if len(ms) > 1 else ms[0]
    g = u_.to_mesh()
    V = np.asarray(g.vert_properties)[:, :3]
    F = np.asarray(g.tri_verts).reshape(-1, 3)
    lab = np.zeros(len(F), int)
    ri = np.asarray(g.run_index)
    ro = np.asarray(g.run_original_id)
    for i, oid in enumerate(ro):
        lab[ri[i] // 3:ri[i + 1] // 3] = ids[int(oid)]
    return trimesh.Trimesh(V, F, process=False), lab


plaque_m, plaque_l = labelled([(0, plate), (1, white3), (2, ecg3)])
body_m, body_l = labelled([(0, body)])
for nm, m in [('wedge', body_m), ('plaque', plaque_m)]:
    assert m.is_watertight and m.is_winding_consistent and m.is_volume, nm
    print(f'{nm}: {len(m.faces)} faces, {m.volume / 1000:.1f} cm3, extents {np.round(m.extents, 2)}, bodies {m.body_count}')
for k_ in range(3):
    print(f'  plaque {NAMES[k_]}: {(plaque_l == k_).sum()} faces')

# ---- print layout and export
gap = 8.0
body_off = np.array([BED[0], BED[1] + (ph + gap) / 2, 0])
plaque_off = np.array([BED[0], BED[1] - D / 2 + (ph + gap) / 2 - gap - ph / 2, 0])
lay = np.r_[body_m.bounds[:, 1] + body_off[1], plaque_m.bounds[:, 1] + plaque_off[1]]
xl = body_m.bounds[:, 0] + BED[0]
print(f'bed layout x {xl.min():.1f}..{xl.max():.1f}, y {lay.min():.1f}..{lay.max():.1f} (U1 bed 270 x 270)')
assert lay.min() > 2 and lay.max() < 268 and xl.min() > 2 and xl.max() < 268
CT = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
      '<Default Extension="config" ContentType="text/plain"/></Types>')
RELS = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
NOTES = (f'Snapmaker U1: desk name plate "{NAME}" (gift for the army-doctor couple).\n'
         f'Two objects, print together flat as laid out: wedge {W:.0f} x {D:.0f} x {H:.0f} mm and plaque {pw:.1f} x {ph:.1f} mm.\n'
         'T1 Royal Blue (wedge + plaque)  T2 Pure White (name + stethoscope)  T3 Red (ECG line). No pauses, no supports.\n'
         'After printing: glue the plaque into the pocket on the sloped front, name upright.\n')
os.makedirs('out', exist_ok=True)
path = 'out/Dr-Khyati-Dixit-nameplate-U1.3mf'


def obj_xml(oid, nm, m, lab):
    vs = ''.join(f'<vertex x="{a:.5f}" y="{b:.5f}" z="{c:.5f}"/>' for a, b, c in m.vertices)
    ts = ''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}" paint_color="{CODES[l]}"/>' for (a, b, c), l in zip(m.faces, lab))
    return f'<object id="{oid}" type="model" name="{nm}"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>'


model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
         'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
         f'<metadata name="Application">Figurine Colorize</metadata><metadata name="Title">Name plate {NAME}</metadata><resources>'
         + obj_xml(1, 'Name plate wedge', body_m, body_l) + obj_xml(2, f'Plaque {NAME}', plaque_m, plaque_l) + '</resources><build>'
         f'<item objectid="1" transform="1 0 0 0 1 0 0 0 1 {body_off[0]} {body_off[1]:.3f} 0"/>'
         f'<item objectid="2" transform="1 0 0 0 1 0 0 0 1 {plaque_off[0]} {plaque_off[1]:.3f} 0"/></build></model>')
with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('[Content_Types].xml', CT)
    z.writestr('_rels/.rels', RELS)
    z.writestr('3D/3dmodel.model', model)
    z.writestr('Metadata/project_settings.config', json.dumps({'filament_colour': COLS}))
    z.writestr('Metadata/README.txt', NOTES)
open('out/print-notes.txt', 'w').write(NOTES)
with zipfile.ZipFile(path) as z:
    s = z.read('3D/3dmodel.model').decode()
codes = re.findall(r'paint_color="([^"]+)"', s)
assert codes == [CODES[l] for l in body_l] + [CODES[l] for l in plaque_l]
print(path, os.path.getsize(path) // 1024, 'kB; codes', {c: codes.count(c) for c in CODES})
M = np.array(face_mat(out=-REC_DEPTH) + [[0, 0, 0, 1]])
inst = plaque_m.copy()
inst.apply_transform(M)
np.savez('out/assembled.npz', bv=body_m.vertices, bf=body_m.faces, pv=inst.vertices, pf=plaque_m.faces, pl=plaque_l)
