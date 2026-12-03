"""Cap bust, 120 mm, Snapmaker U1: 4 heads, no pauses, no hand-paint. Writes out/Cap-bust-U1-120mm.3mf with Orca
paint_color codes, placed at the U1 bed centre, then re-opens it and checks geometry and every decoded label.
Heads: T1 Apricot (skin), T2 Black (hair, brows, eyes, cap logo), T3 Pure White (cap, teeth, eye whites, chest logo),
T4 Royal Blue (shirt)."""
import json, re, zipfile, os, numpy as np, trimesh
MESH = os.environ.get('MESH', 'r2/cs3.npz')
z = np.load(MESH); V, F = z['v'], z['f']; lab = z['l'].astype(int)
CODES = np.array(['4', '8', '0C', '1C'])
COLS = ['#E6BAA8', '#0E0E10', '#F1ECE1', '#01387B']
NAMES = ['Apricot (skin)', 'Black (hair, brows, eyes, cap logo)', 'Pure White (cap, teeth, eye whites, chest logo)', 'Royal Blue (shirt)']
CT = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
      '<Default Extension="config" ContentType="text/plain"/></Types>')
RELS = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
BED = (135.5, 136.0)
NOTES = ('Snapmaker U1 project: cap bust, 120 mm tall, scale 100%. Four heads, no pauses, no hand-painting:\n' +
         '\n'.join(f'T{i+1} {nm} {hx}' for i, (nm, hx) in enumerate(zip(NAMES, COLS))) + '\n'
         'Print tilted back -34.5 deg about X (face toward the sky) so tree supports land on the back and shoulders, never the '
         'face; support the cap brim underside. Select your real U1 printer, nozzle and PLA+ presets in Snapmaker Orca.\n')
path = 'out/Cap-bust-U1-120mm.3mf'; os.makedirs('out', exist_ok=True)
with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as out:
    out.writestr('[Content_Types].xml', CT); out.writestr('_rels/.rels', RELS)
    with out.open('3D/3dmodel.model', 'w') as fp:
        fp.write(('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
                  'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
                  '<metadata name="Application">Figurine Colorize</metadata><metadata name="Title">Cap bust - Snapmaker U1</metadata>'
                  '<resources><object id="1" type="model" name="Cap bust"><mesh><vertices>').encode())
        for i in range(0, len(V), 40000): fp.write(''.join(f'<vertex x="{a:.6f}" y="{b:.6f}" z="{c:.6f}"/>' for a, b, c in V[i:i+40000]).encode())
        fp.write(b'</vertices><triangles>')
        for i in range(0, len(F), 40000): fp.write(''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}" paint_color="{p}"/>' for (a, b, c), p in zip(F[i:i+40000], CODES[lab[i:i+40000]])).encode())
        fp.write(f'</triangles></mesh></object></resources><build><item objectid="1" transform="1 0 0 0 1 0 0 0 1 {BED[0]} {BED[1]} 0"/></build></model>'.encode())
    out.writestr('Metadata/project_settings.config', json.dumps({'filament_colour': COLS}))
    out.writestr('Metadata/README.txt', NOTES)
with zipfile.ZipFile(path) as zz:
    assert zz.testzip() is None; s = zz.read('3D/3dmodel.model')
vs = np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"/>', s), float)
fs = np.array(re.findall(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', s), int)
ps = np.array(re.findall(rb'paint_color="([^"]+)"', s), 'U')
mm = trimesh.Trimesh(vs, fs, process=False); area = mm.area_faces
assert np.array_equal(ps, CODES[lab]) and len(fs) == len(F)
assert mm.is_watertight and mm.is_winding_consistent and mm.is_volume and np.all(np.bincount(mm.edges_unique_inverse) == 2)
print(path, len(fs), 'faces | size', np.round(mm.extents, 2), 'mm | bodies', mm.body_count)
for k, nm in enumerate(NAMES): print('  T%d %-48s %8.1f mm2  %5.1f%%' % (k + 1, nm, area[lab == k].sum(), 100*area[lab == k].sum()/area.sum()))
open('out/print-notes.txt', 'w').write(NOTES); print(NOTES)
