#!/usr/bin/env bash
# t4_body.sh IN.npz OUT.npz : harness paint of the dog (2026-12-23): bare side of the lower buckle, strap-end underside, collar rim flakes, chest strap edge, small nibs. Paint only; picks are 3D points (t4_views.npz)
set -e; cd /c/Users/tejas/Documents/figurines; export PYTHONIOENCODING=utf-8; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; W=projects/scarf_lady_labrador/split8/v23; T=$W/t4_tmp_$$.npz
$P scripts/fold_pick.py "$1" $T $W/t4_views.npz \
 "A r=2.6 b=.12 base=.08 keep=.004 1@270,260;310,260;340,330;380,330;400,420;430,420;440,470;210,90;240,170 6@330,200;430,280;485,330;290,120;270,90;560,300" \
 "B r=2.2 b=.12 base=.08 keep=.004 1@250,380;380,370;450,360;470,330;160,395 6@300,480;150,450;560,330;530,380" \
 "D r=2.2 b=.1 base=.08 keep=.004 1@265,350;275,390;200,350 6@325,400;340,550;330,300" \
 "H r=2.4 b=.12 base=.12 keep=.002 1@200,150;300,350;330,420;395,500 6@300,200;350,300;450,480;240,110;410,400"
$P scripts/auto/fix_spot.py $T "$2" --at 32.92,-8.76,72.8,1.2 --at 66.15,-15.14,72.76,1.2 --at 40.82,17.59,58.11,1.2 --at 51.13,9.76,64.94,2 --at 62.13,-26.87,57.23,1.2
rm -f "$T"
