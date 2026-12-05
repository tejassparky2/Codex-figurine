#!/bin/bash
# Couple round r6 chain (worker). Input: ../color/parts130_r5u/{bride,groom}.npz (never modified).
# Output: out/{bride,groom}.npz (v f l cap src protect). Each stage reads the previous stage's folder.
set -e
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
cd "$(dirname "$0")"
IN=../color/parts130_r5u
$PY s_g8.py $IN work/st_g8                 # G8 shoe toe / gown seam
$PY s_g6.py work/st_g8 work/st_g6          # G6 buttons + pocket square on their domes
$PY s_g7.py work/st_g6 work/st_g7 ABC      # G7 watch: case / dial / strap
$PY s_b56.py work/st_g7 work/st_b56        # B5/B6 necklace + her left gown strap edge
$PY s_hair.py work/st_b56 work/st_hair     # (f) hairlines B1 (strand edge) / B3 / G1 / G2 snapped to the sculpt
$PY s_brows2.py work/st_hair work/st_hb    # (e) the four brows on their sculpted pads (B2); after the hairlines, so a
                                           #     hairline snap that touches a brow end is repaired by the pad trace
# round 6 spot groups on crops (s_spots.py + crop.py; seconds per spot in work/st_*/GROUP.json)
$PY s_spots.py work/st_hb work/st_eye eyes     # bride protect = designed eye only (eyeprot.py); B1 / B1s / B4 eye corners
$PY s_spots.py work/st_eye work/st_beard beard # (g) G3 beard edge; G4 beard | collar (fixture-safe line + notch curve)
$PY s_spots.py work/st_beard work/st_cuff cuff   # (h) G5 skin spikes into his right cuff (smooth3d on a crop)
$PY s_acfix.py work/st_cuff work/st_acfix   # (i) gate autocheck: necklace ends N1 / N2 filled solid on the mesh
$PY s_b1k.py work/st_acfix work/st_b1k   # (k) r6.B1 her right temple: one designed straight skin|black line + flick end
LAST=work/st_b1k
cp $LAST/bride.npz $LAST/groom.npz out/
$PY -c "import r6, numpy as np; [print(p, len(np.load('out/%s.npz' % p)['f']), r6.edge_stats(np.load('out/%s.npz' % p)['f'])) for p in ('bride', 'groom')]"
