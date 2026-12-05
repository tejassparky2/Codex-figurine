"""design the r8 fixtures (owner circles 2026-12-05 night, circles_r8/owner_groom_face.jpg + owner_bride_face_v2.jpg):
snap each candidate onto the r8 file, check r7 (must FAIL where the old defect is measurable) vs r8 (must PASS), then
write circles_all.json = the 55 r7 fixtures + these.
usage: fxdesign.py R7_DIR R8_DIR OUT.json        (run from color_r8; PYTHONPATH=../../..;../../../scripts)"""
import sys, json
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, '.')
import fxq
from pipeline import fixtures as FX
from pipeline import boundary as B

r7d, r8d, outp = sys.argv[1], sys.argv[2], sys.argv[3]
base = FX.load('circles_all_r7.json')
P7 = {p: (V, F, L, c) for p, V, F, L, c in fxq.load_parts(r7d)}
P8 = {p: (V, F, L, c) for p, V, F, L, c in fxq.load_parts(r8d)}
S, K, W, G, PU = 0, 1, 2, 3, 4


def fwd(yaw):
    """camera forward for a view from yaw (deg; 0 = front, 20 = the one-piece hero direction in the parts frame)"""
    a = np.radians(yaw)
    return [round(float(np.sin(a)), 4), round(float(np.cos(a)), 4), 0.0]


HERO = fwd(20)


def boundary_points(P, part, a, b, c, r):
    V, F, L, cen = P[part]
    ids = np.flatnonzero(np.linalg.norm(cen - np.asarray(c, float), axis=1) < r)
    topo = B.Topo(V, F, ids)
    eid = B.pair_edges(topo, L[ids].astype(np.int64), a, b)
    return (topo.V[topo.ev[eid, 0]] + topo.V[topo.ev[eid, 1]]) / 2


def snap(part, at, a, b, r=2.0):
    """nearest point of the r8 a|b boundary"""
    Pt = boundary_points(P8, part, a, b, at, r)
    if not len(Pt):
        return list(at)
    return np.round(Pt[cKDTree(Pt).query(np.asarray(at, float))[1]], 3).tolist()


def along(part, a, b, p0, p1, n, r=0.8):
    """n points on the r8 a|b boundary, snapped from the straight segment p0 -> p1"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    return [snap(part, (p0 + (p1 - p0) * t).tolist(), a, b, r) for t in np.linspace(0, 1, n)]


C = []


def fx(id_, part, note, at, radius, expect, view=HERO, more=None, detects=True):
    d = dict(id=id_, round=8, part=part, note=note, at=[round(float(x), 3) for x in at], radius=radius, view_dir=view,
             expect=expect, source={"image": f"projects/couple_gown_sherwani/circles_r8/owner_{part}_face" +
                                    ("_v2" if part == "bride" else "") + ".jpg"})
    if more:
        d['more_at'] = more
    d['_detects'] = detects
    C.append(d)


CB = lambda a, b, **k: dict(kind='clean_boundary', colours=[a, b], max_islands=0, **k)
NOT = lambda c, mm2: dict(kind='not', colour=c, max_mm2=mm2)
COL = lambda c, s=0.95: dict(kind='colour', colour=c, min_share=s)

# ---------------------------------------------------------------- groom
fx('r8.G1 groom R brow tail', 'groom', 'owner r8 circle G1: his right brow stopped short of the sculpted tail (skin on the '
   'brow ridge at the outer upper eye corner); r8 = brow grown to the sculpted tail (crease watershed)',
   [14.843, -10.15, 104.806], 0.35, COL('black'))
fx('r8.G1b groom R brow tail edge', 'groom', 'owner r8 circle G1: the new brow tail edge is a clean line',
   snap('groom', [14.6, -10.3, 105.6], S, K), 0.8, CB('skin', 'black'))
fx('r8.G2 groom R upper lash inner', 'groom', 'owner r8 circle G2: a light (skin) line along the inner part of his right '
   'upper lash; r8 = lash grown to the outer crease of the sculpted lash band', [22.067, -13.368, 102.736], 0.15,
   COL('black'))
fx('r8.G3 groom L eye inner corner', 'groom', 'owner r8 circle G3: a skin sliver between the sclera and the eyeball/lid '
   'groove at his left eye inner corner; r8 = white grown to the groove, only on the fitted eyeball', [28.896, -14.67, 101.624],
   0.2, COL('white'))
fx('r8.G4 groom L ear front notch', 'groom', 'owner r8 circle G4 "thin black line": a skin notch in the front edge of his left '
   'sideburn next to the ear; r8 = notch filled to the sculpted edge.  The tragus in front stays skin (geometry), so from '
   'the hero part of the line is still hidden: that part is not paint', [40.314, -10.149, 101.697], 0.25, COL('black'))
fx('r8.G5 groom R sideburn rim', 'groom', 'owner r8 circle G5: thin line on his right cheek, the sideburn should join the '
   'beard solidly; r8 = the sculpted hair rim painted black up to its outer foot', [15.509, -3.296, 97.705], 0.5,
   COL('black'), view=fwd(37))
fx('r8.G5b groom R sideburn edge', 'groom', 'owner r8 circle G5: the new sideburn | cheek edge is a clean line (and the join '
   'with the r7 beard edge below it: fixture r7-groom-3)', snap('groom', [15.2, -4.4, 96.5], S, K, 1.5), 1.2,
   CB('skin', 'black'), view=fwd(37), detects=False)
fx('r8.G6 groom moustache thin spot', 'groom', 'owner r8 circle G6: thin, uneven moustache; r8 = designed band (1.45 mm mid, '
   '1.0 at the ends) - the thinnest r7 spot, his left half', [30.099, -16.529, 96.319], 0.25, COL('black'))
LIP = along('groom', K, S, [23.0, -17.2, 94.9], [31.0, -16.0, 95.2], 5, r=1.2)
fx('r8.G6b groom moustache lower edge', 'groom', 'owner r8 circle G6 "jagged": the moustache | upper lip edge is one clean '
   'designed line, lips stay skin (r7 passes it too: its "jagged" look was the uneven width, which r8.G6 / G6d see)',
   LIP[0], 0.8, CB('skin', 'black'), more=LIP[1:], detects=False)
TOP = along('groom', K, S, [23.0, -17.6, 96.4], [31.0, -16.4, 96.9], 5, r=1.5)
fx('r8.G6c groom moustache upper edge', 'groom', 'owner r8 circle G6: the moustache | nose-skin edge is one clean line',
   TOP[0], 0.8, CB('skin', 'black'), more=TOP[1:], detects=False)
fx('r8.G6d groom upper lip skin', 'groom', 'owner r8 circle G6: lips stay skin (r7 had black on the upper lip here)',
   [23.533, -15.977, 95.279], 0.1, NOT('black', 0.002))

# ---------------------------------------------------------------- bride
fx('r8.B1 bride R eye lower inner lid wall', 'bride', 'owner r8 circle B1: white on the lower-lid wall at her right eye inner '
   'corner (off the eyeball); r8 = trimmed to the eyeball/lid groove.  The grey crescent the owner also sees there is the '
   'shaded deep-set sclera (geometry): not paint, no fixture can see it', [-10.163, -15.041, 90.372], 0.06, NOT('white', 0.002))
fx('r8.B2 bride L eye lower outer lid wall', 'bride', 'owner r8 circle B2: a white sliver toward the hair at her left eye '
   'outer corner; r8 = lid-wall white trimmed to the eyeball/lid groove.  The white wedge further out is the background '
   'seen through the cheek / hair gap (geometry): no fixture can see it', [1.167, -8.934, 88.805], 0.06, NOT('white', 0.002))
fx('r8.B5 bride R mouth corner teeth end', 'bride', 'owner r8 circle B5: her right mouth corner, the teeth stopped short and '
   'ragged; r8 = the crescent continued along the slit to the corner (pinned 0.1 mm short of the pit)',
   [-9.877, -14.783, 85.159], 0.2, COL('white'))
fx('r8.B5b bride R mouth corner edge', 'bride', 'owner r8 circle B5: teeth | lip edge at the corner is one clean line',
   snap('bride', [-10.4, -15.0, 85.5], S, W, 1.0), 0.5, CB('skin', 'white'))
fx('r8.B5c bride R mouth corner no black', 'bride', 'owner r8 circle B5 / RULES 4.3: never black inside the mouth, no smile '
   'line at the corner', [-10.6, -15.1, 85.6], 0.9, NOT('black', 0.001), detects=False)
NECK = along('bride', G, S, [-4.41, -6.45, 71.16], [-3.45, -0.4, 73.85], 5, r=1.5)
fx('r8.B4 bride neckline V right arm', 'bride', 'owner r8 circle B4: ragged gold | skin edge on the V neckline (her left) '
   'between the necklace and the strap; r8 = edge on the sculpted V / strap crease.  The skin wedge itself is the sculpt '
   '(the art has the cape closer to the neck): owner decision', NECK[0], 0.8, CB('gold', 'skin'), more=NECK[1:],
   view=[-0.43, 0.52, -0.73], detects=False)
fx('r8.B4b bride neckline V gold off the band', 'bride', 'owner r8 circle B4: r7 gold ran 0.3-0.6 mm past the V band onto the '
   'flat neck skin in a sawtooth (rms 0.030 mm, under the ragged limit, so r8.B4 cannot see it); r8 = edge in the '
   'skin-side valley.  If the owner wants the cape closer to the neck (art), this fixture must be rewritten',
   [-3.863, -3.916, 72.318], 0.2, COL('skin'), view=[-0.43, 0.52, -0.73])
fx('r8.B3 bride cape wedge under the curl', 'bride', 'owner r8 circle B3 "skin wedge": a 1.25 mm2 skin wedge ON the cape '
   'between the r7 gold and the cape band under her right curl; r8 = gold to the band skin-side valley.  The skin lobe '
   'inside the curl is her shoulder top seen through the hair loop (sculpt): stays skin', [-16.642, -10.505, 75.011], 0.4,
   COL('gold'), view=fwd(0))
BL0, BL1 = np.array([-17.434, -11.013, 72.672]), np.array([-16.528, -10.995, 74.234])   # g8_spots.B3W_L0 / L1
CAPE = [snap('bride', (BL0 + (BL1 - BL0) * t).tolist(), G, S, 0.8) for t in (0.8, 1.0, 1.2, 1.3)]
fx('r8.B3b bride cape band edge', 'bride', 'owner r8 circle B3 "ragged gold | skin": the cape | shoulder edge runs in the '
   'valley of the band as one clean line, from where r7 left it up to the curl (lower down the band edge is hidden by '
   'the curl and the band side walls: circles there see hair and edge fragments in r7 and r8 alike)', CAPE[0], 0.35,
   CB('gold', 'skin'), more=CAPE[1:], view=fwd(0))

new = dict(job=base['job'], palette=base['palette'], fixtures=[{k: v for k, v in f.items() if k != '_detects'} for f in C])
res = {}
for nm, P in (('r7', list(fxq.load_parts(r7d))), ('r8', list(fxq.load_parts(r8d)))):
    rows, fail = fxq.check(P, new)
    res[nm] = {r['id']: r for r in rows}
print(f"{'fixture':<40s} {'r7':6s} {'r8':6s}  r7 detail | r8 detail")
bad = 0
for f in C:
    a, b = res['r7'][f['id']], res['r8'][f['id']]
    want = (a['status'] == 'FAIL' or not f['_detects']) and b['status'] == 'PASS'
    bad += not want
    print(f"{f['id']:<40s} {a['status']:6s} {b['status']:6s}  {a['detail'][:70]} | {b['detail'][:70]}"
          + ("" if want else "   <-- NOT AS DESIGNED") + ("" if f['_detects'] else "   (cannot see the old defect)"))
allc = dict(job=base['job'], palette=base['palette'], fixtures=base['fixtures'] + new['fixtures'])
json.dump(allc, open(outp, 'w'), indent=1)
print('wrote', outp, len(allc['fixtures']), 'fixtures;', bad, 'not as designed')
