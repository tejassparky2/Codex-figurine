import sys, numpy as np
sys.path.insert(0, "scripts")
import mesh3mf
t = mesh3mf.read_3mf("projects/family_portrait_compare/output_r2/versions/r3-before-28nov/Family-00025-U1-150mm.3mf")
m = t.meshes[0]
codes = np.array(m.paint_codes if m.paint_codes is not None else [""] * len(m.triangles))
u, cnt = np.unique(codes, return_counts=True)
print(len(t.meshes), m.vertices.shape, m.triangles.shape, dict(zip(u, cnt)), t.filament_colour, t.build_items[:2])
lab = np.zeros(len(codes), int)
for i, k in enumerate(["", "8", "0C", "1C"]):
    lab[codes == k] = i
lab[codes == "4"] = 0
V, F = m.vertices, m.triangles
print(V.min(0), V.max(0))
np.savez("C:/Users/tejas/AppData/Local/Temp/claude/593baead25c5560b/b1598c72-b507-4be4-be8a-88c75ece836f/scratchpad/ss/r3.npz", v=V, f=F, l=lab)
