import sys, time, json, numpy as np, r6, crop, fxq
import sp_limb, sp_bangle
src, out = sys.argv[1], sys.argv[2]
cfg = json.loads(open('small_parts.json').read())
feat = [f for f in cfg['features'] if f['id'] == sys.argv[3]][0]
d = r6.load(f'{src}/{feat["part"]}.npz')
t = time.time()
d2, _ = crop.on_crop(d, feat.get('crop_at', feat['at']), feat.get('crop_r', 12), lambda s: sp_limb.run(s, feat)[0])
print('limb s', round(time.time() - t, 2))
if len(sys.argv) > 4:
    bf = [f for f in cfg['features'] if f['id'] == sys.argv[4]][0]
    t = time.time()
    d2, _ = crop.on_crop(d2, bf.get('crop_at', bf['at']), bf.get('crop_r', 9), lambda s: sp_bangle.run(s, bf)[0])
    print('bangle s', round(time.time() - t, 2))
for x in fxq.check({feat['part']: d2}, ['r5.N5', 'r5.B', 'r6.B', 'r5.S', 'r6.S']): print(x)
np.savez(out, v=d2['v'], f=d2['f'], l=d2['l'])
