import sys, json, numpy as np, r6, crop, speed, sp_limb
cfg = json.loads(open('small_parts.json').read()); feat = [f for f in cfg['features'] if f['id'] == sys.argv[2]][0]
d = r6.load(f'{sys.argv[1]}/{feat["part"]}.npz')
cen = speed.face_geometry(d["v"], d["f"])[0]
Vs, Fs, fid, vid = speed.crop(d["v"], d["f"], feat['crop_at'], feat['crop_r'], cen)
sub = {"v": Vs, "f": Fs.astype(np.int64)}
for k in crop.PER_FACE: sub[k] = d[k][fid]
r0 = crop._open_edges(sub['f'])
out, inf = sp_limb.run(sub, feat, log=lambda *a: None)
r1 = crop._open_edges(out['f'])
diff = r0 ^ r1
P = np.array([out['v'][list(e)].mean(0) for e in diff])
print(len(diff)); print(P.round(2))
