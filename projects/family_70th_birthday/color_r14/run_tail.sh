PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
set -e
$PY s4_hair.py out/s3.npz out/s4.npz
$PY s5_skin.py out/s4.npz out/s5.npz
$PY s6_finish.py out/s5.npz out/s6.npz
