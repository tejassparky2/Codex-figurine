"""shift.py IN.3mf OUT.3mf DX DY : move the figure on the plate (its item transform), nothing else."""
import re, sys, zipfile
a, b, dx, dy = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]); zi = zipfile.ZipFile(a)
def mv(m): q = m[2].split(); q[9] = f"{float(q[9]) + dx:.6f}"; q[10] = f"{float(q[10]) + dy:.6f}"; return m[1] + " ".join(q) + m[3]
with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        x = zi.read(it.filename)
        if it.filename == "3D/3dmodel.model": x, n = re.subn(r'(<item [^>]*transform=")([^"]+)(")', mv, x.decode()); x = x.encode(); print("item moved", n)
        if it.filename == "Metadata/model_settings.config": x, n = re.subn(r'(<assemble_item [^>]*transform=")([^"]+)(")', mv, x.decode()); x = x.encode(); print("assemble moved", n)
        zo.writestr(it, x)
