"""Paint support BLOCKERS on the wand tunnel walls of the elf figure READY 3MF (2026-12-11).
Matched by position (the READY object = parts/<npz> + a translation), so face order does not matter.
usage: a20_block_tunnel.py READY.3mf parts.npz"""
import re, sys, zipfile, os
import numpy as np
C0 = np.array([-12.70355488, -20.50539084, 90.17552636]); AX = np.array([-0.09700185, -0.13020093, 0.98673115]); AX /= np.linalg.norm(AX)
src, npz = sys.argv[1:3]
zi = zipfile.ZipFile(src); name = [n for n in zi.namelist() if n.startswith("3D/Objects/") and n.endswith(".model")][0]
xml = zi.read(name)
VV = np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', xml), float)
tri_re = re.compile(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"([^/]*)/>'); tris = tri_re.findall(xml)
FF = np.array([[int(a), int(b), int(c)] for a, b, c, _ in tris])
V = np.load(npz)["v"]; W = VV - (VV.min(0) - V.min(0))
C = W[FF].mean(1); d = C - C0; t = d @ AX; rad = d - np.outer(t, AX); rr = np.linalg.norm(rad, axis=1)
N = np.cross(W[FF[:, 1]] - W[FF[:, 0]], W[FF[:, 2]] - W[FF[:, 0]]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-30
sel = (rr < 2.8) & ((N * rad).sum(1) / (rr + 1e-9) < -0.3) & (t > -60) & (t < 0)
it = iter(sel)
def sub(m):
    rest = m.group(4)
    if next(it):
        rest = re.sub(rb'\s*paint_supports="[^"]*"', b"", rest) + b' paint_supports="8"'
    return b'<triangle v1="' + m.group(1) + b'" v2="' + m.group(2) + b'" v3="' + m.group(3) + b'"' + rest + b"/>"
new = tri_re.sub(sub, xml); tmp = src + ".tmp"
with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zo:
    for info in zi.infolist():
        zo.writestr(info, new if info.filename == name else zi.read(info.filename))
zi.close(); os.replace(tmp, src)
print(f"tunnel blockers {int(sel.sum())} faces (median r {np.median(rr[sel]):.2f} mm); enforcers kept {new.count(b'paint_supports=\"4\"')}")
