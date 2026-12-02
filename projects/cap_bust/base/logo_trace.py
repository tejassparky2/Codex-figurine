"""Trace the Puma cat outline from the bust's own chest logo (white faces on the blue shirt, front, below the chin),
projected onto the front plane. Writes logo.json (outline polygons in mm, x right, z up, origin at the bottom-left)
and logo_trace.png. The logo then matches the one already printed on the bust."""
import re, zipfile, json, numpy as np, cv2
with zipfile.ZipFile('../out/Cap-bust-U1-120mm_as-exported.3mf') as z: s = z.read('3D/3dmodel.model')
v = np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"/>', s), float)
f = np.array(re.findall(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', s), int)
c = np.array(re.findall(rb'paint_color="([^"]+)"', s))
t = v[f]; cen = t.mean(1)
sel = (c == b'0C') & (cen[:, 2] < 70) & (cen[:, 1] < -5)
print('white faces on the shirt front:', sel.sum(), 'x', cen[sel, 0].min().round(1), cen[sel, 0].max().round(1), 'z', cen[sel, 2].min().round(1), cen[sel, 2].max().round(1))
R = 40.0
lo = np.array([cen[sel, 0].min() - 2, cen[sel, 2].min() - 2]); hi = np.array([cen[sel, 0].max() + 2, cen[sel, 2].max() + 2])
W, H = np.ceil((hi - lo)*R).astype(int)
im = np.zeros((H, W), np.uint8)
P = ((t[sel][:, :, [0, 2]] - lo)*R); P[:, :, 1] = H - P[:, :, 1]
cv2.fillPoly(im, list(P.round().astype(np.int32)), 255)
im = cv2.morphologyEx(im, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
n, lab, st, _ = cv2.connectedComponentsWithStats(im)
keep = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]); im = np.where(lab == keep, 255, 0).astype(np.uint8)
im = np.where(cv2.GaussianBlur(im.astype(np.float32), (0, 0), 0.15*R) > 127, 255, 0).astype(np.uint8)  # smooth the faceted edge
cs, hier = cv2.findContours(im, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
polys = []
for cc in cs:
    if cv2.contourArea(cc) < 0.05*R*R: continue
    a = cv2.approxPolyDP(cc, 0.02*R, True)[:, 0].astype(float)/R
    a[:, 1] = H/R - a[:, 1]; polys.append(a.tolist())
allp = np.concatenate([np.array(p) for p in polys]); mn = allp.min(0)
polys = [(np.array(p) - mn).round(3).tolist() for p in polys]
ext = np.ptp(allp, 0); print('logo', len(polys), 'contours, size', ext.round(2), 'mm, area', (im > 0).sum()/R/R, 'mm2')
json.dump({'polys': polys, 'size_mm': ext.tolist()}, open('logo.json', 'w'))
cv2.imwrite('logo_trace.png', 255 - im)
