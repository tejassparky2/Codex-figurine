#!/usr/bin/env bash
# r1l hero: couple via hero_r1f/prep_studio.py (r1l groom + bride) -> Blender studio_gold (Apricot skin, silk gold)
cd /c/Users/tejas/Documents/figurines/projects/couple_green_saree
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
$PY ../../scripts/f1/waitfor.py --ram 3 > /dev/null
$PY hero_r1f/prep_studio.py color_r1k/work/groom_li.npz color_r1k/work/bride_li.npz color_r1k/studio_li > color_r1k/studio_li/prep.log 2>&1
"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b -P hero_r1f/studio_gold.py -- color_r1k/studio_li/couple.npz color_r1k/studio_li/labels.npy color_r1j/studio/pal_apricot_gold.json color_r1k/renders/li_hero_studio_apricot_gold.png > color_r1k/studio_li/hero_gold.log 2>&1
echo HERO_DONE >> color_r1k/studio_li/hero_gold.log
