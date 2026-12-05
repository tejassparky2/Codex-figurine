import sys, json, time, numpy as np, r6, crop, fxq, sp_necklace, sp_earring
src, out = sys.argv[1], sys.argv[2]
feat = json.loads(sys.argv[3])
d = r6.load(f'{src}/bride.npz')
t = time.time()
d2, _ = crop.on_crop(d, feat['at'], feat.get('crop_r', 6), lambda s: (sp_earring if feat.get("type") == "earring" else sp_necklace).run(s, feat)[0])
print('s', round(time.time() - t, 2))
for x in fxq.check({'bride': d2}, ['r5.B1', 'r5.B2', 'r6.B1']): print(x)
np.savez(out, v=d2['v'], f=d2['f'], l=d2['l'])
