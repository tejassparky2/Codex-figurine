#!/bin/bash
# The adopted head chain (color_v8x verdict, 2026-12-14):
#   every head: lash band 0.425 mm, PLANAR offset (front view) from the locked eye opening
#   bride only (CHAIN_bride=full): first m4 (art SDF, one cut, capped 0.40 mm) -> m9 (curve network smoothing)
#     for her brows + hairline.  The groom keeps color_v8's hair edge (m4 notched his fringe tips: hair_edge WARN).
# then paste both heads back into the whole model (merge_back.py: 0 open / 0 non-manifold edges, refuses a changed source).
# usage: adopt.sh SRC_WHOLE.npz OUTDIR   [env CHAIN_groom=lash|full  CHAIN_bride=lash|full]
# needs base/artcls_<who>.npz (art registration cache; score.py base WHO base/WHO.npz rebuilds it)
set -e
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
X=projects/couple_green_saree/color_v8x; L=$X/lib
SRC=$1; O=$2; mkdir -p $O
CHAIN_groom=${CHAIN_groom:-lash}; CHAIN_bride=${CHAIN_bride:-full}
for w in groom bride; do
  ch=CHAIN_$w; ch=${!ch}
  $PY -c "import sys; sys.path.insert(0,'$L'); import common as C; d=C.crop(r'$SRC','$w',r'$O/${w}_crop.npz'); print('$w crop', len(d['f']))"
  IN=$O/${w}_crop.npz
  if [ "$ch" = "full" ]; then
    $PY $L/m4_facefit.py $w --inp $IN --out $O/${w}_m4.npz 2>&1 | grep "^$w" | cut -c1-160
    $PY $L/m9_curvenet.py $w --inp $O/${w}_m4.npz --out $O/${w}_m4m9.npz 2>&1 | grep "^$w" | cut -c1-160
    IN=$O/${w}_m4m9.npz
  fi
  $PY $L/m5_geodesic.py $w --no-brow --planar --w 0.425 --inp $IN --out $O/${w}_final.npz 2>&1 | grep "^$w" | cut -c1-160
done
$PY $L/merge_back.py $SRC $O/whole_adopted.npz $O/groom_final.npz $O/bride_final.npz
