"""Write the round-3 barista (tools/r3.npz from fix_r3.py) as an Orca / Snapmaker paint_color 3MF.
Tools: T1 Pure White, T2 dark chocolate brown, T3 Black, T4 Apricot (skin)."""
import zipfile, re, json, numpy as np, trimesh
import os; z = np.load(os.environ.get('SRC', 'tools/r3.npz')); V, F, L = z['v'].astype(float), z['f'], z['l'].astype(int)
tool = np.array([0, 1, 3, 2])[L]                      # labels 0 white 1 brown 2 skin 3 black -> T1 T2 T4 T3
TOOLS = ['#F1ECE1', '#3B281D', '#0E0E10', '#E6BAA8']; CODES = np.array(['4', '8', '0C', '1C'])
V = V - [*(V[:, :2].min(0) + V[:, :2].max(0)) / 2, V[:, 2].min()]
name = 'Barista, black hair, Snapmaker U1, 150mm'; dst = 'Barista-U1-150mm-paint.3mf'
CT = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
      '<Default Extension="config" ContentType="text/plain"/></Types>')
RELS = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as out:
    out.writestr('[Content_Types].xml', CT); out.writestr('_rels/.rels', RELS)
    with out.open('3D/3dmodel.model', 'w') as fp:
        fp.write(('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
                  'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
                  f'<metadata name="Application">Figurine Colorize</metadata><metadata name="Title">{name}</metadata>'
                  f'<resources><object id="1" type="model" name="{name}"><mesh><vertices>').encode())
        for i in range(0, len(V), 40000): fp.write(''.join(f'<vertex x="{a:.6f}" y="{b:.6f}" z="{c:.6f}"/>' for a, b, c in V[i:i+40000]).encode())
        fp.write(b'</vertices><triangles>')
        for i in range(0, len(F), 40000): fp.write(''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}" paint_color="{p}"/>' for (a, b, c), p in zip(F[i:i+40000], CODES[tool[i:i+40000]])).encode())
        fp.write(b'</triangles></mesh></object></resources><build><item objectid="1" transform="1 0 0 0 1 0 0 0 1 135.5 136 0"/></build></model>')
    out.writestr('Metadata/project_settings.config', json.dumps({'filament_colour': TOOLS}))
zz = zipfile.ZipFile(dst); assert zz.testzip() is None; s2 = zz.read('3D/3dmodel.model')
ps = np.array(re.findall(rb'paint_color="([^"]+)"', s2), 'U'); assert np.array_equal(ps, CODES[tool])
m = trimesh.Trimesh(V, F, process=False)
print(dst, len(F), 'faces | size', np.round(m.extents, 2), '| area % per tool', dict(zip(TOOLS, np.round(100 * np.bincount(tool, weights=m.area_faces, minlength=4) / m.area, 2).tolist())))
