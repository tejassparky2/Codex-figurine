"""GTA 6 / Vice City style display base for the velvet-blazer figurine (render chatgpt/velvet_gta6_base_v1.png).
Base: rounded block, pink sides, purple top platform (pink rim shows round it like the render's neon trim),
front pocket for a flat panel. Panel (printed flat, glued in the pocket): pink plate, orange horizon band,
yellow striped retro sun, two black palm trees in relief. No logo, no text (trademark).
One plate, U1: T1 Black, T2 Yellow -> PURPLE after the pause, T3 Pink, T4 Orange. Run with the e3d venv python."""
import os, json, zipfile, re, numpy as np, trimesh
import manifold3d as mf

W, D, H, R = 84.0, 58.0, 20.0, 9.0          # base block, mm
PLAT_IN, PLAT_H = 3.0, 1.2                   # purple top platform: inset from the edge, height
PW, PH, PT, PR = 62.0, 13.0, 1.6, 1.2        # panel plate
POCKET_CLEAR, POCKET_Z = 0.3, 9.0            # pocket centre height on the front face
RAISE_SUN, RAISE_PALM = 0.6, 1.0
PAUSE_Z = 10.0
COLS = ['#0E0E10', '#FFCC33', '#E86AA6', '#F28C28']     # T1 black, T2 yellow, T3 pink, T4 orange (start spools)
PURPLE = '#5B2C83'
CODES = ['4', '8', '0C', '1C']
BLACK, YELLOW, PINK, ORANGE = 0, 1, 2, 3
BED = (135.5, 136.0)
OUT = 'out'; os.makedirs(OUT, exist_ok=True)

def rrect(w, h, r): return mf.CrossSection.square([w - 2*r, h - 2*r], True).offset(r, mf.JoinType.Round, circular_segments=72)
def slab(cs, z0, z1): return cs.extrude(z1 - z0).translate([0, 0, z0])
def poly(P): return mf.CrossSection([np.asarray(P, float)], mf.FillRule.NonZero)

# ---------------- base block: 0.5 mm chamfer at the bottom (elephant foot), 1 mm at the top edge
base = mf.Manifold.batch_hull([slab(rrect(W - 1.0, D - 1.0, R - 0.5), 0, 0.01), slab(rrect(W, D, R), 0.5, H - 1.0),
                               slab(rrect(W - 2.0, D - 2.0, R - 1.0), H - 0.01, H)])
pk_w, pk_h = PW + 2*POCKET_CLEAR, PH + 2*POCKET_CLEAR
cut = slab(rrect(pk_w, pk_h, PR + POCKET_CLEAR), -1.0, PT)          # panel thickness deep: relief stands proud
# cutter frame: x across, y = height on the face, z into the base -> world (x, -D/2 + z, POCKET_Z + y)
cut = cut.transform([[1, 0, 0, 0], [0, 0, 1, -D/2], [0, 1, 0, POCKET_Z]])
base = base - cut
plat = slab(rrect(W - 2*PLAT_IN, D - 2*PLAT_IN, R - PLAT_IN), H - 0.01, H + PLAT_H)
assert POCKET_Z - pk_h/2 > 1.5 and POCKET_Z + pk_h/2 < H - 2.0

# ---------------- panel art (local x across, y up; plate centre at 0,0)
x0, x1 = -PW/2 + 1.5, PW/2 - 1.5
band = rrect(x1 - x0, 1.8, 0.3).translate([0, -4.5])                  # orange horizon band y -5.4..-3.6
HOR = -3.6
t = np.linspace(0, np.pi, 121); SUN_R = 8.8
sun = poly(np.c_[SUN_R*np.cos(t), HOR + SUN_R*np.sin(t)])
for y_lo, g in [(-2.7, 0.8), (-0.9, 0.7), (0.8, 0.6), (2.4, 0.5)]:               # retro stripes cut through the lower sun
    sun = sun - rrect(2*SUN_R + 2, g, 0.0).translate([0, y_lo + g/2])
sun = sun - rrect(40, 4, 0).translate([0, HOR - 2.0])                  # nothing below the horizon

def frond(base_pt, ang, L, wmax, droop):
    s = np.linspace(0, 1, 40); d = np.array([np.cos(ang), np.sin(ang)]); nrm = np.array([-d[1], d[0]])
    c = base_pt + np.outer(s*L, d) - np.outer(droop*L*s**2, [0, 1])
    tan = np.gradient(c, axis=0); tan /= np.linalg.norm(tan, axis=1)[:, None]; nn = np.c_[-tan[:, 1], tan[:, 0]]
    w = wmax*np.sin(np.pi*np.clip(s, 0.04, 1))**0.7*(1 - 0.55*s) + 0.25
    return poly(np.r_[c + nn*w[:, None]/2, (c - nn*w[:, None]/2)[::-1]])

def palm(xb, lean):
    s = np.linspace(0, 1, 50); top = np.array([xb + lean*2.8, 3.2])
    c = np.c_[xb + lean*2.8*s**1.6, HOR - 0.2 + (top[1] - HOR + 0.2)*s]
    tan = np.gradient(c, axis=0); tan /= np.linalg.norm(tan, axis=1)[:, None]; nn = np.c_[-tan[:, 1], tan[:, 0]]
    w = 1.7 - 0.7*s
    tr = poly(np.r_[c + nn*w[:, None]/2, (c - nn*w[:, None]/2)[::-1]])
    for a, L, dr in [(15, 6.4, 0.45), (50, 4.2, 0.3), (95, 2.4, 0.1), (135, 4.2, 0.3), (170, 6.4, 0.45), (-25, 4.4, 0.35), (205, 4.4, 0.35)]:
        aa = np.radians(a if lean > 0 else 180 - a)
        tr = tr + frond(top, aa, L, 1.45, dr)
    tr = tr + mf.CrossSection.circle(0.9, 32).translate(top)
    return tr
palms = palm(-20.0, -1) + palm(20.0, 1)
pb = np.array(palms.bounds()).reshape(2, 2)
assert pb[0, 0] > -PW/2 + 0.6 and pb[1, 0] < PW/2 - 0.6 and pb[1, 1] < PH/2 - 0.5, pb
band = band - palms; sun = sun - palms                                 # palms sit on top: cleanest colour edges

plate = slab(rrect(PW, PH, PR), 0, PT)
band3 = slab(band, PT - 0.01, PT + RAISE_SUN)
sun3 = slab(sun, PT - 0.01, PT + RAISE_SUN)
palm3 = slab(palms, PT - 0.01, PT + RAISE_PALM)

def labelled(parts):
    ids, ms = {}, []
    for lab, m in parts:
        m = m.as_original(); ids[m.original_id()] = lab; ms.append(m)
    u_ = mf.Manifold.batch_boolean(ms, mf.OpType.Add) if len(ms) > 1 else ms[0]
    g = u_.to_mesh(); V = np.asarray(g.vert_properties)[:, :3]; F = np.asarray(g.tri_verts).reshape(-1, 3)
    lab = np.zeros(len(F), int); ri = np.asarray(g.run_index); ro = np.asarray(g.run_original_id)
    for i, oid in enumerate(ro): lab[ri[i]//3:ri[i+1]//3] = ids[int(oid)]
    return trimesh.Trimesh(V, F, process=False), lab

base_m, base_l = labelled([(PINK, base), (YELLOW, plat)])   # platform printed by T2 after the pause = PURPLE
panel_m, panel_l = labelled([(PINK, plate), (ORANGE, band3), (YELLOW, sun3), (BLACK, palm3)])
for nm, m in [('base', base_m), ('panel', panel_m)]:
    assert m.is_watertight and m.is_winding_consistent and m.is_volume, nm
    print(f'{nm}: {len(m.faces)} faces, extents {np.round(m.extents, 2)}, bodies {m.body_count}')
assert panel_m.bounds[1, 2] < PAUSE_Z - 1 and base_m.bounds[1, 2] > PAUSE_Z
# T2 must be unused between the panel top and the platform: the pause sits in that gap
zc = base_m.triangles_center[:, 2]; assert zc[base_l == YELLOW].min() > H - 0.1

# ---------------- layout + 3MF
gap = 10.0
base_off = np.array([BED[0], BED[1] + (PH + gap)/2, 0])
panel_off = np.array([BED[0], BED[1] - D/2 + (PH + gap)/2 - gap - PH/2, 0])
NOTES = (f'Snapmaker U1: GTA 6 / Vice City style base. Two objects on one plate: base {W:.0f} x {D:.0f} x {H + PLAT_H:.1f} mm '
         f'and front panel {PW:.0f} x {PH:.0f} mm (prints flat, art facing up).\n'
         'LOAD: T1 Black (palms)  T2 Yellow (sun)  T3 Pink (base sides, panel)  T4 Orange (horizon band).\n'
         f'PAUSE at Z {PAUSE_Z:.1f} mm: T2 take out Yellow -> load PURPLE (top platform). The panel is finished by then.\n'
         'No supports. Glue the panel into the front pocket, sun up. Glue the figurine on the purple top.\n')
CT = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
      '<Default Extension="config" ContentType="text/plain"/></Types>')
RELS = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
def obj_xml(oid, name, m, lab):
    vs = ''.join(f'<vertex x="{a:.5f}" y="{b:.5f}" z="{c:.5f}"/>' for a, b, c in m.vertices)
    ts = ''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}" paint_color="{CODES[l]}"/>' for (a, b, c), l in zip(m.faces, lab))
    return f'<object id="{oid}" type="model" name="{name}"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>'
def write(path, cols):
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><metadata name="Title">GTA style base</metadata><resources>'
             + obj_xml(1, 'GTA base', base_m, base_l) + obj_xml(2, 'GTA front panel', panel_m, panel_l) + '</resources><build>'
             f'<item objectid="1" transform="1 0 0 0 1 0 0 0 1 {base_off[0]} {base_off[1]:.3f} 0"/>'
             f'<item objectid="2" transform="1 0 0 0 1 0 0 0 1 {panel_off[0]} {panel_off[1]:.3f} 0"/></build></model>')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', CT); z.writestr('_rels/.rels', RELS); z.writestr('3D/3dmodel.model', model)
        z.writestr('Metadata/project_settings.config', json.dumps({'filament_colour': cols})); z.writestr('Metadata/README.txt', NOTES)
    with zipfile.ZipFile(path) as z: s = z.read('3D/3dmodel.model').decode()
    codes = re.findall(r'paint_color="([^"]+)"', s); assert codes == [CODES[l] for l in base_l] + [CODES[l] for l in panel_l]
    print(path, os.path.getsize(path)//1024, 'kB', {c: codes.count(c) for c in CODES})
write(OUT + '/GTA-base-U1.3mf', COLS)
open(OUT + '/print-notes.txt', 'w').write(NOTES)

# assembled, finish colours, for the preview: panel stood up in the pocket (art facing -y)
cols = np.array([[14, 14, 16], [255, 204, 51], [232, 106, 166], [242, 140, 40], [91, 44, 131]], float)
bl = base_l.copy(); bl[base_l == YELLOW] = 4
inst = panel_m.copy()
inst.apply_transform(np.array([[1, 0, 0, 0], [0, 0, -1, -D/2 + PT], [0, 1, 0, POCKET_Z], [0, 0, 0, 1]], float))
np.savez(OUT + '/assembled.npz', v=np.r_[base_m.vertices, inst.vertices], f=np.r_[base_m.faces, panel_m.faces + len(base_m.vertices)],
         rgb=np.r_[cols[bl], cols[panel_l]])
print(NOTES)
