"""Measure the 130 mm hiker (Hiker-U1-130mm.3mf; feet + both stick feet): bounds, the flat-bottom contact
patch and the top-down silhouette, in figurine coordinates (x right, y back, front faces -y). Writes fit.json + fit.png."""
import re, zipfile, json, numpy as np, cv2
SRC = r'C:/Users/tejas/Documents/figurines/projects/couple_army_doctor/fix_neon/Couple-army-doctor-U1-150mm-v6.3mf'
with zipfile.ZipFile(SRC) as z: s = z.read('3D/3dmodel.model')
v = np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"/>', s), float)
f = np.array(re.findall(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', s), int)
print('faces', len(f), 'bounds', v.min(0).round(2), v.max(0).round(2))
z0 = v[:, 2].min(); R = 4.0  # px per mm
lo = v[:, :2].min(0) - 2; hi = v[:, :2].max(0) + 2; W, H = np.ceil((hi - lo)*R).astype(int)
def raster(mask):
    im = np.zeros((H, W), np.uint8); P = ((v[f[mask]][:, :, :2] - lo)*R).round().astype(np.int32)
    cv2.fillPoly(im, list(P), 255); return im
tri_z = v[f][:, :, 2]
sil = raster(np.ones(len(f), bool))
out = {'z0': z0, 'bounds_min': v.min(0).tolist(), 'bounds_max': v.max(0).tolist()}
for name, dz in [('contact', 0.6), ('feet1p5', 1.5), ('feet4', 4.0)]:
    im = raster(tri_z.max(1) <= z0 + dz)
    im = cv2.morphologyEx(im, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    cs, _ = cv2.findContours(im, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cs = [c for c in cs if cv2.contourArea(c) > 4*R*R]
    polys = [(cv2.approxPolyDP(c, 0.4*R, True)[:, 0]/R + lo).round(2).tolist() for c in cs]
    pts = np.concatenate([np.array(p) for p in polys]); a = sum(cv2.contourArea(c) for c in cs)/R/R
    print(f'{name}: {len(polys)} patches, area {a:.0f} mm2, x {pts[:,0].min():.1f}..{pts[:,0].max():.1f}, y {pts[:,1].min():.1f}..{pts[:,1].max():.1f}')
    out[name] = polys
cs, _ = cv2.findContours(sil, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
out['silhouette'] = [(cv2.approxPolyDP(c, 0.5*R, True)[:, 0]/R + lo).round(2).tolist() for c in cs if cv2.contourArea(c) > 4*R*R]
json.dump(out, open('fit.json', 'w'))
vis = cv2.cvtColor(sil//3, cv2.COLOR_GRAY2BGR)
for name, col in [('feet4', (0, 160, 255)), ('feet1p5', (0, 255, 0)), ('contact', (255, 255, 255))]:
    for p in out[name]: cv2.fillPoly(vis, [((np.array(p) - lo)*R).astype(np.int32)], col)
cv2.imwrite('fit.png', cv2.flip(vis, 0))  # flip so +y (back) is up
