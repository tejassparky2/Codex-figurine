# round 3 chain (sculpt masks). from color_r1: bash tools/run_r3.sh
set -e; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe
SCULPT=1 $P tools/f_semi.py her work/a.npz work/b3.npz
cd tools; $P heads.py back her ../work/b3.npz ../work/k1.npz; $P c_job.py ../work/k1.npz ../work/k2.npz
cd ..; $P ../../../scripts/auto/clay_snap.py work/k2.npz work/k3.npz --reach .8 --skeleton 0.6
cd tools; $P edge_all.py ../work/k3.npz ../work/k4.npz
cd ..; $P ../../../scripts/beard_outline.py work/k4.npz tools/r2_hairline.json work/k5.npz | tail -c 200
$P ../../../scripts/beard_outline.py work/k5.npz tools/r2_earlock.json work/k6.npz | tail -c 100
$P ../../../scripts/beard_outline.py work/k6.npz tools/r2_pearl.json work/k7.npz | tail -c 100
$P tools/islands.py work/k7.npz work/k9.npz
