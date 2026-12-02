#!/bin/sh
# Family 70th colour chain, lean on disk (C: is nearly full): each intermediate is deleted once the next step has it.
cd "$(dirname "$0")" || exit 1
P=~/.venvs/e3d/Scripts/python.exe
set -e
[ -n "$SKIP_GEO" ] || $P face_geo.py
$P whole_model.py
rm -f whole/m.npz whole/m_l.npy whole/cs.npz
$P touchup.py whole/cs_e.npz whole/final.npz
rm -f whole/cs_e.npz whole/cs_e_l.npy
$P project_design.py whole/final.npz whole/final.npz
$P planecut.py whole/final.npz whole/final_cut0.npz
rm -f whole/final.npz whole/final_l.npy
$P islands.py whole/final_cut0.npz whole/final_cut1.npz
rm -f whole/final_cut0.npz
$P thin_lock.py whole/final_cut1.npz whole/final_cut2.npz                      # frames by geometry
rm -f whole/final_cut1.npz whole/final_cut.npz
P13="/c/Users/tejas/AppData/Local/Microsoft/WindowsApps/PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0/python.exe"
"$P13" sam_lift.py whole/final_cut2.npz 2>&1 | grep -v "sam2_video\|Loading weights"   # SAM 2.1, 15 views per frame/teeth
$P apply_sam.py whole/final_cut2.npz whole/final_cut2s.npz
$P lens_clear.py whole/final_cut2s.npz whole/final_cut2s.npz                   # nothing seen through a lens is frame
$P contact_cut.py whole/final_cut2s.npz whole/final_cut2s.npz                  # designed contacts (R11): buckle, thumb, brows, hairline, outlines
rm -f whole/final_cut2.npz
$P crease_cut.py whole/final_cut2s.npz whole/final_cut3.npz --mu-lambda 0.5    # 3D crease graph cut; frames/teeth locked
rm -f whole/final_cut2s.npz
$P corrections.py whole/final_cut3.npz whole/final_cut.npz                     # owner-circled fixes (corrections.json)
rm -f whole/final_cut3.npz
$P leak_score.py whole/final_cut.npz
rm -f whole/heads_left.npz whole/heads_right.npz
$P quick_view.py --sides                   # GPU colour check, ~7 s (renders/qv_*.png)
[ -z "$CUSTOMER" ] || sh render_front.sh   # Cycles images for the customer: CUSTOMER=1 sh run_chain.sh
