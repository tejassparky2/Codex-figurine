cd /c/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; W=projects/scarf_lady_labrador/split8/v24
bash $W/a1_spots.sh | tail -3; $P scripts/fold_pick.py $W/a1.npz $W/a2.npz $W/views.npz "biscuitU r=2.2 b=.12 base=.1 keep=.001 0@347,231;380,170;360,190 4@323,156;231,173;300,158;335,143;430,150"
$P $W/a2_planes.py $W/a2.npz $W/views.npz $W/a3.npz
Z=projects/scarf_lady_labrador/split8/zoom.py; $P $Z $W/c1.jpg $W/a3.npz "scF:-10,0:-30,-35,82:16" "scTop:0,40:-28,-30,92:13" "scL:-45,0:-32,-33,52:16" "fr:-10,-10:-33,-35,44:15" "biscuitU:-30,-55:24,-42,79:7" "ear2:-20,0:-48.6,-24,115:6" "knee:-70,0:-41,-38,46:9" "scU:-10,-45:-30,-35,82:12" 2>/dev/null
