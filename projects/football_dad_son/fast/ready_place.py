"""Move the figurine and the prime (wipe) tower apart in a READY .3mf (Orca 'gcode path conflicts found between
WipeTower and <object>'). usage: ready_place.py in.3mf out.3mf DX DY TOWER_X TOWER_Y"""
import sys, zipfile, re, json
src, dst, dx, dy, tx, ty = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:7])
zi = zipfile.ZipFile(src); zo = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
for it in zi.infolist():
    data = zi.read(it.filename)
    if it.filename == '3D/3dmodel.model':
        def mv(m):
            t = m.group(1).split(); t[9] = f'{float(t[9]) + dx:.6f}'; t[10] = f'{float(t[10]) + dy:.6f}'
            return f'transform="{" ".join(t)}"'
        data = re.sub(r'(?<=<item )(.*?)transform="([^"]+)"', lambda m: m.group(1) + mv(re.match(r'(.*)', m.group(2))), data.decode()).encode()
    elif it.filename == 'Metadata/project_settings.config':
        c = json.loads(data); c['wipe_tower_x'] = [f'{tx:g}']; c['wipe_tower_y'] = [f'{ty:g}']
        data = json.dumps(c, indent=4).encode()
    zo.writestr(it, data)
zo.close(); print('moved object by', dx, dy, '; tower at', tx, ty)
