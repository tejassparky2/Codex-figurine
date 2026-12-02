"""Turn every object of a 3MF 180 degrees about Z, each about its own centre, in place on the plate.
Why: export3 stands the pairs with the fronts facing +Y (the back of the bed).  Bambu Studio's seam option "back"
then puts the seam on the front face.  Turned round, the fronts face the front of the bed and the "back" seam lands on
the inner faces (against the face and in the hair).  A rotation keeps every layer and island exactly the same.
usage: python rotz180.py in.3mf out.3mf
"""
import re
import sys
import zipfile

V = re.compile(rb'<vertex\s+x="([^"]+)"\s+y="([^"]+)"\s+z="([^"]+)"\s*/>')
OBJ = re.compile(rb"<object\b.*?</object>", re.S)


def turn(obj: bytes) -> bytes:
    xs, ys = [], []
    for m in V.finditer(obj):
        xs.append(float(m.group(1)))
        ys.append(float(m.group(2)))
    if not xs:
        return obj
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2

    def rep(m):
        x, y = float(m.group(1)), float(m.group(2))
        return b'<vertex x="%.6f" y="%.6f" z="%s"/>' % (2 * cx - x, 2 * cy - y, m.group(3))
    return V.sub(rep, obj)


src, dst = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        data = zi.read(it.filename)
        if it.filename.endswith(".model"):
            data = OBJ.sub(lambda m: turn(m.group(0)), data)
        zo.writestr(it, data)
print("turned", dst)
