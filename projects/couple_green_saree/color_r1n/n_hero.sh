#!/usr/bin/env bash
# r1n hero: couple via hero_r1f/prep_studio.py (n groom + bride) -> Blender studio_gold (Apricot skin, silk gold), as r1l
cd /c/Users/tejas/Documents/figurines/projects/couple_green_saree
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
$PY ../../scripts/f1/waitfor.py --ram 3 > /dev/null
$PY hero_r1f/prep_studio.py color_r1n/work/groom_n.npz color_r1n/work/bride_n.npz color_r1n/studio > color_r1n/studio/prep.log 2>&1
"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b -P hero_r1f/studio_gold.py -- color_r1n/studio/couple.npz color_r1n/studio/labels.npy color_r1j/studio/pal_apricot_gold.json color_r1n/renders/n_hero_studio_apricot_gold.png > color_r1n/studio/hero_gold.log 2>&1
echo HERO_DONE >> color_r1n/studio/hero_gold.log
