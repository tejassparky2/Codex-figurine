"""Export the leak-fixed couple (fixed.npz) as Snapmaker U1 paint_color 3MFs, with Gemini's head + pause plan
(white loaded the whole print, never swapped) and every pause gap asserted >= 0.5 mm.
  Heads at start: T1 Black, T2 Yellow, T3 Pure White, T4 Apricot Skin
  PAUSE 1 7.77 mm  T4 Apricot -> Army Green     PAUSE 2 30.00 mm T1 Black -> Apricot Skin
  PAUSE 3 85.56 mm T2 Yellow -> Black
Yellow above pause 3 prints white (T3) and is hand-painted. Labels: 0 skin 1 black 2 white 3 green 4 yellow."""
import json, re, zipfile, numpy as np, trimesh
import os
TILT = -39.0                                  # owner's G-code 2026-11-28: tilted face-up 39 deg about X (fitted to 1.5 mm)
PA, PB, GAP = 30.00, 67.37, 0.5              # pause A: T1 black -> skin ; pause B: T2 yellow -> black (no pause on T3/T4)
z = np.load(os.environ.get('SRC', 'fixed14.npz')); V, F, L = z['v'].astype(float), z['f'], z['l'].astype(int)
a = np.radians(TILT); R = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
V = (V - V.mean(0)) @ R.T; V[:, 2] -= V[:, 2].min()
h = V[F][:, :, 2]; lo, hi = h.min(1), h.max(1)
T = np.full(len(F), -1)
T[L == 2] = 2                                                   # white: T3 whole print
T[L == 3] = 3                                                   # green: T4 whole print (loaded at the start)
T[(L == 1) & (lo < PA)] = 0; T[(L == 1) & (lo >= PA)] = 1       # black: T1 shoes before A, T2 hair/tie/brows after B
ank = (L == 0) & (hi < 20.0)
T[ank] = 1                                                      # her ankles print yellow with the leggings (T2)
T[(L == 0) & ~ank] = 0                                          # skin: T1 after pause A
T[(L == 4) & (hi <= PB - GAP)] = 1; T[(L == 4) & (hi > PB - GAP)] = 2   # yellow: T2 below B, above prints white + hand-paint
assert (T >= 0).all()
checks = [('T1 black -> skin', (T == 0) & (L == 1), (T == 0) & (L == 0), PA),
          ('T2 yellow -> black', (T == 1) & (L == 4) | ((T == 1) & ank), (T == 1) & (L == 1), PB)]
for nm, before, after, p in checks:
    print('%-20s before ends %.2f  | pause %.2f |  after starts %.2f' % (nm, hi[before].max(), p, lo[after].min()))
    assert hi[before].max() <= p - GAP and lo[after].min() >= p + GAP, nm
CODES = np.array(['4', '8', '0C', '1C', '2C', '3C'])
FINISH = ['#E6BAA8', '#0E0E10', '#F1ECE1', '#2E4A2C', '#FFCC33']   # owner 2026-11-28: no lipstick (lips stay skin)
TOOLS = ['#0E0E10', '#FFCC33', '#F1ECE1', '#2E4A2C']   # tilt plan: T4 = Army Green from the start
V = V - [*(V[:, :2].min(0) + V[:, :2].max(0)) / 2, V[:, 2].min()]
CT = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
      '<Default Extension="config" ContentType="text/plain"/></Types>')
RELS = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
def write(path, lab, cols, title):
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as out:
        out.writestr('[Content_Types].xml', CT); out.writestr('_rels/.rels', RELS)
        with out.open('3D/3dmodel.model', 'w') as fp:
            fp.write(('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
                      'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
                      f'<metadata name="Application">Figurine Colorize</metadata><metadata name="Title">{title}</metadata>'
                      '<resources><object id="1" type="model" name="Army officer and doctor"><mesh><vertices>').encode())
            for i in range(0, len(V), 40000): fp.write(''.join(f'<vertex x="{a:.6f}" y="{b:.6f}" z="{c:.6f}"/>' for a, b, c in V[i:i+40000]).encode())
            fp.write(b'</vertices><triangles>')
            for i in range(0, len(F), 40000): fp.write(''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}" paint_color="{p}"/>' for (a, b, c), p in zip(F[i:i+40000], CODES[lab[i:i+40000]])).encode())
            fp.write(b'</triangles></mesh></object></resources><build><item objectid="1" transform="1 0 0 0 1 0 0 0 1 135.5 136 0"/></build></model>')
        out.writestr('Metadata/project_settings.config', json.dumps({'filament_colour': cols}))
    zz = zipfile.ZipFile(path); s = zz.read('3D/3dmodel.model')
    ps = np.array(re.findall(rb'paint_color="([^"]+)"', s), 'U'); assert np.array_equal(ps, CODES[lab])
    mm = trimesh.Trimesh(V, F, process=False)
    print(path, len(F), 'faces | size', np.round(mm.extents, 2), '| watertight', mm.is_watertight)
write('Couple-army-doctor-U1-150mm-v7-TILT39.3mf', T, TOOLS, 'Army officer + doctor - Snapmaker U1, pre-tilted 39 deg face-up')

area = trimesh.Trimesh(V, F, process=False).area_faces
print('hand-paint yellow (printed white, above %.2f tilted): %.1f mm2' % (PB - GAP, area[(L == 4) & (hi > PB - GAP)].sum()))
print('ankles printed yellow: %.1f mm2' % area[ank].sum())

