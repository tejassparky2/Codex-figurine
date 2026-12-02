"""Display base for the 130 mm hiker (owner 2026-11-27: "Base for hiker: Keep Climbing, Keep Smiling").
Copied from projects/family_portrait_compare/base/build_base.py; differences: text, auto base width, pocket from the
1.5 mm bottom outline (the bust bottom is not perfectly flat).

Same design as the Pretty Little Forever (garland couple) base: a low black wedge with rounded corners, a flat top
for the figure and a sloped front face carrying a plaque. The plaque prints flat and separately (crisp lettering,
three colours), then drops into a chamfered pocket on the slope and is glued.
  * plaque text: ONE YEAR OF US THREE, white, raised 0.85 mm, with a red modelled heart after it
  * the top has a 1.0 mm locating pocket shaped like the figure's flat bottom (measured by measure.py, +0.8 mm
    clearance so elephant's foot and support scars still drop in), centred so the whole top-down outline of the
    family sits on the top with a margin all round
Built with manifold3d (OpenSCAD 2021.01 on this machine has no textmetrics). Writes
  out/Hiker-base-Keep-Climbing-U1.3mf   base + plaque laid out flat, paint_color per triangle (T1 black, T2 white, T3 red)
  out/assembled.npz                 base + plaque installed + labels, for the preview renders
Run with the e3d venv python (manifold3d, trimesh)."""
import json, os, zipfile, re, numpy as np, trimesh
import manifold3d as mf
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties

LINES = ['Happy 10th year', 'Anniversary']   # owner 2026-11-27: Happy 10th year Anniversary
if os.environ.get('ONE_LINE'): LINES = ['Happy 10th year Anniversary']   # first (wide) version, owner wants it back 2026-11-27
OUT = os.environ.get('OUT', 'out'); os.makedirs(OUT, exist_ok=True)
TEXT = ' '.join(LINES)   # exactly as the owner wrote it (2026-11-27)
FONT = 'fonts/Poppins-SemiBold.ttf'
CAP_H = 9.5              # ink height of the whole line incl. ascenders/descenders, mm (mixed case)
RAISE = 0.85             # letters stand this proud of the plaque
SHOW_HEART = False      # owner rule: no heart unless asked for
SHOW_LOGO = False
LOGO_H, LOGO_GAP = 9.5, 3.0
HEART_W, HEART_H, HEART_GAP = 9.0, 7.6, 3.2
TEXT_MARGIN = 7.0        # clear plaque each side of the line

BASE_W, BASE_H, SETBACK, CORNER_R = None, 22.0, 14.5, 9.0   # owner 2026-11-27: 95x18 'very small' -> medium   # BASE_W chosen below
TOP_MARGIN = 9.0         # family outline to the top edges (front and back)
POCKET_DEPTH, POCKET_CLEAR = 1.0, 0.8
FLAT_TOP = bool(os.environ.get('FLAT_TOP'))   # owner 2026-11-30: no socket, feet glue on a plain flat top
if FLAT_TOP: POCKET_DEPTH = 0.0
REC_SIDE, REC_TB, REC_DEPTH, REC_CHAMFER, REC_R = 3.0, 0.9, 1.7, 0.8, 2.6
PLAQUE_CLEAR, PLAQUE_T = 0.35, 1.5
COLS = ['#0E0E10', '#F1ECE1', '#BB1E10']        # T1 Black, T2 Pure White, T3 Red (same spools as the family)
CODES = ['4', '8', '0C']
BED = (135.0, 135.0)

fit = json.load(open('fit.json'))
LINE_GAP, LINE_MARGIN = 1.4, 1.6
_ph = np.hypot(SETBACK, BASE_H) - 2*REC_TB - 2*REC_CHAMFER - 2*PLAQUE_CLEAR      # plaque height, known before the base
from matplotlib.path import Path as _MPath
from matplotlib.transforms import Affine2D as _Aff
def _line_path(L_):
    """Owner 2026-11-27: the 'th' after 10 small and raised (superscript), top aligned with the digits."""
    fp = FontProperties(fname=FONT); tp = lambda t: TextPath((0, 0), t, size=1.0, prop=fp)
    m = re.match(r'^(.*?\d+)(st|nd|rd|th)(.*)$', L_)
    if not m: return tp(L_)
    a, c = tp(m.group(1)), tp(m.group(3).lstrip())
    b = TextPath((0, 0), m.group(2), size=1.0, prop=FontProperties(fname='fonts/Poppins-Bold.ttf'))   # bold: strokes >= nozzle width when small
    SUP = 0.64; top = tp('10').get_extents().y1
    xb = a.get_extents().x1 + 0.04
    bt = b.transformed(_Aff().scale(SUP).translate(xb - b.get_extents().x0*SUP, top - b.get_extents().y1*SUP))
    xc = bt.get_extents().x1 + 0.28 if m.group(3).startswith(' ') else bt.get_extents().x1 + 0.04
    ct = c.transformed(_Aff().translate(xc - c.get_extents().x0, 0))
    return _MPath.make_compound_path(a, bt, ct)
_paths = [_line_path(L_) for L_ in LINES]
_allh = max(p_.get_extents().y1 for p_ in _paths) - min(p_.get_extents().y0 for p_ in _paths)  # common ink band
_k0 = (_ph - 2*LINE_MARGIN - (len(LINES) - 1)*LINE_GAP)/len(LINES)/_allh
if len(LINES) == 1: _k0 = CAP_H/_allh   # first version: 9.5 mm ink height, base 170 mm
_tw = max(p_.get_extents().width for p_ in _paths)*_k0
_lg = json.load(open('logo.json')) if SHOW_LOGO else None
LOGO_W = _lg['size_mm'][0]*LOGO_H/_lg['size_mm'][1] if SHOW_LOGO else 0.0
_tw += (LOGO_GAP + LOGO_W) if SHOW_LOGO else 0.0
_sil = np.concatenate([np.array(p) for p in fit['silhouette']]); _silw = np.ptp(_sil[:, 0])
BASE_W = float(np.ceil(max(_silw + 12, _tw + 2*4.0 + 2*(8.0 + 3.0 + 0.8 + 0.35)) / 5)*5)
BASE_W = 125.0   # owner: not too big, not too small (was 95)
if len(LINES) == 1: BASE_W = 170.0   # match the first delivered version exactly
print(f'text at {CAP_H} mm ink height is {_tw:.1f} mm wide; bust outline {_silw:.1f} mm wide -> base width {BASE_W:.0f} mm')
sil = np.concatenate([np.array(p) for p in fit['silhouette']])
smin, smax = sil.min(0), sil.max(0)
top_depth = (smax[1] - smin[1]) + 2*TOP_MARGIN
BASE_D = top_depth + SETBACK
assert smax[0] - smin[0] + 2*3 <= BASE_W, 'family outline wider than the base'
y_top_front = -BASE_D/2 + SETBACK; y_back = BASE_D/2
fig_dx = -(smin[0] + smax[0])/2
fig_dy = (y_top_front + y_back)/2 - (smin[1] + smax[1])/2
SL = np.hypot(SETBACK, BASE_H)

def rrect(w, h, r): return mf.CrossSection.square([w - 2*r, h - 2*r], True).offset(r, mf.JoinType.Round, circular_segments=64)
def slab(cs, z0, z1): return cs.extrude(z1 - z0).translate([0, 0, z0])

# ---- base wedge: hull of the bottom footprint and the set-back top footprint
bot = slab(rrect(BASE_W, BASE_D, CORNER_R), 0, 0.01)
top = slab(rrect(BASE_W, top_depth, CORNER_R).translate([0, SETBACK/2]), BASE_H - 0.01, BASE_H)
base = mf.Manifold.batch_hull([bot, top])

# local frame on the sloped face: X across, Y up the slope, Z outward
u = np.array([0, SETBACK, BASE_H])/SL; n = np.array([0, -BASE_H, SETBACK])/SL
c0 = np.array([0, -BASE_D/2 + SETBACK/2, BASE_H/2])
def face_mat(out=0.0):
    o = c0 + out*n
    return [[1, 0, 0, o[0]], [0, u[1], n[1], o[1]], [0, u[2], n[2], o[2]]]

flat_w = BASE_W - 2*CORNER_R
rec_w, rec_h = flat_w - 2*REC_SIDE, SL - 2*REC_TB
in_w, in_h, in_r = rec_w - 2*REC_CHAMFER, rec_h - 2*REC_CHAMFER, REC_R - REC_CHAMFER
# cutter in face frame: z from +0.1 (outside) down to -REC_DEPTH, chamfered entry
cut = mf.Manifold.batch_hull([slab(rrect(rec_w, rec_h, REC_R), 0, 0.1),
                              slab(rrect(in_w, in_h, in_r), -REC_CHAMFER - 0.02, -REC_CHAMFER)])
cut = cut + slab(rrect(in_w, in_h, in_r), -REC_DEPTH, -REC_CHAMFER + 0.01)
base = base - cut.transform(face_mat())

# locating pocket from the measured flat bottom
contact = mf.CrossSection([np.array(p, float) for p in fit['feet1p5']], mf.FillRule.NonZero).offset(POCKET_CLEAR, mf.JoinType.Round)
contact = contact.translate([fig_dx, fig_dy])
cb = np.array(contact.bounds()).reshape(2, 2)
assert cb[0, 1] >= y_top_front + 1.5 and cb[1, 1] <= y_back - 1.5 and abs(cb).max(0)[0] <= BASE_W/2 - 1.5, 'pocket runs off the top'
if not FLAT_TOP: base = base - slab(contact, BASE_H - POCKET_DEPTH, BASE_H + 1)

# ---- plaque (flat, local frame: z=0 bottom, z=PLAQUE_T top, text on top)
pw, ph, pr = in_w - 2*PLAQUE_CLEAR, in_h - 2*PLAQUE_CLEAR, in_r - PLAQUE_CLEAR
plate = slab(rrect(pw, ph, pr), 0, PLAQUE_T)

_y0 = min(p_.get_extents().y0 for p_ in _paths)
k = min(_k0, (pw - 2*4.0)/max(p_.get_extents().width for p_ in _paths))
lh = _allh*k; total_h = len(LINES)*lh + (len(LINES) - 1)*LINE_GAP
txt = None
for i, p_ in enumerate(_paths):
    cs = mf.CrossSection([q for q in p_.to_polygons(closed_only=True)], mf.FillRule.EvenOdd)
    e = p_.get_extents(); w_ = e.width*k
    cs = cs.translate([-e.x0, -_y0]).scale([k, k]).translate([-w_/2, total_h/2 - (i + 1)*lh - i*LINE_GAP])
    txt = cs if txt is None else txt + cs
tw, th = max(p_.get_extents().width for p_ in _paths)*k, total_h
heart_space = 0.0
t = np.linspace(0, 2*np.pi, 241)[:-1]
hx = 16*np.sin(t)**3; hy = 13*np.cos(t) - 5*np.cos(2*t) - 2*np.cos(3*t) - np.cos(4*t)
heart = mf.CrossSection([np.c_[hx, hy]], mf.FillRule.NonZero)
hb = np.array(heart.bounds()).reshape(2, 2)
heart = heart.translate(-hb[0]).scale([HEART_W/(hb[1, 0] - hb[0, 0]), HEART_H/(hb[1, 1] - hb[0, 1])])
row_w = tw + heart_space
heart = heart.translate([-row_w/2 + tw + HEART_GAP, -HEART_H/2])
if SHOW_LOGO:
    logo = mf.CrossSection([np.array(p_, float) for p_ in _lg['polys']], mf.FillRule.NonZero)
    lb_ = np.array(logo.bounds()).reshape(2, 2); ks = LOGO_H/(lb_[1, 1] - lb_[0, 1])
    logo = logo.translate(-lb_[0]).scale([ks, ks]).translate([-row_w/2 + tw + LOGO_GAP, -LOGO_H/2])
    txt = txt + logo
    print(f'logo {LOGO_W:.1f} x {LOGO_H} mm after the text, gap {LOGO_GAP} mm')
text3 = slab(txt, PLAQUE_T - 0.01, PLAQUE_T + RAISE)
heart3 = slab(heart, PLAQUE_T - 0.01, PLAQUE_T + RAISE)
print(f'base {BASE_W:.1f} x {BASE_D:.1f} x {BASE_H:.1f} mm, flat top depth {top_depth:.1f} mm, slope {np.degrees(np.arctan2(BASE_H, SETBACK)):.1f} deg')
print(f'bust placed at ({fig_dx:.2f}, {fig_dy:.2f}); outline x {smin[0]+fig_dx:.1f}..{smax[0]+fig_dx:.1f}, y {smin[1]+fig_dy:.1f}..{smax[1]+fig_dy:.1f} '
      f'(top y {y_top_front:.1f}..{y_back:.1f})')
print(f'plaque {pw:.1f} x {ph:.1f} x {PLAQUE_T} mm; text {tw:.1f} x {th:.1f} mm (scale {k:.3f}), heart {HEART_W} x {HEART_H} mm; '
      f'heart {"on" if SHOW_HEART else "off"}; side clearance {(pw - row_w)/2:.1f} mm, top/bottom {(ph - th)/2:.1f} mm')

def labelled(parts):
    """Union labelled parts; return trimesh + per-face label from the source part ids."""
    ids, ms = {}, []
    for lab, m in parts:
        m = m.as_original(); ids[m.original_id()] = lab; ms.append(m)
    u_ = mf.Manifold.batch_boolean(ms, mf.OpType.Add) if len(ms) > 1 else ms[0]
    g = u_.to_mesh()
    V = np.asarray(g.vert_properties)[:, :3]; F = np.asarray(g.tri_verts).reshape(-1, 3)
    lab = np.zeros(len(F), int); ri = np.asarray(g.run_index); ro = np.asarray(g.run_original_id)
    for i, oid in enumerate(ro): lab[ri[i]//3:ri[i+1]//3] = ids[int(oid)]
    m = trimesh.Trimesh(V, F, process=False)
    return m, lab

plaque_m, plaque_l = labelled([(0, plate), (1, text3)] + ([(2, heart3)] if SHOW_HEART else []))
base_m, base_l = labelled([(0, base)])
for nm, m in [('base', base_m), ('plaque', plaque_m)]:
    assert m.is_watertight and m.is_winding_consistent and m.is_volume, nm
    print(f'{nm}: {len(m.faces)} faces, {m.volume/1000:.1f} cm3, extents {np.round(m.extents, 2)}, bodies {m.body_count}')
for k_, nm in enumerate(['black plate', 'white letters', 'red heart']):
    print(f'  plaque {nm}: {(plaque_l == k_).sum()} faces')

# ---- print layout: base at the bed centre-back, plaque flat in front of it
gap = 8.0
base_off = np.array([BED[0], BED[1] + (ph + gap)/2, 0])
plaque_off = np.array([BED[0], BED[1] - BASE_D/2 + (ph + gap)/2 - gap - ph/2, 0])
lay = np.r_[base_m.bounds[:, 1] + base_off[1], plaque_m.bounds[:, 1] + plaque_off[1]]
print(f'bed layout y {lay.min():.1f}..{lay.max():.1f} (U1 bed 0..270)')
assert lay.min() > 2 and lay.max() < 268

os.makedirs('out', exist_ok=True)
CT = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
      '<Default Extension="config" ContentType="text/plain"/></Types>')
RELS = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
NOTES = ('Snapmaker U1: display base for the 150 mm army doctor couple, text "Happy 10th year Anniversary".\n'
         f'Two objects, print together, flat as laid out: base {BASE_W:.0f} x {BASE_D:.1f} x {BASE_H:.0f} mm and plaque {pw:.1f} x {ph:.1f} mm.\n'
         'T1 Black #0E0E10 (base and plaque)  T2 Pure White #F1ECE1 (letters)' + ('  T3 Red #BB1E10 (heart)' if SHOW_HEART else '') +
         '. No pauses, no supports.\n'
         'Plaque: glue into the pocket on the sloped front, letters upright. ' +
         ('Couple: plain flat top (no socket) - sand the feet flat, glue with Araldite, centred, facing the plaque.\n' if FLAT_TOP
          else 'Couple: glue their feet into the 1 mm pocket on top, facing the plaque.\n'))
path = OUT + '/Couple-army-doctor-base-10th-Anniversary' + ('-flat-top' if FLAT_TOP else '') + '-U1.3mf'
def obj_xml(oid, name, m, lab):
    vs = ''.join(f'<vertex x="{a:.5f}" y="{b:.5f}" z="{c:.5f}"/>' for a, b, c in m.vertices)
    ts = ''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}" paint_color="{CODES[l]}"/>' for (a, b, c), l in zip(m.faces, lab))
    return f'<object id="{oid}" type="model" name="{name}"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>'
model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
         'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
         '<metadata name="Application">Figurine Colorize</metadata><metadata name="Title">Army doctor couple base - Happy 10th year Anniversary</metadata>'
         '<resources>' + obj_xml(1, 'Couple base', base_m, base_l) + obj_xml(2, 'Plaque Happy 10th year Anniversary', plaque_m, plaque_l) +
         '</resources><build>'
         f'<item objectid="1" transform="1 0 0 0 1 0 0 0 1 {base_off[0]} {base_off[1]:.3f} 0"/>'
         f'<item objectid="2" transform="1 0 0 0 1 0 0 0 1 {plaque_off[0]} {plaque_off[1]:.3f} 0"/></build></model>')
with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('[Content_Types].xml', CT); z.writestr('_rels/.rels', RELS); z.writestr('3D/3dmodel.model', model)
    z.writestr('Metadata/project_settings.config', json.dumps({'filament_colour': COLS if SHOW_HEART else COLS[:2]}))
    z.writestr('Metadata/README.txt', NOTES)
open(OUT + '/print-notes.txt', 'w').write(NOTES)

# round trip: every triangle and code survives
with zipfile.ZipFile(path) as z: s = z.read('3D/3dmodel.model').decode()
codes = re.findall(r'paint_color="([^"]+)"', s)
assert len(codes) == len(base_m.faces) + len(plaque_m.faces)
assert codes == [CODES[l] for l in base_l] + [CODES[l] for l in plaque_l]
print(path, os.path.getsize(path)//1024, 'kB; codes', {c: codes.count(c) for c in CODES})

# assembled (for renders): plaque installed in the recess, text facing out
floor = -REC_DEPTH
M = np.array(face_mat(out=floor) + [[0, 0, 0, 1]])
inst = plaque_m.copy(); inst.apply_transform(M)
np.savez(OUT + '/assembled.npz', bv=base_m.vertices, bf=base_m.faces, pv=inst.vertices, pf=plaque_m.faces, pl=plaque_l,
         fig_off=np.array([fig_dx, fig_dy, BASE_H - POCKET_DEPTH]))
print(NOTES)
