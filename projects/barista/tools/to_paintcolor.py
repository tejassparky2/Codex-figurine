"""Owner 2026-11-21: barista 3MF imports uncoloured in Snapmaker Orca. The file used <m:colorgroup> per-triangle p1
indices, which Orca does not read as filament paint. Rewrite with Orca/Bambu paint_color codes and filament colours.
Tool order (as told to the owner): T1 Pure White, T2 dark chocolate brown, T3 Black, T4 Apricot (skin)."""
import sys, zipfile, re, json, numpy as np, trimesh
src, dst = sys.argv[1], sys.argv[2]
s = zipfile.ZipFile(src).read('3D/3dmodel.model')
cg = re.findall(rb'<m:color color="#([0-9A-Fa-f]{6})', s); print('colorgroup', cg)
V = np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', s), float)
T = np.array(re.findall(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)" p1="(\d+)"', s), int); F, P = T[:, :3], T[:, 3]
name = re.search(rb'<object [^>]*name="([^"]+)"', s).group(1).decode()
# colorgroup order: white, brown, skin, black  ->  tools T1 white, T2 brown, T3 black, T4 apricot
order = {b'F4F2ED': 0, b'3B281D': 1, b'1C1C1C': 2, b'E8A87C': 3}
tool = np.array([order[c.upper()] for c in cg])[P]
TOOLS = ['#F1ECE1', '#3B281D', '#0E0E10', '#E6BAA8']
CODES = np.array(['4', '8', '0C', '1C'])
V = V - [*(V[:, :2].min(0) + V[:, :2].max(0)) / 2, V[:, 2].min()]       # centred, standing on z = 0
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
        fp.write(b'</triangles></mesh></object></resources><build><item objectid="1" transform="1 0 0 0 1 0 0 0 1 135 135 0"/></build></model>')
    out.writestr('Metadata/project_settings.config', json.dumps({'filament_colour': TOOLS}))
z = zipfile.ZipFile(dst); assert z.testzip() is None; s2 = z.read('3D/3dmodel.model')
ps = np.array(re.findall(rb'paint_color="([^"]+)"', s2), 'U'); assert np.array_equal(ps, CODES[tool])
m = trimesh.Trimesh(V, F, process=False)
print(dst, len(F), 'faces | size', np.round(m.extents, 2), '| watertight', m.is_watertight, '| bodies', m.body_count,
      '| faces per tool', dict(zip(TOOLS, np.round(100 * np.bincount(tool, minlength=4) / len(F), 2).tolist())))
