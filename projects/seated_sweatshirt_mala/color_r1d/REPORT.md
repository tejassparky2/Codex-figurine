# seated_sweatshirt_mala r1d: every sculpted strand of brows + moustache black (Opus xhigh, ~23 min, renders only)

Owner on r1c: "Better but still not colored full correctly to clay mainly mustage" + 5 circles (brow outer tail L,
brow inner ends L/R, both moustache corner curls). Final `color_r1d/final_r1d.npz`: 0 open / 0 non-manifold / 1 body;
skin 13.55 %, black 25.31 %, white 57.03 %, red 4.11 %. Skin -> black 31.60 mm² (brows 18.49, moustache 13.10);
outside the boxes 0.0000 mm².
Method (`d1_grow.py`): strand energy = WHITE TOP-HAT (0.2 mm disk) of the head-frame height map, smoothed 0.2 mm
(strand median 0.007-0.0135 vs skin p95 0.0013-0.0047). Band-pass (H - gauss 0.25) FAILED: strand 0.059 < skin p95
0.073 (creases score like strands). Grow from r1c black up to 2.2 mm over touching pieces above the threshold, close 0.3
/ fill / open 0.2 / gauss 0.10, union with r1c, conforming cut, skin -> black only. Lip guard dropped (lips have no
strand texture). Extra frames: brow tail turned 45 deg to the temple; moustache bust-front pass; curls from BELOW (40
deg) because they hang under the overhang (turned/bust-front passes added only 0.3-0.86 mm²).
Per circle (skin->black / strand texture left within 1 mm, r1c -> r1d): 1 6.61 / 2.07->0.04; 2 6.04 / 1.89->0.75;
3 3.78 / 2.50->0.75; 4 5.99 / 1.29->0.48; 5 1.90 / 0.82->0.76 (thin 0.1 mm skin fringe between curl and body).
Checks: hair_edge OK 0 notches (wiggle brows 0.274, moustache 0.282: follows strand tips); view_sawtooth head FAIL 3
flecks 0.006-0.008 mm² at brow inner ends, neck PASS; islands = r1c; autocheck 88 (same 2 strands >= 0.5 mm²).
Faults: sawtooth flecks; circle-5 fringe; left brow inner end is a hooked lobe (follows the tufts); brows + moustache
heavier than the art (owner asked for the clay). Renders: color_r1d/renders/r1d_circle1..5, r1d_circles, r1d_face_*,
r1d_hero, r1d_turnaround, r1d_art_vs_model.
