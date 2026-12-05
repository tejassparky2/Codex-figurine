"""try_feat.py SRC_DIR OUT.npz FEATURE_ID [json overrides] [--chain id,id]: run features (from small_parts.json, with
overrides for the named one) on a part of SRC_DIR, save the full part (all fields) to OUT.npz, print fixtures."""
import sys, json, time, importlib, numpy as np, r6, crop, fxq, small_parts
a = sys.argv[1:]; chain = []
if '--chain' in a: i = a.index('--chain'); chain = a[i + 1].split(','); del a[i:i + 2]
src, out, fid = a[0], a[1], a[2]; ov = json.loads(a[3]) if len(a) > 3 else {}
cfg = {f['id']: f for f in json.load(open('small_parts.json'))['features']}
ids = chain + [fid] if fid not in chain else chain
part = cfg[fid]['part']; d = r6.load(f'{src}/{part}.npz')
for i in ids:
    ft = dict(cfg[i]); ft.update(ov if i == fid else {})
    mod = importlib.import_module(small_parts.MODULES[ft['type']])
    t = time.time()
    d, _ = crop.on_crop(d, ft.get('crop_at', ft['at']), ft.get('crop_r', 12), lambda s, ft=ft, mod=mod: mod.run(s, ft, log=lambda *x: None)[0], log=lambda *x: None)
    print(i, round(time.time() - t, 2), 's')
r6.save(out, d)
for x in fxq.check({part: d}, ['r5', 'r6']): 
    if x[1] != 'PASS' or any(x[0].startswith(p) for p in ('r5.N5', 'r5.B', 'r6.B5', 'r6.B6', 'r5.S4', 'r5.G9', 'r5.N6', 'r5.S6', 'r6.G7', 'r5.G7', 'r6.G5', 'r5.N7')): print(x)
