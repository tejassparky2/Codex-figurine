cd /c/Users/tejas/Documents/figurines; export PYTHONIOENCODING=utf-8; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/family_four_bust; R=$J/ready
bash $R/build150.sh $J/parts/s150 mother v4 > $R/s150/mother/build.out 2>&1
$P $R/ans150.py Family-3-Small-Boy-150mm-U1-upright-READY-v4.3mf Family-2-Mother-150mm-U1-upright-READY-v4.3mf
bash $R/go150.sh mother v4 | tail -n +5 | cut -c1-200; $P $R/s150/eye_print150.py $R/s150/eyes_m.jpg mother | tail -1; echo M4
