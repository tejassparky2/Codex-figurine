"""dev: g5 variants on the r7 groom crop (G5_C r 9) -> wiggle at fixture r7-groom-3 + black added"""
import sys, time
sys.path.insert(0, '.')
import numpy as np, r6, crop, fxq
import g8_spots as S
from pipeline import fixtures as FX
d0 = r6.load('../color_r7/out/groom.npz')
circ = FX.load('circles_all_r7.json')
circ['fixtures'] = [f for f in circ['fixtures'] if f['part'] == 'groom' if any(k in f['id'] for k in ('groom-3', 'N1', 'r6.G1', 'S1', 'G5 jaw', 'G2 cheek'))]
import speed
for kw in [dict(j_sigma=js, j_r=jr, blend_r=br) for (js, jr, br) in [(0.6, 2.5, 2.5), (0.6, 2.5, 1.8)]]:
    t = time.time(); box = {}
    def f(s):
        s2, info = S.g5(s, log=lambda *a: None, **kw); box['i'] = info; return s2
    d, _ = crop.on_crop(d0, tuple(S.G5_C), 9.0, f, log=lambda *a: None)
    V = d['v'].astype(np.float64); F = d['f'].astype(np.int64)
    P = [('groom', V, F, d['l'].astype(np.int16), speed.face_geometry(V, F)[0])]
    rows, fail = fxq.check(P, circ)
    print(kw, box['i']['black_added_mm2'], round(time.time() - t, 1), 's')
    for r in rows:
        b = r.get('boundaries', {}).get('skin|black', {})
        print('   ', r['status'], r['id'][:40], b.get('wiggle'), b.get('rms_mm'), r['detail'][:60])
    if len(sys.argv) > 1:
        r6.save(f"work/t5/g5_j{kw['j_sigma']}_{kw['j_r']}_b{kw['blend_r']}.npz", d)
