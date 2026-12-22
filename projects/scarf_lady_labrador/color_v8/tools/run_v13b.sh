# run_v13b.sh : after run_v13.sh: u7 -> u9 (left-eye speck, right brow line, dog eye lid, collar rim, thumb, ear lobe, left cuff)
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; W=work14
$P tools/v32_islands.py $W/u7.npz --max 0.12 "--boxes=-31,-27,-40,-30,123,127;-35,-32,-36,-32,121,123" --fix $W/u8a.npz | tail -1
$P tools/v37_linecut.py $W/u8a.npz $W/u8.npz tools/v38_brow.py || exit 1
$P tools/v34_surf.py $W/u8.npz $W/u9.npz tools/v39_spots.py || exit 1
for b in "1 6 43,53,-45,-34,95,102 0.2" "1 6 33,58,-42,-16,60,75 0.2" "1 6 30,62,-42,-16,65.5,76 0.4" "1 2 36,40,-34,-20,61.5,64.5 0.25" "0 3 -2,18,-45,-20,71,87 0.3" "0 1 -48.5,-44.5,-27,-22,112.5,116 0.15"; do set -- $b; $P tools/v16_pair_smooth.py $W/u9.npz $W/u9.npz $1 $2 "$3" $4 --all 2>/dev/null | tail -1; done
$P tools/v32_islands.py $W/u9.npz --max 0.05 --fix $W/u9.npz | tail -1
