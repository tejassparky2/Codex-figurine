import sys, time, json, numpy as np, r6, crop, fxq, importlib
import sp_bangle
part, at, src, out = sys.argv[1], [float(x) for x in sys.argv[2].split(',')], sys.argv[3], sys.argv[4]
d = r6.load(f'{src}/{part}.npz')
t = time.time()
d2, _ = crop.on_crop(d, at, 9.0, lambda s: sp_bangle.run(s, {"id": "b", "at": at})[0])
print('s', round(time.time() - t, 2))
for x in fxq.check({part: d2}, sys.argv[5].split(',')): print(x)
np.savez(out, v=d2['v'], f=d2['f'], l=d2['l'])
