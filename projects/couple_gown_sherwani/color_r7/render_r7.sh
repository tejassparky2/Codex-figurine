#!/usr/bin/env bash
# r7 before / after sheets (row grey geometry, row r6, row r7) at Look yaws 0, +-35, +-60, +-90 (+ = camera on the
# figure's right); run from color_r7 after the npz are in out/
set -u
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
Y="--yaws 0,35,-35,60,-60,90,-90 --W 240 --dirs ../color_r6/out,../color_r7/out --modes grey,flat"
mkdir -p renders
$PY v7.py renders/r7_bride_spots_1-3.jpg "4.0,-10.3,96.2,2.5" "-8.4,-14.8,92.3,1.6" "-20.8,-10.5,88.0,3.0" $Y --part bride
$PY v7.py renders/r7_bride_spots_4-5.jpg "3.8,2.4,65.8,2.5" "-18.19,-4.05,55.71,4.0" $Y --part bride
$PY v7.py renders/r7_bride_hairline.jpg "-6,-9,100,12" "-0.4,-2.4,82.0,4.0" $Y --part bride
$PY v7.py renders/r7_groom_hairline.jpg "27,-10,113,11" "22.5,-14.5,115.0,3.0" $Y --part groom
$PY v7.py renders/r7_groom_beard.jpg "27,-12,92,9" "35.1,-16.1,96.2,3.0" "16.4,-8.3,94.3,3.0" $Y --part groom
$PY v7.py renders/r7_groom_ear.jpg "41.55,-2.9,98.83,2.5" $Y --part groom
